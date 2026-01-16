import os
import pickle
import numpy as np
import cv2
import dlib
import json
import sqlite3
import datetime
import io
import base64
import wave
import tempfile
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory, send_file
from PIL import Image
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from dotenv import load_dotenv
from vosk import Model, KaldiRecognizer
import pyttsx3
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer
import random
import re
from datetime import datetime, timedelta
import hashlib
import secrets

load_dotenv() 
SENDGRID_KEY = os.getenv("SENDGRID_API_KEY")

app = Flask(__name__)
app.secret_key = "secret123"

DATA_DIR = "patients"
CONVERSATIONS_DIR = "conversations"
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(CONVERSATIONS_DIR, exist_ok=True)

# Initialize conversation database
def init_conversation_db():
    db_path = os.path.join(CONVERSATIONS_DIR, "conversations.db")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            person_name TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            text_content TEXT NOT NULL,
            audio_file_path TEXT,
            summary TEXT,
            is_summarized BOOLEAN DEFAULT FALSE
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS person_summaries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            person_name TEXT NOT NULL,
            last_updated DATETIME DEFAULT CURRENT_TIMESTAMP,
            summary TEXT NOT NULL,
            conversation_count INTEGER DEFAULT 0
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ai_companion_chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            message TEXT NOT NULL,
            response TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            mood_detected TEXT,
            context_type TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS user_health_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            metric_type TEXT NOT NULL,
            metric_value TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            notes TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS medication_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            medication_name TEXT NOT NULL,
            dosage TEXT NOT NULL,
            frequency TEXT NOT NULL,
            times TEXT NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE,
            is_active BOOLEAN DEFAULT TRUE,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cognitive_assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            assessment_type TEXT NOT NULL,
            score INTEGER NOT NULL,
            max_score INTEGER NOT NULL,
            duration_seconds INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            details TEXT
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS caregiver_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caregiver_id TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS patient_caregiver_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            caregiver_id TEXT NOT NULL,
            relationship TEXT,
            permissions TEXT DEFAULT 'view',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            approved_by_patient BOOLEAN DEFAULT FALSE,
            UNIQUE(patient_id, caregiver_id)
        )
    ''')
    
    conn.commit()
    conn.close()

init_conversation_db()

# ------------------ DLIB MODELS ------------------
PREDICTOR_PATH = "shape_predictor_68_face_landmarks.dat"
FACE_REC_MODEL_PATH = "dlib_face_recognition_resnet_model_v1.dat"

detector = dlib.get_frontal_face_detector()
sp = dlib.shape_predictor(PREDICTOR_PATH)
facerec = dlib.face_recognition_model_v1(FACE_REC_MODEL_PATH)

# ------------------ HELPERS ------------------
def get_user_paths():
    user = session["user"]
    user_dir = os.path.join(DATA_DIR, user)
    return (
        os.path.join(user_dir, "encodings.pkl"),
        os.path.join(user_dir, "photos"),
    )

def load_encodings():
    enc_file, _ = get_user_paths()
    if os.path.exists(enc_file):
        with open(enc_file, "rb") as f:
            return pickle.load(f)
    return []

def save_encodings(encodings):
    enc_file, _ = get_user_paths()
    with open(enc_file, "wb") as f:
        pickle.dump(encodings, f)

def encode_face(img):
    dets = detector(img, 1)
    if len(dets) > 0:
        shape = sp(img, dets[0])
        face_descriptor = facerec.compute_face_descriptor(img, shape)
        return np.array(face_descriptor)
    return None

def recognize_face(img, tolerance=0.6):
    rgb_img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    dets = detector(rgb_img, 1)

    if len(dets) == 0:
        return None

    shape = sp(rgb_img, dets[0])
    face_descriptor = facerec.compute_face_descriptor(rgb_img, shape)
    face_encoding = np.array(face_descriptor)

    known_faces = load_encodings()
    if not known_faces:
        return None

    encodings = [np.array(f["encoding"]) for f in known_faces]
    distances = np.linalg.norm(np.array(encodings) - face_encoding, axis=1)

    if len(distances) > 0 and np.min(distances) < tolerance:
        idx = np.argmin(distances)
        return known_faces[idx]
    return None

# ------------------ CAREGIVER HELPERS ------------------
def get_caregiver_path():
    user = session["user"]
    user_dir = os.path.join(DATA_DIR, user)
    return os.path.join(user_dir, "caregivers.pkl")

def load_caregivers():
    path = get_caregiver_path()
    if os.path.exists(path):
        with open(path, "rb") as f:
            return pickle.load(f)
    return []

def save_caregivers(caregivers):
    path = get_caregiver_path()
    with open(path, "wb") as f:
        pickle.dump(caregivers, f)

# ------------------ CONVERSATION HELPERS ------------------
def get_db_connection():
    db_path = os.path.join(CONVERSATIONS_DIR, "conversations.db")
    return sqlite3.connect(db_path)

def save_conversation(user_id, person_name, text_content, audio_file_path=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO conversations (user_id, person_name, text_content, audio_file_path)
        VALUES (?, ?, ?, ?)
    ''', (user_id, person_name, text_content, audio_file_path))
    conn.commit()
    conn.close()

def get_conversations(user_id, person_name=None, limit=50):
    conn = get_db_connection()
    cursor = conn.cursor()
    if person_name:
        cursor.execute('''
            SELECT * FROM conversations 
            WHERE user_id = ? AND person_name = ?
            ORDER BY timestamp DESC LIMIT ?
        ''', (user_id, person_name, limit))
    else:
        cursor.execute('''
            SELECT * FROM conversations 
            WHERE user_id = ?
            ORDER BY timestamp DESC LIMIT ?
        ''', (user_id, limit))
    conversations = cursor.fetchall()
    conn.close()
    return conversations

def get_person_summary(user_id, person_name):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM person_summaries 
        WHERE user_id = ? AND person_name = ?
    ''', (user_id, person_name))
    summary = cursor.fetchone()
    conn.close()
    return summary

def update_person_summary(user_id, person_name, summary, conversation_count):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id FROM person_summaries 
        WHERE user_id = ? AND person_name = ?
    ''', (user_id, person_name))
    existing = cursor.fetchone()
    if existing:
        cursor.execute('''
            UPDATE person_summaries 
            SET summary = ?, conversation_count = ?, last_updated = CURRENT_TIMESTAMP
            WHERE user_id = ? AND person_name = ?
        ''', (summary, conversation_count, user_id, person_name))
    else:
        cursor.execute('''
            INSERT INTO person_summaries (user_id, person_name, summary, conversation_count)
            VALUES (?, ?, ?, ?)
        ''', (user_id, person_name, summary, conversation_count))
    conn.commit()
    conn.close()

