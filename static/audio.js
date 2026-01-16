// Audio recording and playback functionality for STT/TTS integration

class AudioManager {
    constructor() {
        this.mediaRecorder = null;
        this.audioChunks = [];
        this.isRecording = false;
        this.audioContext = null;
        this.audioElement = null;
        this.currentPerson = null;
    }

    // Initialize audio context and elements
    async init() {
        try {
            // Create audio element for playback
            this.audioElement = document.createElement('audio');
            this.audioElement.controls = true;
            this.audioElement.style.display = 'none';
            document.body.appendChild(this.audioElement);

            // Initialize audio context
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            
            console.log('Audio manager initialized successfully');
            return true;
        } catch (error) {
            console.error('Failed to initialize audio manager:', error);
            return false;
        }
    }

    // Start recording audio
    async startRecording() {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ 
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true,
                    sampleRate: 44100
                } 
            });

            this.mediaRecorder = new MediaRecorder(stream, {
                mimeType: 'audio/webm;codecs=opus'
            });

            this.audioChunks = [];

            this.mediaRecorder.ondataavailable = (event) => {
                if (event.data.size > 0) {
                    this.audioChunks.push(event.data);
                }
            };

            this.mediaRecorder.onstop = () => {
                this.processRecording();
            };

            this.mediaRecorder.start();
            this.isRecording = true;
            
            console.log('Recording started');
            return true;
        } catch (error) {
            console.error('Failed to start recording:', error);
            return false;
        }
    }

    // Stop recording audio
    stopRecording() {
        if (this.mediaRecorder && this.isRecording) {
            this.mediaRecorder.stop();
            this.isRecording = false;
            
            // Stop all tracks
            this.mediaRecorder.stream.getTracks().forEach(track => track.stop());
            
            console.log('Recording stopped');
        }
    }

    // Process recorded audio and send to STT
    async processRecording() {
        if (this.audioChunks.length === 0) {
            console.error('No audio data recorded');
            return;
        }

        try {
            const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
            
            // Convert to WAV format for better compatibility
            const wavBlob = await this.convertToWav(audioBlob);
            
            // Send to speech-to-text API
            await this.sendToSTT(wavBlob);
            
        } catch (error) {
            console.error('Failed to process recording:', error);
            this.showError('Failed to process audio recording');
        }
    }

    // Convert audio blob to WAV format
    async convertToWav(audioBlob) {
        try {
            const arrayBuffer = await audioBlob.arrayBuffer();
            const audioBuffer = await this.audioContext.decodeAudioData(arrayBuffer);
            
            // Convert to WAV
            const wavBuffer = this.audioBufferToWav(audioBuffer);
            return new Blob([wavBuffer], { type: 'audio/wav' });
        } catch (error) {
            console.error('Failed to convert audio:', error);
            return audioBlob; // Return original if conversion fails
        }
    }

    // Convert AudioBuffer to WAV format
    audioBufferToWav(buffer) {
        const length = buffer.length;
        const sampleRate = buffer.sampleRate;
        const numberOfChannels = buffer.numberOfChannels;
        const bytesPerSample = 2;
        const blockAlign = numberOfChannels * bytesPerSample;
        const byteRate = sampleRate * blockAlign;
        const dataSize = length * blockAlign;
        const bufferSize = 44 + dataSize;

        const arrayBuffer = new ArrayBuffer(bufferSize);
        const view = new DataView(arrayBuffer);

        // WAV header
        const writeString = (offset, string) => {
            for (let i = 0; i < string.length; i++) {
                view.setUint8(offset + i, string.charCodeAt(i));
            }
        };

        writeString(0, 'RIFF');
        view.setUint32(4, bufferSize - 8, true);
        writeString(8, 'WAVE');
        writeString(12, 'fmt ');
        view.setUint32(16, 16, true);
        view.setUint16(20, 1, true);
        view.setUint16(22, numberOfChannels, true);
        view.setUint32(24, sampleRate, true);
        view.setUint32(28, byteRate, true);
        view.setUint16(32, blockAlign, true);
        view.setUint16(34, 16, true);
        writeString(36, 'data');
        view.setUint32(40, dataSize, true);

        // Convert audio data
        let offset = 44;
        for (let i = 0; i < length; i++) {
            for (let channel = 0; channel < numberOfChannels; channel++) {
                const sample = Math.max(-1, Math.min(1, buffer.getChannelData(channel)[i]));
                view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7FFF, true);
                offset += 2;
            }
        }

        return arrayBuffer;
    }

    // Send audio to speech-to-text API
    async sendToSTT(audioBlob) {
        try {
            const formData = new FormData();
            formData.append('audio', audioBlob, 'recording.wav');
            formData.append('person_name', this.currentPerson || 'Unknown');

            this.showStatus('Converting speech to text...', 'processing');

            const response = await fetch('/api/speech-to-text', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (response.ok) {
                this.handleSTTResponse(data);
            } else {
                throw new Error(data.error || 'STT conversion failed');
            }

        } catch (error) {
            console.error('STT API error:', error);
            this.showError('Failed to convert speech to text: ' + error.message);
        }
    }

    // Handle STT response
    handleSTTResponse(data) {
        console.log('STT Response:', data);
        
        // Display transcribed text
        this.showTranscribedText(data.text);
        
        // Show success status
        this.showStatus('Speech converted successfully!', 'success');
        
        // Trigger conversation flow
        this.triggerConversationFlow(data);
    }

    // Display transcribed text
    showTranscribedText(text) {
        const transcriptContainer = document.getElementById('transcriptContainer');
        if (transcriptContainer) {
            transcriptContainer.innerHTML = `
                <div class="transcript-display">
                    <h4>What you said:</h4>
                    <p class="transcript-text">"${text}"</p>
                </div>
            `;
            transcriptContainer.style.display = 'block';
        }
    }

    // Trigger conversation flow after STT
    triggerConversationFlow(data) {
        // This can be extended to generate AI responses, save to conversation history, etc.
        console.log('Conversation flow triggered for:', data.person_name);
        
        // Auto-generate a response or continue the conversation
        setTimeout(() => {
            this.generateConversationResponse(data.text, data.person_name);
        }, 1000);
    }

    // Generate conversation response (placeholder for AI integration)
    async generateConversationResponse(userText, personName) {
        try {
            // This could be enhanced with AI response generation
            const responses = [
                "That's interesting! Tell me more about that.",
                "I understand. How does that make you feel?",
                "Thank you for sharing that with me.",
                "That sounds important to you.",
                "I'm listening. Please continue."
            ];
            
            const response = responses[Math.floor(Math.random() * responses.length)];
            
            // Convert response to speech
            await this.textToSpeech(response);
            
        } catch (error) {
            console.error('Failed to generate response:', error);
        }
    }

    // Convert text to speech
    async textToSpeech(text, voice = 'alloy') {
        try {
            this.showStatus('Generating speech...', 'processing');

            const response = await fetch('/api/text-to-speech', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    text: text,
                    voice: voice
                })
            });

            const data = await response.json();

            if (response.ok) {
                await this.playAudio(data.audio_file);
                this.showStatus('Speech generated successfully!', 'success');
            } else {
                throw new Error(data.error || 'TTS generation failed');
            }

        } catch (error) {
            console.error('TTS API error:', error);
            this.showError('Failed to generate speech: ' + error.message);
        }
    }

    // Play audio file
    async playAudio(audioFile) {
        try {
            this.audioElement.src = `/api/audio/${audioFile}`;
            this.audioElement.load();
            
            return new Promise((resolve, reject) => {
                this.audioElement.onended = () => resolve();
                this.audioElement.onerror = () => reject(new Error('Audio playback failed'));
                this.audioElement.play().catch(reject);
            });
        } catch (error) {
            console.error('Audio playback error:', error);
            throw error;
        }
    }

    // Set current person for conversation context
    setCurrentPerson(personName) {
        this.currentPerson = personName;
        console.log('Current person set to:', personName);
    }

    // Show status message
    showStatus(message, type = 'info') {
        const statusElement = document.getElementById('audioStatus');
        if (statusElement) {
            statusElement.textContent = message;
            statusElement.className = `audio-status ${type}`;
            statusElement.style.display = 'block';
            
            // Auto-hide after 3 seconds
            setTimeout(() => {
                statusElement.style.display = 'none';
            }, 3000);
        }
    }

    // Show error message
    showError(message) {
        this.showStatus(message, 'error');
    }

    // Get recording state
    isCurrentlyRecording() {
        return this.isRecording;
    }

    // Cleanup resources
    cleanup() {
        if (this.mediaRecorder && this.isRecording) {
            this.stopRecording();
        }
        
        if (this.audioContext) {
            this.audioContext.close();
        }
        
        if (this.audioElement) {
            this.audioElement.remove();
        }
    }
}

// Global audio manager instance
window.audioManager = new AudioManager();

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', async () => {
    const initialized = await window.audioManager.init();
    if (!initialized) {
        console.warn('Audio manager initialization failed - some features may not work');
    }
});

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = AudioManager;
}
