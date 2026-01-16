# 🧠 Alzheimer's Assistant - AI-Powered Face Recognition & Care Management System

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-2.3.3-green.svg)](https://flask.palletsprojects.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A comprehensive AI-powered platform designed to support Alzheimer's patients and their caregivers through advanced face recognition, health monitoring, conversation tracking, and intelligent assistance features.

## 🌟 Key Features

### 👤 Advanced Face Recognition
- **Real-time Recognition**: Instant face identification using dlib AI models
- **Smart Registration**: Easy photo upload and face encoding
- **Gallery Management**: Visual gallery with edit/delete capabilities
- **Unknown Face Handling**: Quick registration of unrecognized faces
- **Personalized Greetings**: AI-generated contextual greetings

### 💬 Intelligent Conversation System
- **Speech-to-Text**: Automatic conversation transcription using Vosk
- **Text-to-Speech**: Natural voice responses using pyttsx3
- **Conversation Memory**: Persistent storage of all interactions
- **AI Summarization**: Automatic conversation summaries using LSA
- **Person-Specific Tracking**: Organize conversations by individual

### 🤖 AI Companion
- **Mood Detection**: Real-time emotional state analysis
- **Contextual Responses**: Personalized replies based on user history
- **Voice Commands**: Hands-free navigation and control
- **Memory Support**: Cognitive assistance and memory exercises
- **Emotional Support**: Therapeutic conversation capabilities

### 🏥 Comprehensive Health Monitoring
- **Vital Signs Tracking**: Blood pressure, weight, mood, custom metrics
- **Medication Management**: Smart reminders and adherence tracking
- **Health Analytics**: Trend visualization and anomaly detection
- **Caregiver Sharing**: Real-time health data sharing

### 🧩 Cognitive Assessment & Games
- **Memory Games**: Face recognition and memory exercises
- **Cognitive Tests**: Various assessment tools and challenges
- **Progress Tracking**: Performance analytics and improvement monitoring
- **Therapeutic Integration**: Evidence-based cognitive activities

### 🚨 Emergency & Safety System
- **SOS Alerts**: One-click emergency notifications
- **Location Sharing**: GPS coordinates with emergency alerts
- **Caregiver Notifications**: Multi-contact emergency system
- **Smart Monitoring**: Activity pattern recognition and alerts

### 👨‍👩‍👧‍👦 Family & Caregiver Portal
- **Remote Monitoring**: Real-time patient status dashboard
- **Care Coordination**: Multi-caregiver support and task management
- **Communication Hub**: Secure messaging and updates
- **Analytics Dashboard**: Comprehensive usage and health insights

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- Webcam for face recognition
- Microphone for voice features (optional)
- Internet connection for email alerts

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Project
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `env_template.txt` to `.env` and fill in your values:
   ```bash
   cp env_template.txt .env
   ```
   Then edit `.env` with your API keys:
   ```env
   SENDGRID_API_KEY=your_sendgrid_api_key_here
   SECRET_KEY=your_secret_key_here
   FLASK_ENV=development
   ```

4. **Start the application**
   ```bash
   python app.py
   ```

5. **Access the application**
   Open your browser and navigate to `http://localhost:5000`

### First Time Setup

1. **Create Account**: Register a new user account
2. **Register Faces**: Add photos of family members and friends
3. **Test Recognition**: Use the camera to test face recognition
4. **Configure Caregivers**: Add emergency contact information
5. **Explore Features**: Try the AI companion and health monitoring

## 📋 System Requirements

### Minimum Requirements
- **OS**: Windows 10/11, macOS 10.14+, or Linux Ubuntu 18.04+
- **Python**: 3.8 or higher
- **RAM**: 4GB minimum, 8GB recommended
- **Storage**: 2GB free space
- **Camera**: Webcam for face recognition
- **Internet**: Required for email alerts

### Recommended Hardware
- **CPU**: Intel i5 or AMD Ryzen 5 equivalent
- **RAM**: 8GB or more
- **Camera**: HD webcam (720p or higher)
- **Microphone**: For voice commands and conversation recording

## 🏗️ Architecture

### Backend
- **Framework**: Flask (Python)
- **Database**: SQLite with optional PostgreSQL support
- **AI/ML**: dlib for face recognition, Vosk for speech recognition
- **Email**: SendGrid for emergency notifications

### Frontend
- **HTML5/CSS3/JavaScript**: Responsive web interface
- **Webcam Integration**: Real-time camera processing
- **Audio Processing**: Speech-to-text and text-to-speech

### Data Storage
- **Face Encodings**: Local pickle files for face data
- **Conversations**: SQLite database for conversation history
- **Health Data**: Database storage for health metrics
- **User Data**: Local file system for user accounts

## 🔧 Configuration

### Environment Variables
```env
# Required
SENDGRID_API_KEY=your_sendgrid_api_key_here

# Optional
SECRET_KEY=your_secret_key_here
FLASK_ENV=development
DEBUG=True
DATA_DIR=patients
RECOGNITION_TOLERANCE=0.6
```

### API Keys Setup

#### SendGrid (Required for SOS alerts)
1. Create account at [SendGrid](https://sendgrid.com/)
2. Generate API key with "Full Access" permissions
3. Add to `.env` file

#### Voice Model (Optional)
Download Vosk model for speech recognition:
1. Download `vosk-model-small-en-us-0.15` from [Vosk Models](https://alphacephei.com/vosk/models)
2. Extract to project directory

## 📖 Usage Guide

### Face Recognition Workflow
1. **Register Faces**: Upload clear photos with names and relationships
2. **Test Recognition**: Use webcam to identify registered faces
3. **Unknown Faces**: Register unrecognized faces on the spot
4. **Manage Gallery**: Edit, delete, or update face information

### Conversation System
1. **Start Conversation**: After recognizing a face, begin recording
2. **Speech-to-Text**: Automatic transcription of spoken words
3. **AI Summarization**: Generate summaries of important conversations
4. **View History**: Access past conversations by person

### Health Monitoring
1. **Add Metrics**: Record blood pressure, weight, mood, etc.
2. **Set Medications**: Configure medication reminders and schedules
3. **View Analytics**: Track health trends and patterns
4. **Share Data**: Allow caregivers to view health information

### Emergency System
1. **SOS Button**: One-click emergency alert
2. **Location Sharing**: Automatic GPS coordinates
3. **Multi-Contact**: Alert all registered caregivers
4. **Email Notifications**: Instant emergency emails

## 🔌 API Documentation

### Authentication
- `POST /` - User login
- `POST /register_user` - User registration
- `GET /logout` - Session termination

### Face Recognition
- `POST /register_face` - Register new face
- `POST /recognize` - Face recognition
- `GET /gallery` - View registered faces
- `DELETE /delete_face/<id>` - Remove face

### Conversations
- `POST /api/speech-to-text` - Convert audio to text
- `POST /api/text-to-speech` - Convert text to speech
- `GET /api/conversations/<person>` - Get conversation history
- `POST /api/conversation` - Save conversation

### Health Monitoring
- `POST /api/health/metric` - Record health metric
- `GET /api/health/metrics/<type>` - Get health data
- `POST /api/medication/add` - Add medication reminder
- `GET /api/medication/due` - Get due medications

### AI Companion
- `POST /api/ai_companion/chat` - Chat with AI
- `POST /api/voice/command` - Process voice command
- `GET /api/notifications` - Get smart notifications

## 🛠️ Troubleshooting

### Common Issues

#### Camera Not Working
- Allow camera permissions in browser
- Check camera privacy settings
- Try different browser (Chrome recommended)

#### Face Recognition Issues
- Ensure good, even lighting
- Face camera directly, avoid angles
- Stay 2-4 feet from camera
- Use higher resolution camera if possible

#### Audio Features Not Working
- Check microphone permissions
- Ensure Vosk model is downloaded
- Verify audio format compatibility

#### Email Alerts Not Sending
- Verify SendGrid API key
- Check `.env` file configuration
- Ensure internet connectivity

#### Application Won't Start
- Check Python version (3.8+ required)
- Reinstall dependencies: `pip install -r requirements.txt`
- Verify all required files are present

### Performance Optimization
- Use good lighting for face recognition
- Limit number of registered faces for faster processing
- Regularly clean conversation database
- Ensure sufficient RAM (8GB recommended)

## 🔒 Security & Privacy

### Data Protection
- **Local Storage**: All face data stored locally
- **Encryption**: Secure data transmission
- **Access Controls**: Role-based permissions
- **Audit Logging**: Comprehensive access logging

### Privacy Features
- **Consent Management**: Granular privacy controls
- **Data Anonymization**: Anonymous analytics options
- **Right to Deletion**: Complete data removal
- **No Cloud Storage**: Data stays on your device

## 🚀 Deployment

### Development
```bash
python app.py
```

### Production
```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Using Docker
docker build -t alzheimers-assistant .
docker run -p 5000:5000 alzheimers-assistant
```

### Cloud Deployment
- **Heroku**: Easy deployment with add-ons
- **AWS**: EC2 with RDS and S3
- **Google Cloud**: App Engine with Cloud SQL
- **Azure**: App Service with Database

## 📊 Features Overview

| Feature | Description | Status |
|---------|-------------|--------|
| Face Recognition | AI-powered face identification | ✅ Complete |
| Conversation Tracking | Speech-to-text and memory | ✅ Complete |
| AI Companion | Intelligent chatbot with mood detection | ✅ Complete |
| Health Monitoring | Vital signs and medication tracking | ✅ Complete |
| Emergency System | SOS alerts and notifications | ✅ Complete |
| Caregiver Portal | Family monitoring dashboard | ✅ Complete |
| Cognitive Games | Memory exercises and assessments | ✅ Complete |
| Analytics | Usage and health insights | ✅ Complete |

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

- **Documentation**: Check this README and other documentation files
- **Issues**: Report bugs and request features via GitHub issues
- **Community**: Join discussions and get help from the community

## 🙏 Acknowledgments

- **dlib**: Face recognition library
- **Vosk**: Speech recognition engine
- **Flask**: Web framework
- **SendGrid**: Email service
- **OpenCV**: Computer vision library

## 🔮 Future Enhancements

- **Mobile Apps**: Native iOS and Android applications
- **Advanced AI**: GPT integration for enhanced conversations
- **IoT Integration**: Smart home device connectivity
- **Predictive Analytics**: Advanced health prediction models
- **Multi-Language**: Support for additional languages

---

**🎉 The Alzheimer's Assistant is designed to provide comprehensive support for patients and caregivers, combining cutting-edge AI technology with practical healthcare solutions.**

*For detailed setup instructions, see [SETUP_GUIDE.md](SETUP_GUIDE.md)*  
*For complete feature documentation, see [FEATURES_OVERVIEW.md](FEATURES_OVERVIEW.md)*  
*For user guide, see [HOW_TO_RUN_AND_USE.md](HOW_TO_RUN_AND_USE.md)*