# ------------------ OFFLINE AI REPLACEMENTS ------------------
def speech_to_text(audio_file_path):
    try:
        wf = wave.open(audio_file_path, "rb")
        model = Model(os.path.join(os.getcwd(), "vosk-model-small-en-us-0.15"))
  # download & place model folder
        rec = KaldiRecognizer(model, wf.getframerate())
        text = ""
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                res = json.loads(rec.Result())
                text += res.get("text", "") + " "
        res = json.loads(rec.FinalResult())
        text += res.get("text", "")
        return text.strip(), None
    except Exception as e:
        return None, str(e)

def text_to_speech(text, voice="default"):
    try:
        engine = pyttsx3.init()
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
        engine.save_to_file(text, temp_file.name)
        engine.runAndWait()
        return temp_file.name, None
    except Exception as e:
        return None, str(e)

def summarize_conversations(user_id, person_name, conversations):
    text = "\n".join([conv[4] for conv in conversations[-10:]])
    if not text.strip():
        return "No conversations to summarize"
    parser = PlaintextParser.from_string(text, Tokenizer("english"))
    summarizer = LsaSummarizer()
    summary_sentences = summarizer(parser.document, 3)
    return " ".join(str(s) for s in summary_sentences)

def generate_personalized_greeting(person_name, relation, summary=None):
    greeting = f"Hello {person_name}! It's nice to see you again."
    if relation:
        greeting += f" You are {relation}."
    if summary:
        greeting += f" Last time we discussed: {summary[:60]}..."
    return greeting

# ------------------ AI COMPANION HELPERS ------------------
def detect_mood(text):
    """Simple mood detection based on keywords"""
    text = text.lower()
    
    positive_words = ['happy', 'good', 'great', 'wonderful', 'excellent', 'amazing', 'fantastic', 'joy', 'love', 'smile', 'laugh']
    negative_words = ['sad', 'bad', 'terrible', 'awful', 'horrible', 'depressed', 'angry', 'frustrated', 'worried', 'anxious', 'scared', 'lonely']
    neutral_words = ['okay', 'fine', 'alright', 'normal', 'usual']
    
    positive_count = sum(1 for word in positive_words if word in text)
    negative_count = sum(1 for word in negative_words if word in text)
    neutral_count = sum(1 for word in neutral_words if word in text)
    
    if positive_count > negative_count and positive_count > neutral_count:
        return 'positive'
    elif negative_count > positive_count and negative_count > neutral_count:
        return 'negative'
    else:
        return 'neutral'

def generate_ai_response(user_message, user_id, mood=None):
    """Generate contextual AI companion response"""
    user_message = user_message.lower().strip()
    
    # Get user's recent context
    known_faces = load_encodings()
    recent_conversations = get_conversations(user_id, limit=5)
    
    # Greeting responses
    greetings = ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening']
    if any(greeting in user_message for greeting in greetings):
        responses = [
            f"Hello! It's wonderful to see you today. How are you feeling?",
            f"Hi there! I'm here to chat and help you with anything you need.",
            f"Good to see you! Would you like to talk about your day or perhaps do a memory exercise?"
        ]
        return random.choice(responses)
    
    # Mood-based responses
    if mood == 'negative':
        responses = [
            "I'm sorry you're feeling down. Would you like to talk about what's bothering you? Sometimes sharing helps.",
            "I understand you might be going through a tough time. I'm here to listen and support you.",
            "It's okay to feel sad sometimes. Would you like me to suggest some activities that might help lift your spirits?"
        ]
        return random.choice(responses)
    elif mood == 'positive':
        responses = [
            "I'm so glad to hear you're feeling good! What's making you happy today?",
            "Your positive energy is wonderful! Would you like to share what's going well in your life?",
            "It's great to see you in such good spirits! How can I help you make the most of this good mood?"
        ]
        return random.choice(responses)
    
    # Memory and cognitive support
    memory_keywords = ['remember', 'forgot', 'memory', 'recall', 'remind']
    if any(keyword in user_message for keyword in memory_keywords):
        responses = [
            "Memory can be challenging sometimes. Would you like to try a memory exercise or talk about someone special?",
            "I can help you with memory exercises. We could look at your photo gallery or practice remembering names and faces.",
            "Let's work on memory together. Would you like to review the people you've registered or try a cognitive game?"
        ]
        return random.choice(responses)
    
    # Family and relationships
    family_keywords = ['family', 'son', 'daughter', 'wife', 'husband', 'grandchild', 'friend']
    if any(keyword in user_message for keyword in family_keywords):
        if known_faces:
            face_names = [face['name'] for face in known_faces]
            return f"I see you have {len(known_faces)} people registered in your gallery: {', '.join(face_names[:3])}{'...' if len(face_names) > 3 else ''}. Would you like to tell me about any of them?"
        else:
            return "Family and friends are so important. Would you like to add some photos of your loved ones so I can help you remember them?"
    
    # Health and wellbeing
    health_keywords = ['tired', 'pain', 'medicine', 'medication', 'doctor', 'health', 'feel']
    if any(keyword in user_message for keyword in health_keywords):
        responses = [
            "Your health and wellbeing are important. Are you taking your medications as prescribed?",
            "I hope you're taking care of yourself. Would you like me to help you track your medications or health metrics?",
            "It's good to talk about how you're feeling. Have you spoken with your doctor about any concerns?"
        ]
        return random.choice(responses)
    
    # Default responses
    default_responses = [
        "That's interesting. Can you tell me more about that?",
        "I'm here to listen and help. What would you like to talk about today?",
        "Thank you for sharing that with me. How does that make you feel?",
        "I enjoy our conversations. Is there anything specific I can help you with?",
        "Would you like to try a memory exercise, look at your photo gallery, or just chat?"
    ]
    
    return random.choice(default_responses)

def save_ai_chat(user_id, message, response, mood=None, context_type='general'):
    """Save AI companion chat to database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO ai_companion_chats (user_id, message, response, mood_detected, context_type)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, message, response, mood, context_type))
    conn.commit()
    conn.close()

def get_ai_chat_history(user_id, limit=20):
    """Get AI companion chat history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM ai_companion_chats 
        WHERE user_id = ?
        ORDER BY timestamp DESC LIMIT ?
    ''', (user_id, limit))
    chats = cursor.fetchall()
    conn.close()
    return chats

# ------------------ HEALTH MONITORING HELPERS ------------------
def save_health_metric(user_id, metric_type, metric_value, notes=None):
    """Save health metric to database"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO user_health_metrics (user_id, metric_type, metric_value, notes)
        VALUES (?, ?, ?, ?)
    ''', (user_id, metric_type, metric_value, notes))
    conn.commit()
    conn.close()

def get_health_metrics(user_id, metric_type=None, days=30):
    """Get health metrics for user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if metric_type:
        cursor.execute('''
            SELECT * FROM user_health_metrics 
            WHERE user_id = ? AND metric_type = ? 
            AND timestamp >= datetime('now', '-{} days')
            ORDER BY timestamp DESC
        '''.format(days), (user_id, metric_type))
    else:
        cursor.execute('''
            SELECT * FROM user_health_metrics 
            WHERE user_id = ? 
            AND timestamp >= datetime('now', '-{} days')
            ORDER BY timestamp DESC
        '''.format(days), (user_id,))
    
    metrics = cursor.fetchall()
    conn.close()
    return metrics

# ------------------ MEDICATION HELPERS ------------------
def add_medication_reminder(user_id, medication_name, dosage, frequency, times, start_date, end_date=None):
    """Add medication reminder"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO medication_reminders 
        (user_id, medication_name, dosage, frequency, times, start_date, end_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (user_id, medication_name, dosage, frequency, times, start_date, end_date))
    conn.commit()
    conn.close()

def get_active_medications(user_id):
    """Get active medications for user"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT * FROM medication_reminders 
        WHERE user_id = ? AND is_active = TRUE
        AND (end_date IS NULL OR end_date >= date('now'))
        ORDER BY medication_name
    ''', (user_id,))
    medications = cursor.fetchall()
    conn.close()
    return medications

def get_due_medications(user_id):
    """Get medications due now"""
    current_time = datetime.now().strftime('%H:%M')
    medications = get_active_medications(user_id)
    due_meds = []
    
    for med in medications:
        times = med[5].split(',')  # times field
        for time in times:
            if time.strip() == current_time[:5]:  # Compare HH:MM
                due_meds.append(med)
    
    return due_meds

# ------------------ COGNITIVE ASSESSMENT HELPERS ------------------
def save_cognitive_assessment(user_id, assessment_type, score, max_score, duration_seconds=None, details=None):
    """Save cognitive assessment result"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO cognitive_assessments 
        (user_id, assessment_type, score, max_score, duration_seconds, details)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, assessment_type, score, max_score, duration_seconds, details))
    conn.commit()
    conn.close()

def get_cognitive_assessments(user_id, assessment_type=None, days=30):
    """Get cognitive assessment history"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if assessment_type:
        cursor.execute('''
            SELECT * FROM cognitive_assessments 
            WHERE user_id = ? AND assessment_type = ?
            AND timestamp >= datetime('now', '-{} days')
            ORDER BY timestamp DESC
        '''.format(days), (user_id, assessment_type))
    else:
        cursor.execute('''
            SELECT * FROM cognitive_assessments 
            WHERE user_id = ?
            AND timestamp >= datetime('now', '-{} days')
            ORDER BY timestamp DESC
        '''.format(days), (user_id,))
    
    assessments = cursor.fetchall()
    conn.close()
    return assessments

# ------------------ CAREGIVER AUTHENTICATION HELPERS ------------------
def hash_password(password):
    """Hash a password for storing"""
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return salt + password_hash.hex()

def verify_password(password, hashed):
    """Verify a password against its hash"""
    salt = hashed[:32]
    stored_hash = hashed[32:]
    password_hash = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
    return password_hash.hex() == stored_hash

def create_caregiver_account(caregiver_id, password, name, email, phone=None):
    """Create a new caregiver account"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if caregiver already exists
    cursor.execute('SELECT id FROM caregiver_accounts WHERE caregiver_id = ?', (caregiver_id,))
    if cursor.fetchone():
        conn.close()
        return False, "Caregiver ID already exists"
    
    # Check if email already exists
    cursor.execute('SELECT id FROM caregiver_accounts WHERE email = ?', (email,))
    if cursor.fetchone():
        conn.close()
        return False, "Email already registered"
    
    password_hash = hash_password(password)
    
    try:
        cursor.execute('''
            INSERT INTO caregiver_accounts (caregiver_id, password_hash, name, email, phone)
            VALUES (?, ?, ?, ?, ?)
        ''', (caregiver_id, password_hash, name, email, phone))
        conn.commit()
        conn.close()
        return True, "Account created successfully"
    except Exception as e:
        conn.close()
        return False, f"Error creating account: {str(e)}"

def authenticate_caregiver(caregiver_id, password):
    """Authenticate a caregiver"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT password_hash, name, email, is_active 
        FROM caregiver_accounts 
        WHERE caregiver_id = ?
    ''', (caregiver_id,))
    
    result = cursor.fetchone()
    conn.close()
    
    if not result:
        return False, None
    
    password_hash, name, email, is_active = result
    
    if not is_active:
        return False, None
    
    if verify_password(password, password_hash):
        return True, {'caregiver_id': caregiver_id, 'name': name, 'email': email}
    
    return False, None

def link_patient_caregiver(patient_id, caregiver_id, relationship, permissions='view'):
    """Link a patient to a caregiver (requires patient approval)"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT OR REPLACE INTO patient_caregiver_links 
            (patient_id, caregiver_id, relationship, permissions, approved_by_patient)
            VALUES (?, ?, ?, ?, FALSE)
        ''', (patient_id, caregiver_id, relationship, permissions))
        conn.commit()
        conn.close()
        return True, "Link request created (pending patient approval)"
    except Exception as e:
        conn.close()
        return False, f"Error creating link: {str(e)}"

def get_caregiver_patients(caregiver_id):
    """Get all patients linked to a caregiver"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT patient_id, relationship, permissions, approved_by_patient
        FROM patient_caregiver_links 
        WHERE caregiver_id = ? AND approved_by_patient = TRUE
    ''', (caregiver_id,))
    
    patients = cursor.fetchall()
    conn.close()
    return patients

def get_patient_caregiver_requests(patient_id):
    """Get pending caregiver requests for a patient"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT pcl.caregiver_id, ca.name, ca.email, pcl.relationship, pcl.created_at
        FROM patient_caregiver_links pcl
        JOIN caregiver_accounts ca ON pcl.caregiver_id = ca.caregiver_id
        WHERE pcl.patient_id = ? AND pcl.approved_by_patient = FALSE
    ''', (patient_id,))
    
    requests = cursor.fetchall()
    conn.close()
    return requests

def approve_caregiver_request(patient_id, caregiver_id, approve=True):
    """Approve or deny a caregiver request"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if approve:
        cursor.execute('''
            UPDATE patient_caregiver_links 
            SET approved_by_patient = TRUE 
            WHERE patient_id = ? AND caregiver_id = ?
        ''', (patient_id, caregiver_id))
    else:
        cursor.execute('''
            DELETE FROM patient_caregiver_links 
            WHERE patient_id = ? AND caregiver_id = ?
        ''', (patient_id, caregiver_id))
    
    conn.commit()
    conn.close()
    return True

# ------------------ SENDGRID EMAIL ------------------
def send_sos_email(to_email, subject, body):
    message = Mail(
        from_email="tapas.pandey1845@gmail.com",
        to_emails=to_email,
        subject=subject,
        plain_text_content=body
    )
    try:
        sg = SendGridAPIClient(SENDGRID_KEY)
        response = sg.send(message)
        print(f"Email sent to {to_email}, status {response.status_code}")
    except Exception as e:
        print(str(e))


# ------------------ USER SYSTEM ------------------
@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user_dir = os.path.join(DATA_DIR, username)
        user_file = os.path.join(user_dir, "user.pkl")
        if os.path.exists(user_file):
            with open(user_file, "rb") as f:
                user_data = pickle.load(f)
            if user_data["password"] == password:
                session["user"] = username
                return redirect(url_for("dashboard"))
        return render_template("login.html", error="Invalid login")
    return render_template("login.html")

@app.route("/register_user", methods=["GET", "POST"])
def register_user():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user_dir = os.path.join(DATA_DIR, username)
        if os.path.exists(user_dir):
            return render_template("register_user.html", error="User already exists!")

        os.makedirs(user_dir)
        os.makedirs(os.path.join(user_dir, "photos"))
        with open(os.path.join(user_dir, "user.pkl"), "wb") as f:
            pickle.dump({"username": username, "password": password}, f)

        return redirect(url_for("login"))
    return render_template("register_user.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    return render_template("dashboard.html", user=session["user"])


# ------------------ REGISTER FACE ------------------
@app.route("/register_face", methods=["GET", "POST"])
def register_face():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form["name"]
        relation = request.form["relation"]
        image_file = request.files["image"]

        _, photo_dir = get_user_paths()
        photo_path = os.path.join(photo_dir, image_file.filename)
        image_file.save(photo_path)

        img = cv2.imread(photo_path)
        encoding = encode_face(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

        if encoding is None:
            return render_template("register_face.html", error="No face detected. Try again.")

        known_faces = load_encodings()
        known_faces.append({
            "name": name,
            "relation": relation,
            "encoding": encoding.tolist(),
            "photo": image_file.filename
        })
        save_encodings(known_faces)

        return redirect(url_for("gallery"))

    return render_template("register_face.html")


# ------------------ RECOGNIZE ------------------
@app.route("/recognize", methods=["GET", "POST"])
def recognize():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        image_file = request.files["image"]
        temp_path = "temp_recognize.jpg"
        image_file.save(temp_path)

        img = cv2.imread(temp_path)
        person = recognize_face(img)

        if person:
            # Get conversation history and summary
            user_id = session["user"]
            person_name = person["name"]
            
            # Get recent conversations
            conversations = get_conversations(user_id, person_name, limit=10)
            
            # Get or generate summary
            summary_data = get_person_summary(user_id, person_name)
            summary = summary_data[4] if summary_data else None
            
            # Generate personalized greeting
            greeting = generate_personalized_greeting(person_name, person["relation"], summary)
            
            # Generate TTS audio for greeting
            tts_file, tts_error = text_to_speech(greeting)
            
            response_data = {
                "status": "found",
                "name": person["name"],
                "relation": person["relation"],
                "greeting": greeting,
                "summary": summary,
                "conversation_count": len(conversations),
                "tts_available": tts_file is not None,
                "tts_error": tts_error
            }
            
            if tts_file:
                response_data["tts_file"] = tts_file
            
            return jsonify(response_data)
        else:
            return jsonify({
                "status": "not_found",
                "redirect_url": url_for("register_unknown_face")
            })

    return render_template("recognize.html")


# ------------------ REGISTER UNKNOWN FACE ------------------
@app.route("/register_unknown_face", methods=["GET", "POST"])
def register_unknown_face():
    if "user" not in session:
        return redirect(url_for("login"))

    temp_path = "temp_recognize.jpg"
    if request.method == "POST":
        name = request.form["name"]
        relation = request.form["relation"]

        img = cv2.imread(temp_path)
        encoding = encode_face(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))

        if encoding is None:
            return render_template("register_unknown_face.html", error="No face detected.")

        known_faces = load_encodings()
        filename = f"unknown_{len(known_faces)}.jpg"

        _, photo_dir = get_user_paths()
        save_path = os.path.join(photo_dir, filename)
        cv2.imwrite(save_path, img)

        known_faces.append({
            "name": name,
            "relation": relation,
            "encoding": encoding.tolist(),
            "photo": filename
        })
        save_encodings(known_faces)

        if os.path.exists(temp_path):
            os.remove(temp_path)

        return redirect(url_for("gallery"))

    return render_template("register_unknown_face.html")


# ------------------ GALLERY ------------------
@app.route("/gallery")
def gallery():
    if "user" not in session:
        return redirect(url_for("login"))
    known_faces = load_encodings()
    _, photo_dir = get_user_paths()
    return render_template("gallery.html", faces=known_faces, photo_dir=photo_dir, user=session["user"])

@app.route("/photos/<user>/<filename>")
def serve_photo(user, filename):
    return send_from_directory(os.path.join(DATA_DIR, user, "photos"), filename)

@app.route("/delete_face/<int:index>")
def delete_face(index):
    if "user" not in session:
        return redirect(url_for("login"))

    known_faces = load_encodings()
    _, photo_dir = get_user_paths()
    if 0 <= index < len(known_faces):
        photo_path = os.path.join(photo_dir, known_faces[index]["photo"])
        if os.path.exists(photo_path):
            os.remove(photo_path)
        known_faces.pop(index)
        save_encodings(known_faces)
    return redirect(url_for("gallery"))

@app.route("/edit_face/<int:index>", methods=["GET", "POST"])
def edit_face(index):
    if "user" not in session:
        return redirect(url_for("login"))

    known_faces = load_encodings()
    if request.method == "POST":
        new_name = request.form["name"]
        new_relation = request.form["relation"]
        if 0 <= index < len(known_faces):
            known_faces[index]["name"] = new_name
            known_faces[index]["relation"] = new_relation
            save_encodings(known_faces)
        return redirect(url_for("gallery"))

    if 0 <= index < len(known_faces):
        face = known_faces[index]
        return render_template("edit_face.html", face=face, index=index)
    return redirect(url_for("gallery"))


# ------------------ CAREGIVER ROUTES ------------------
@app.route("/add_caregiver", methods=["GET", "POST"])
def add_caregiver():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]

        caregivers = load_caregivers()
        caregivers.append({"name": name, "email": email})
        save_caregivers(caregivers)

        return redirect(url_for("list_caregivers"))

    return render_template("add_caregiver.html")

@app.route("/caregivers")
def list_caregivers():
    if "user" not in session:
        return redirect(url_for("login"))
    caregivers = load_caregivers()
    return render_template("caregivers.html", caregivers=caregivers)


# ------------------ SOS ALERT ------------------
@app.route("/sos", methods=["GET", "POST"])
def sos():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        location = request.form["location"]

        caregivers = load_caregivers()
        if not caregivers:
            return jsonify({"status": "error", "message": "No caregivers found"})

        for cg in caregivers:
            subject = "🚨 SOS Alert!"
            body = (
                f"Dear {cg['name']},\n\n"
                f"SOS alert triggered by {session['user']}.\n"
                f"Location (Lat,Lon): {location}\n\n"
                f"Google Maps: https://maps.google.com/?q={location}\n\n"
                f"Please respond immediately."
            )
            send_sos_email(cg["email"], subject, body)

        return jsonify({"status": "success", "message": "SOS sent to caregivers"})

    return render_template("sos.html")


# ------------------ SPEECH-TO-TEXT ENDPOINTS ------------------
@app.route("/api/speech-to-text", methods=["POST"])
def api_speech_to_text():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    if "audio" not in request.files:
        return jsonify({"error": "No audio file provided"}), 400
    
    audio_file = request.files["audio"]
    person_name = request.form.get("person_name", "Unknown")
    
    if audio_file.filename == "":
        return jsonify({"error": "No audio file selected"}), 400
    
    # Save audio file temporarily
    temp_audio = tempfile.NamedTemporaryFile(delete=False, suffix='.wav')
    audio_file.save(temp_audio.name)
    temp_audio.close()
    
    # Convert to text
    text, error = speech_to_text(temp_audio.name)
    
    # Clean up temp file
    os.unlink(temp_audio.name)
    
    if error:
        return jsonify({"error": error}), 500
    
    # Save conversation
    user_id = session["user"]
    save_conversation(user_id, person_name, text, None)
    
    return jsonify({
        "text": text,
        "person_name": person_name,
        "timestamp": datetime.datetime.now().isoformat()
    })

@app.route("/api/text-to-speech", methods=["POST"])
def api_text_to_speech():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    text = data.get("text")
    voice = data.get("voice", "alloy")
    
    if not text:
        return jsonify({"error": "No text provided"}), 400
    
    # Generate TTS
    tts_file, error = text_to_speech(text, voice)
    
    if error:
        return jsonify({"error": error}), 500
    
    return jsonify({
        "audio_file": tts_file,
        "text": text
    })

@app.route("/api/audio/<path:filename>")
def serve_audio(filename):
    """Serve generated audio files"""
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    try:
        # Handle both relative and absolute paths
        if os.path.isabs(filename):
            return send_file(filename, as_attachment=False)
        else:
            return send_file(os.path.join(os.getcwd(), filename), as_attachment=False)
    except FileNotFoundError:
        return jsonify({"error": "Audio file not found"}), 404

# ------------------ CONVERSATION MANAGEMENT ENDPOINTS ------------------
@app.route("/api/conversations/<person_name>")
def api_get_conversations(person_name):
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    # Validate person_name
    if not person_name or person_name.strip() == "":
        return jsonify({"error": "Invalid person name"}), 400
    
    user_id = session["user"]
    conversations = get_conversations(user_id, person_name)
    
    # Convert to JSON-serializable format
    conv_data = []
    for conv in conversations:
        conv_data.append({
            "id": conv[0],
            "timestamp": conv[3],
            "text": conv[4],
            "audio_file": conv[5],
            "summary": conv[6]
        })
    
    return jsonify({
        "person_name": person_name,
        "conversations": conv_data
    })

@app.route("/api/summarize/<person_name>", methods=["POST"])
def api_summarize_conversations(person_name):
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    # Validate person_name
    if not person_name or person_name.strip() == "":
        return jsonify({"error": "Invalid person name"}), 400
    
    user_id = session["user"]
    conversations = get_conversations(user_id, person_name)
    
    if not conversations:
        return jsonify({"error": "No conversations found"}), 404
    
    # Generate summary
    summary = summarize_conversations(user_id, person_name, conversations)
    
    # Update person summary
    update_person_summary(user_id, person_name, summary, len(conversations))
    
    return jsonify({
        "person_name": person_name,
        "summary": summary,
        "conversation_count": len(conversations)
    })

@app.route("/api/conversation", methods=["POST"])
def api_save_conversation():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    person_name = data.get("person_name")
    text_content = data.get("text")
    
    if not person_name or not text_content:
        return jsonify({"error": "Missing person_name or text"}), 400
    
    user_id = session["user"]
    save_conversation(user_id, person_name, text_content)
    
    return jsonify({
        "status": "saved",
        "person_name": person_name,
        "text": text_content
    })

# ------------------ DASHBOARD STATS API ------------------
@app.route("/api/stats/faces")
def api_stats_faces():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    known_faces = load_encodings()
    return jsonify({"count": len(known_faces)})

@app.route("/api/stats/caregivers")
def api_stats_caregivers():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    caregivers = load_caregivers()
    return jsonify({"count": len(caregivers)})

@app.route("/api/stats/last-recognition")
def api_stats_last_recognition():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    conversations = get_conversations(user_id, limit=1)
    
    if conversations:
        last_date = conversations[0][3]  # timestamp
        return jsonify({"date": last_date[:10]})  # Return just the date part
    else:
        return jsonify({"date": "Never"})

# ------------------ CONVERSATION HISTORY PAGE ------------------
@app.route("/conversations")
def conversations():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    all_conversations = get_conversations(user_id, limit=100)
    
    # Group conversations by person
    conversations_by_person = {}
    for conv in all_conversations:
        person_name = conv[2]
        if person_name not in conversations_by_person:
            conversations_by_person[person_name] = []
        conversations_by_person[person_name].append({
            "id": conv[0],
            "timestamp": conv[3],
            "text": conv[4],
            "audio_file": conv[5]
        })
    
    return render_template("conversations.html", 
                         conversations=conversations_by_person, 
                         user=session["user"])

@app.route("/conversations/<person_name>")
def person_conversations(person_name):
    if "user" not in session:
        return redirect(url_for("login"))
    
    # Validate person_name
    if not person_name or person_name.strip() == "":
        return redirect(url_for("conversations"))
    
    user_id = session["user"]
    conversations = get_conversations(user_id, person_name)
    summary_data = get_person_summary(user_id, person_name)
    
    conv_data = []
    for conv in conversations:
        conv_data.append({
            "id": conv[0],
            "timestamp": conv[3],
            "text": conv[4],
            "audio_file": conv[5]
        })
    
    return render_template("person_conversations.html", 
                         person_name=person_name,
                         conversations=conv_data,
                         summary=summary_data[4] if summary_data else None,
                         user=session["user"])

# ------------------ AI COMPANION ROUTES ------------------
@app.route("/ai_companion")
def ai_companion():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    chat_history = get_ai_chat_history(user_id, limit=10)
    
    return render_template("ai_companion.html", 
                         chat_history=chat_history,
                         user=session["user"])

@app.route("/api/ai_companion/chat", methods=["POST"])
def api_ai_companion_chat():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    message = data.get("message", "").strip()
    
    if not message:
        return jsonify({"error": "No message provided"}), 400
    
    user_id = session["user"]
    
    # Detect mood
    mood = detect_mood(message)
    
    # Generate response
    response = generate_ai_response(message, user_id, mood)
    
    # Save chat
    save_ai_chat(user_id, message, response, mood)
    
    # Generate TTS for response
    tts_file, tts_error = text_to_speech(response)
    
    return jsonify({
        "message": message,
        "response": response,
        "mood": mood,
        "tts_file": tts_file,
        "tts_error": tts_error,
        "timestamp": datetime.now().isoformat()
    })

# ------------------ HEALTH MONITORING ROUTES ------------------
@app.route("/health_monitor")
def health_monitor():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    recent_metrics = get_health_metrics(user_id, days=7)
    
    return render_template("health_monitor.html", 
                         metrics=recent_metrics,
                         user=session["user"])

@app.route("/api/health/metric", methods=["POST"])
def api_save_health_metric():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    metric_type = data.get("metric_type")
    metric_value = data.get("metric_value")
    notes = data.get("notes", "")
    
    if not metric_type or not metric_value:
        return jsonify({"error": "Missing metric_type or metric_value"}), 400
    
    user_id = session["user"]
    save_health_metric(user_id, metric_type, metric_value, notes)
    
    return jsonify({
        "status": "saved",
        "metric_type": metric_type,
        "metric_value": metric_value
    })

@app.route("/api/health/metrics/<metric_type>")
def api_get_health_metrics(metric_type):
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    days = request.args.get("days", 30, type=int)
    metrics = get_health_metrics(user_id, metric_type, days)
    
    metric_data = []
    for metric in metrics:
        metric_data.append({
            "id": metric[0],
            "metric_type": metric[2],
            "metric_value": metric[3],
            "timestamp": metric[4],
            "notes": metric[5]
        })
    
    return jsonify({
        "metric_type": metric_type,
        "metrics": metric_data
    })

# ------------------ MEDICATION ROUTES ------------------
@app.route("/medications")
def medications():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    active_medications = get_active_medications(user_id)
    due_medications = get_due_medications(user_id)
    
    return render_template("medications.html", 
                         medications=active_medications,
                         due_medications=due_medications,
                         user=session["user"])

@app.route("/api/medication/add", methods=["POST"])
def api_add_medication():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    medication_name = data.get("medication_name")
    dosage = data.get("dosage")
    frequency = data.get("frequency")
    times = data.get("times")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    
    if not all([medication_name, dosage, frequency, times, start_date]):
        return jsonify({"error": "Missing required fields"}), 400
    
    user_id = session["user"]
    add_medication_reminder(user_id, medication_name, dosage, frequency, times, start_date, end_date)
    
    return jsonify({
        "status": "added",
        "medication_name": medication_name
    })

@app.route("/api/medication/due")
def api_due_medications():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    due_meds = get_due_medications(user_id)
    
    med_data = []
    for med in due_meds:
        med_data.append({
            "id": med[0],
            "medication_name": med[2],
            "dosage": med[3],
            "frequency": med[4]
        })
    
    return jsonify({
        "due_medications": med_data,
        "count": len(med_data)
    })

# ------------------ COGNITIVE ASSESSMENT ROUTES ------------------
@app.route("/cognitive_games")
def cognitive_games():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    recent_assessments = get_cognitive_assessments(user_id, days=7)
    
    return render_template("cognitive_games.html", 
                         assessments=recent_assessments,
                         user=session["user"])

@app.route("/api/cognitive/assessment", methods=["POST"])
def api_save_cognitive_assessment():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    assessment_type = data.get("assessment_type")
    score = data.get("score")
    max_score = data.get("max_score")
    duration_seconds = data.get("duration_seconds")
    details = data.get("details", "")
    
    if not all([assessment_type, score is not None, max_score]):
        return jsonify({"error": "Missing required fields"}), 400
    
    user_id = session["user"]
    save_cognitive_assessment(user_id, assessment_type, score, max_score, duration_seconds, details)
    
    return jsonify({
        "status": "saved",
        "assessment_type": assessment_type,
        "score": score,
        "max_score": max_score,
        "percentage": round((score / max_score) * 100, 1)
    })

@app.route("/api/cognitive/assessments/<assessment_type>")
def api_get_cognitive_assessments(assessment_type):
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    days = request.args.get("days", 30, type=int)
    assessments = get_cognitive_assessments(user_id, assessment_type, days)
    
    assessment_data = []
    for assessment in assessments:
        assessment_data.append({
            "id": assessment[0],
            "assessment_type": assessment[2],
            "score": assessment[3],
            "max_score": assessment[4],
            "duration_seconds": assessment[5],
            "timestamp": assessment[6],
            "details": assessment[7],
            "percentage": round((assessment[3] / assessment[4]) * 100, 1)
        })
    
    return jsonify({
        "assessment_type": assessment_type,
        "assessments": assessment_data
    })

# ------------------ ANALYTICS DASHBOARD ROUTES ------------------
@app.route("/analytics")
def analytics():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    
    # Get various analytics data
    known_faces = load_encodings()
    recent_conversations = get_conversations(user_id, limit=50)
    health_metrics = get_health_metrics(user_id, days=30)
    cognitive_assessments = get_cognitive_assessments(user_id, days=30)
    ai_chats = get_ai_chat_history(user_id, limit=50)
    
    return render_template("analytics.html", 
                         faces_count=len(known_faces),
                         conversations_count=len(recent_conversations),
                         health_metrics_count=len(health_metrics),
                         assessments_count=len(cognitive_assessments),
                         ai_chats_count=len(ai_chats),
                         user=session["user"])

@app.route("/api/analytics/overview")
def api_analytics_overview():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    
    # Collect analytics data
    known_faces = load_encodings()
    conversations = get_conversations(user_id, limit=100)
    health_metrics = get_health_metrics(user_id, days=30)
    cognitive_assessments = get_cognitive_assessments(user_id, days=30)
    ai_chats = get_ai_chat_history(user_id, limit=100)
    
    # Calculate mood trends from AI chats
    mood_counts = {'positive': 0, 'negative': 0, 'neutral': 0}
    for chat in ai_chats:
        if chat[5]:  # mood_detected field
            mood_counts[chat[5]] = mood_counts.get(chat[5], 0) + 1
    
    # Calculate average cognitive scores
    avg_cognitive_score = 0
    if cognitive_assessments:
        total_percentage = sum((assessment[3] / assessment[4]) * 100 for assessment in cognitive_assessments)
        avg_cognitive_score = round(total_percentage / len(cognitive_assessments), 1)
    
    return jsonify({
        "faces_registered": len(known_faces),
        "total_conversations": len(conversations),
        "health_metrics_tracked": len(health_metrics),
        "cognitive_assessments_completed": len(cognitive_assessments),
        "ai_interactions": len(ai_chats),
        "mood_distribution": mood_counts,
        "average_cognitive_score": avg_cognitive_score,
        "last_activity": conversations[0][3] if conversations else None
    })

# ------------------ NOTIFICATION SYSTEM ------------------
def generate_smart_notifications(user_id):
    """Generate intelligent notifications based on user patterns"""
    notifications = []
    
    # Check medication reminders
    due_meds = get_due_medications(user_id)
    if due_meds:
        for med in due_meds:
            notifications.append({
                "type": "medication",
                "priority": "high",
                "title": "💊 Medication Reminder",
                "message": f"Time to take {med[2]} - {med[3]}",
                "action_url": "/medications",
                "timestamp": datetime.now().isoformat()
            })
    
    # Check for low activity
    recent_conversations = get_conversations(user_id, limit=5)
    if len(recent_conversations) == 0:
        notifications.append({
            "type": "activity",
            "priority": "medium",
            "title": "🤖 AI Companion Available",
            "message": "Haven't chatted in a while. Your AI companion is here to talk!",
            "action_url": "/ai_companion",
            "timestamp": datetime.now().isoformat()
        })
    
    # Check cognitive assessment suggestions
    recent_assessments = get_cognitive_assessments(user_id, days=7)
    if len(recent_assessments) < 3:
        notifications.append({
            "type": "cognitive",
            "priority": "medium",
            "title": "🧩 Memory Exercise Suggestion",
            "message": "Try a memory game to keep your mind sharp!",
            "action_url": "/cognitive_games",
            "timestamp": datetime.now().isoformat()
        })
    
    # Check health metrics
    recent_health = get_health_metrics(user_id, days=3)
    if len(recent_health) == 0:
        notifications.append({
            "type": "health",
            "priority": "medium",
            "title": "💊 Health Check Reminder",
            "message": "Don't forget to track your health metrics today",
            "action_url": "/health_monitor",
            "timestamp": datetime.now().isoformat()
        })
    
    return notifications

@app.route("/api/notifications")
def api_get_notifications():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    notifications = generate_smart_notifications(user_id)
    
    return jsonify({
        "notifications": notifications,
        "count": len(notifications)
    })

# ------------------ VOICE COMMAND SYSTEM ------------------
def process_voice_command(command_text, user_id):
    """Process voice commands and return appropriate response"""
    command = command_text.lower().strip()
    
    # Navigation commands
    if any(phrase in command for phrase in ['go to', 'open', 'show me']):
        if 'gallery' in command or 'photos' in command:
            return {"action": "navigate", "url": "/gallery", "message": "Opening your photo gallery"}
        elif 'medication' in command or 'pills' in command:
            return {"action": "navigate", "url": "/medications", "message": "Opening medication manager"}
        elif 'health' in command or 'monitor' in command:
            return {"action": "navigate", "url": "/health_monitor", "message": "Opening health monitor"}
        elif 'game' in command or 'memory' in command:
            return {"action": "navigate", "url": "/cognitive_games", "message": "Opening memory games"}
        elif 'chat' in command or 'companion' in command:
            return {"action": "navigate", "url": "/ai_companion", "message": "Opening AI companion"}
        elif 'analytics' in command or 'stats' in command:
            return {"action": "navigate", "url": "/analytics", "message": "Opening analytics dashboard"}
    
    # Recognition commands
    elif any(phrase in command for phrase in ['recognize', 'who is', 'identify']):
        return {"action": "navigate", "url": "/recognize", "message": "Starting face recognition"}
    
    # Emergency commands
    elif any(phrase in command for phrase in ['help', 'emergency', 'sos']):
        return {"action": "navigate", "url": "/sos", "message": "Opening emergency SOS"}
    
    # Information commands
    elif any(phrase in command for phrase in ['how many', 'count']):
        known_faces = load_encodings()
        if 'faces' in command or 'people' in command:
            return {"action": "info", "message": f"You have {len(known_faces)} registered faces"}
        elif 'medication' in command:
            medications = get_active_medications(user_id)
            return {"action": "info", "message": f"You have {len(medications)} active medications"}
    
    # Health commands
    elif any(phrase in command for phrase in ['record', 'add', 'track']):
        if 'blood pressure' in command:
            return {"action": "navigate", "url": "/health_monitor", "message": "Opening health monitor to record blood pressure"}
        elif 'weight' in command:
            return {"action": "navigate", "url": "/health_monitor", "message": "Opening health monitor to record weight"}
        elif 'mood' in command:
            return {"action": "navigate", "url": "/health_monitor", "message": "Opening health monitor to record mood"}
    
    # Default response
    return {"action": "chat", "message": "I didn't understand that command. Try saying 'open gallery' or 'start recognition'"}

@app.route("/api/voice/command", methods=["POST"])
def api_voice_command():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    command_text = data.get("command", "").strip()
    
    if not command_text:
        return jsonify({"error": "No command provided"}), 400
    
    user_id = session["user"]
    result = process_voice_command(command_text, user_id)
    
    # Generate TTS response
    tts_file, tts_error = text_to_speech(result["message"])
    
    return jsonify({
        "command": command_text,
        "result": result,
        "tts_file": tts_file,
        "tts_error": tts_error
    })

# ------------------ FAMILY PORTAL ROUTES ------------------
@app.route("/family_portal")
def family_portal():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    
    # Get comprehensive data for family members
    known_faces = load_encodings()
    recent_conversations = get_conversations(user_id, limit=20)
    health_metrics = get_health_metrics(user_id, days=7)
    cognitive_assessments = get_cognitive_assessments(user_id, days=7)
    ai_chats = get_ai_chat_history(user_id, limit=10)
    caregivers = load_caregivers()
    
    return render_template("family_portal.html",
                         faces_count=len(known_faces),
                         conversations=recent_conversations,
                         health_metrics=health_metrics,
                         assessments=cognitive_assessments,
                         ai_chats=ai_chats,
                         caregivers=caregivers,
                         user=session["user"])

@app.route("/api/family/summary")
def api_family_summary():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    user_id = session["user"]
    
    # Generate comprehensive summary for family members
    known_faces = load_encodings()
    conversations = get_conversations(user_id, limit=50)
    health_metrics = get_health_metrics(user_id, days=30)
    cognitive_assessments = get_cognitive_assessments(user_id, days=30)
    ai_chats = get_ai_chat_history(user_id, limit=50)
    
    # Calculate health trends
    mood_metrics = [m for m in health_metrics if m[2] == 'mood']
    avg_mood = "stable"
    if mood_metrics:
        recent_moods = [m[3] for m in mood_metrics[-7:]]  # Last 7 mood entries
        positive_moods = sum(1 for mood in recent_moods if mood in ['happy', 'very_happy'])
        if positive_moods > len(recent_moods) * 0.7:
            avg_mood = "positive"
        elif positive_moods < len(recent_moods) * 0.3:
            avg_mood = "concerning"
    
    # Calculate cognitive performance
    avg_cognitive = 0
    if cognitive_assessments:
        total_percentage = sum((assessment[3] / assessment[4]) * 100 for assessment in cognitive_assessments)
        avg_cognitive = round(total_percentage / len(cognitive_assessments), 1)
    
    # Activity level
    activity_level = "normal"
    if len(conversations) + len(ai_chats) > 30:
        activity_level = "high"
    elif len(conversations) + len(ai_chats) < 10:
        activity_level = "low"
    
    return jsonify({
        "patient_name": user_id,
        "summary_date": datetime.now().isoformat(),
        "overall_status": "stable",
        "activity_level": activity_level,
        "mood_trend": avg_mood,
        "cognitive_performance": avg_cognitive,
        "medication_adherence": 95,  # This would be calculated from actual data
        "recent_interactions": len(conversations) + len(ai_chats),
        "health_metrics_count": len(health_metrics),
        "last_activity": conversations[0][3] if conversations else None,
        "alerts": generate_smart_notifications(user_id)
    })

# ------------------ CAREGIVER AUTHENTICATION ROUTES ------------------
@app.route("/caregiver_login", methods=["GET", "POST"])
def caregiver_login():
    if request.method == "POST":
        caregiver_id = request.form["caregiver_id"]
        password = request.form["password"]
        
        success, caregiver_data = authenticate_caregiver(caregiver_id, password)
        
        if success:
            session["caregiver"] = caregiver_data
            session["user_type"] = "caregiver"
            return redirect(url_for("caregiver_dashboard"))
        else:
            return render_template("caregiver_login.html", error="Invalid caregiver ID or password")
    
    return render_template("caregiver_login.html")

@app.route("/caregiver_register", methods=["GET", "POST"])
def caregiver_register():
    if request.method == "POST":
        caregiver_id = request.form["caregiver_id"]
        password = request.form["password"]
        name = request.form["name"]
        email = request.form["email"]
        phone = request.form.get("phone", "")
        
        success, message = create_caregiver_account(caregiver_id, password, name, email, phone)
        
        if success:
            return render_template("caregiver_register.html", success=message)
        else:
            return render_template("caregiver_register.html", error=message)
    
    return render_template("caregiver_register.html")

@app.route("/caregiver_dashboard")
def caregiver_dashboard():
    if "caregiver" not in session:
        return redirect(url_for("caregiver_login"))
    
    caregiver_id = session["caregiver"]["caregiver_id"]
    patients = get_caregiver_patients(caregiver_id)
    
    return render_template("caregiver_dashboard.html", 
                         caregiver=session["caregiver"],
                         patients=patients)

@app.route("/caregiver_logout")
def caregiver_logout():
    session.pop("caregiver", None)
    session.pop("user_type", None)
    return redirect(url_for("caregiver_login"))

@app.route("/patient_monitor/<patient_id>")
def patient_monitor(patient_id):
    if "caregiver" not in session:
        return redirect(url_for("caregiver_login"))
    
    caregiver_id = session["caregiver"]["caregiver_id"]
    
    # Check if caregiver has access to this patient
    patients = get_caregiver_patients(caregiver_id)
    patient_ids = [p[0] for p in patients]
    
    if patient_id not in patient_ids:
        return redirect(url_for("caregiver_dashboard"))
    
    # Get patient data
    conversations = get_conversations(patient_id, limit=20)
    health_metrics = get_health_metrics(patient_id, days=7)
    cognitive_assessments = get_cognitive_assessments(patient_id, days=7)
    ai_chats = get_ai_chat_history(patient_id, limit=10)
    
    return render_template("patient_monitor.html",
                         patient_id=patient_id,
                         conversations=conversations,
                         health_metrics=health_metrics,
                         assessments=cognitive_assessments,
                         ai_chats=ai_chats,
                         caregiver=session["caregiver"])

# ------------------ PATIENT CAREGIVER MANAGEMENT ROUTES ------------------
@app.route("/manage_caregivers")
def manage_caregivers():
    if "user" not in session:
        return redirect(url_for("login"))
    
    user_id = session["user"]
    pending_requests = get_patient_caregiver_requests(user_id)
    approved_caregivers = get_caregiver_patients_for_patient(user_id)
    
    return render_template("manage_caregivers.html",
                         pending_requests=pending_requests,
                         approved_caregivers=approved_caregivers,
                         user=session["user"])

def get_caregiver_patients_for_patient(patient_id):
    """Get approved caregivers for a patient"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT pcl.caregiver_id, ca.name, ca.email, pcl.relationship, pcl.permissions
        FROM patient_caregiver_links pcl
        JOIN caregiver_accounts ca ON pcl.caregiver_id = ca.caregiver_id
        WHERE pcl.patient_id = ? AND pcl.approved_by_patient = TRUE
    ''', (patient_id,))
    
    caregivers = cursor.fetchall()
    conn.close()
    return caregivers

@app.route("/api/caregiver/request", methods=["POST"])
def api_caregiver_request():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    caregiver_id = data.get("caregiver_id")
    relationship = data.get("relationship", "Caregiver")
    
    if not caregiver_id:
        return jsonify({"error": "Caregiver ID required"}), 400
    
    # Check if caregiver exists
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT name FROM caregiver_accounts WHERE caregiver_id = ?', (caregiver_id,))
    caregiver = cursor.fetchone()
    conn.close()
    
    if not caregiver:
        return jsonify({"error": "Caregiver not found"}), 404
    
    patient_id = session["user"]
    success, message = link_patient_caregiver(patient_id, caregiver_id, relationship)
    
    if success:
        return jsonify({"status": "success", "message": message})
    else:
        return jsonify({"error": message}), 400

@app.route("/api/caregiver/approve", methods=["POST"])
def api_approve_caregiver():
    if "user" not in session:
        return jsonify({"error": "Not authenticated"}), 401
    
    data = request.get_json()
    caregiver_id = data.get("caregiver_id")
    approve = data.get("approve", True)
    
    if not caregiver_id:
        return jsonify({"error": "Caregiver ID required"}), 400
    
    patient_id = session["user"]
    success = approve_caregiver_request(patient_id, caregiver_id, approve)
    
    if success:
        action = "approved" if approve else "denied"
        return jsonify({"status": "success", "message": f"Caregiver request {action}"})
    else:
        return jsonify({"error": "Failed to process request"}), 400


if __name__ == "__main__":
    app.run(debug=True)
