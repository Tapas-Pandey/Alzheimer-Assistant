/**
 * Voice Command System for Alzheimer's Assistant
 * Provides hands-free navigation and interaction
 */

class VoiceCommandSystem {
    constructor() {
        this.recognition = null;
        this.isListening = false;
        this.isSupported = false;
        this.commands = new Map();
        this.lastCommand = null;
        this.confidenceThreshold = 0.7;
        
        this.initializeRecognition();
        this.setupCommands();
        this.setupUI();
    }

    initializeRecognition() {
        // Check for browser support
        if ('webkitSpeechRecognition' in window) {
            this.recognition = new webkitSpeechRecognition();
            this.isSupported = true;
        } else if ('SpeechRecognition' in window) {
            this.recognition = new SpeechRecognition();
            this.isSupported = true;
        } else {
            console.warn('Speech recognition not supported in this browser');
            return;
        }

        // Configure recognition
        this.recognition.continuous = false;
        this.recognition.interimResults = false;
        this.recognition.lang = 'en-US';
        this.recognition.maxAlternatives = 3;

        // Event listeners
        this.recognition.onstart = () => {
            this.isListening = true;
            this.updateUI();
            this.showFeedback('Listening...', 'info');
        };

        this.recognition.onend = () => {
            this.isListening = false;
            this.updateUI();
        };

        this.recognition.onresult = (event) => {
            this.handleResult(event);
        };

        this.recognition.onerror = (event) => {
            this.handleError(event);
        };

        this.recognition.onnomatch = () => {
            this.showFeedback('No command recognized. Try again.', 'warning');
        };
    }

    setupCommands() {
        // Navigation commands
        this.commands.set('go to gallery', { action: 'navigate', url: '/gallery' });
        this.commands.set('open gallery', { action: 'navigate', url: '/gallery' });
        this.commands.set('show photos', { action: 'navigate', url: '/gallery' });
        
        this.commands.set('start recognition', { action: 'navigate', url: '/recognize' });
        this.commands.set('recognize face', { action: 'navigate', url: '/recognize' });
        this.commands.set('who is this', { action: 'navigate', url: '/recognize' });
        
        this.commands.set('open medications', { action: 'navigate', url: '/medications' });
        this.commands.set('show pills', { action: 'navigate', url: '/medications' });
        this.commands.set('medication reminder', { action: 'navigate', url: '/medications' });
        
        this.commands.set('health monitor', { action: 'navigate', url: '/health_monitor' });
        this.commands.set('track health', { action: 'navigate', url: '/health_monitor' });
        this.commands.set('record vitals', { action: 'navigate', url: '/health_monitor' });
        
        this.commands.set('memory games', { action: 'navigate', url: '/cognitive_games' });
        this.commands.set('play games', { action: 'navigate', url: '/cognitive_games' });
        this.commands.set('brain training', { action: 'navigate', url: '/cognitive_games' });
        
        this.commands.set('ai companion', { action: 'navigate', url: '/ai_companion' });
        this.commands.set('chat with ai', { action: 'navigate', url: '/ai_companion' });
        this.commands.set('talk to companion', { action: 'navigate', url: '/ai_companion' });
        
        this.commands.set('view analytics', { action: 'navigate', url: '/analytics' });
        this.commands.set('show statistics', { action: 'navigate', url: '/analytics' });
        this.commands.set('my progress', { action: 'navigate', url: '/analytics' });
        
        this.commands.set('family portal', { action: 'navigate', url: '/family_portal' });
        this.commands.set('caregiver dashboard', { action: 'navigate', url: '/family_portal' });
        
        this.commands.set('emergency help', { action: 'navigate', url: '/sos' });
        this.commands.set('send sos', { action: 'navigate', url: '/sos' });
        this.commands.set('call for help', { action: 'navigate', url: '/sos' });
        
        this.commands.set('go home', { action: 'navigate', url: '/dashboard' });
        this.commands.set('main menu', { action: 'navigate', url: '/dashboard' });
        this.commands.set('dashboard', { action: 'navigate', url: '/dashboard' });

        // System commands
        this.commands.set('stop listening', { action: 'system', command: 'stop' });
        this.commands.set('help me', { action: 'system', command: 'help' });
        this.commands.set('what can you do', { action: 'system', command: 'help' });
        this.commands.set('voice commands', { action: 'system', command: 'help' });
    }

    setupUI() {
        if (!this.isSupported) return;

        // Create voice command button
        const voiceBtn = document.createElement('button');
        voiceBtn.id = 'voiceCommandBtn';
        voiceBtn.className = 'voice-command-btn';
        voiceBtn.innerHTML = `
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>
                <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
                <line x1="12" y1="19" x2="12" y2="23"></line>
                <line x1="8" y1="23" x2="16" y2="23"></line>
            </svg>
        `;
        voiceBtn.title = 'Voice Commands (Click and speak)';
        voiceBtn.addEventListener('click', () => this.toggleListening());

        // Add CSS styles
        const style = document.createElement('style');
        style.textContent = `
            .voice-command-btn {
                position: fixed;
                bottom: 20px;
                right: 20px;
                width: 60px;
                height: 60px;
                border-radius: 50%;
                background: linear-gradient(135deg, var(--accent-primary), var(--accent-secondary));
                border: none;
                color: white;
                cursor: pointer;
                box-shadow: var(--shadow-xl);
                transition: all var(--transition-normal);
                z-index: 1000;
                display: flex;
                align-items: center;
                justify-content: center;
            }

            .voice-command-btn:hover {
                transform: scale(1.1);
                box-shadow: var(--shadow-xl), 0 0 20px rgba(59, 130, 246, 0.5);
            }

            .voice-command-btn.listening {
                background: linear-gradient(135deg, var(--accent-danger), #b91c1c);
                animation: pulse 1.5s infinite;
            }

            .voice-command-btn.processing {
                background: linear-gradient(135deg, var(--accent-warning), #d97706);
            }

            @keyframes pulse {
                0%, 100% { transform: scale(1); }
                50% { transform: scale(1.1); }
            }

            .voice-feedback {
                position: fixed;
                bottom: 100px;
                right: 20px;
                max-width: 300px;
                padding: 12px 16px;
                background: var(--bg-panel);
                border: 1px solid var(--border-primary);
                border-radius: var(--radius-lg);
                color: var(--text-primary);
                font-size: var(--text-sm);
                box-shadow: var(--shadow-xl);
                z-index: 999;
                transform: translateY(20px);
                opacity: 0;
                transition: all var(--transition-normal);
            }

            .voice-feedback.show {
                transform: translateY(0);
                opacity: 1;
            }

            .voice-feedback.info {
                border-left: 4px solid var(--accent-info);
            }

            .voice-feedback.success {
                border-left: 4px solid var(--accent-success);
            }

            .voice-feedback.warning {
                border-left: 4px solid var(--accent-warning);
            }

            .voice-feedback.error {
                border-left: 4px solid var(--accent-danger);
            }

            .voice-help-modal {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                background: rgba(0, 0, 0, 0.8);
                z-index: 2000;
                display: none;
                align-items: center;
                justify-content: center;
            }

            .voice-help-modal.show {
                display: flex;
            }

            .voice-help-content {
                background: var(--bg-panel);
                border: 1px solid var(--border-primary);
                border-radius: var(--radius-2xl);
                padding: var(--space-2xl);
                max-width: 500px;
                max-height: 80vh;
                overflow-y: auto;
            }

            .voice-help-title {
                font-size: var(--text-xl);
                font-weight: 600;
                color: var(--text-primary);
                margin-bottom: var(--space-lg);
                text-align: center;
            }

            .voice-help-section {
                margin-bottom: var(--space-lg);
            }

            .voice-help-section h4 {
                font-size: var(--text-md);
                font-weight: 600;
                color: var(--accent-primary);
                margin-bottom: var(--space-sm);
            }

            .voice-help-commands {
                list-style: none;
                padding: 0;
                margin: 0;
            }

            .voice-help-commands li {
                padding: var(--space-sm);
                background: var(--bg-secondary);
                border-radius: var(--radius-md);
                margin-bottom: var(--space-xs);
                font-size: var(--text-sm);
                color: var(--text-secondary);
            }

            @media (max-width: 768px) {
                .voice-command-btn {
                    bottom: 80px;
                    right: 15px;
                    width: 50px;
                    height: 50px;
                }

                .voice-feedback {
                    bottom: 150px;
                    right: 15px;
                    left: 15px;
                    max-width: none;
                }
            }
        `;
        document.head.appendChild(style);

        // Add button to page
        document.body.appendChild(voiceBtn);

        // Create help modal
        this.createHelpModal();
    }

    createHelpModal() {
        const modal = document.createElement('div');
        modal.id = 'voiceHelpModal';
        modal.className = 'voice-help-modal';
        modal.innerHTML = `
            <div class="voice-help-content">
                <h3 class="voice-help-title">🎤 Voice Commands Help</h3>
                
                <div class="voice-help-section">
                    <h4>Navigation Commands</h4>
                    <ul class="voice-help-commands">
                        <li>"Go to gallery" or "Show photos"</li>
                        <li>"Start recognition" or "Who is this"</li>
                        <li>"Open medications" or "Show pills"</li>
                        <li>"Health monitor" or "Track health"</li>
                        <li>"Memory games" or "Play games"</li>
                        <li>"AI companion" or "Chat with AI"</li>
                        <li>"View analytics" or "My progress"</li>
                        <li>"Family portal"</li>
                        <li>"Go home" or "Dashboard"</li>
                    </ul>
                </div>

                <div class="voice-help-section">
                    <h4>Emergency Commands</h4>
                    <ul class="voice-help-commands">
                        <li>"Emergency help" or "Send SOS"</li>
                        <li>"Call for help"</li>
                    </ul>
                </div>

                <div class="voice-help-section">
                    <h4>System Commands</h4>
                    <ul class="voice-help-commands">
                        <li>"Stop listening"</li>
                        <li>"Help me" or "What can you do"</li>
                    </ul>
                </div>

                <div style="text-align: center; margin-top: var(--space-lg);">
                    <button class="btn btn-primary" onclick="voiceSystem.hideHelp()">Got it!</button>
                </div>
            </div>
        `;
        
        // Close modal when clicking outside
        modal.addEventListener('click', (e) => {
            if (e.target === modal) {
                this.hideHelp();
            }
        });

        document.body.appendChild(modal);
    }

    toggleListening() {
        if (!this.isSupported) {
            this.showFeedback('Voice commands not supported in this browser', 'error');
            return;
        }

        if (this.isListening) {
            this.stopListening();
        } else {
            this.startListening();
        }
    }

    startListening() {
        if (!this.recognition || this.isListening) return;

        try {
            this.recognition.start();
        } catch (error) {
            console.error('Failed to start voice recognition:', error);
            this.showFeedback('Failed to start voice recognition', 'error');
        }
    }

    stopListening() {
        if (!this.recognition || !this.isListening) return;

        this.recognition.stop();
    }

    handleResult(event) {
        const results = event.results;
        let bestMatch = null;
        let bestConfidence = 0;

        // Process all results to find the best match
        for (let i = 0; i < results.length; i++) {
            const result = results[i];
            for (let j = 0; j < result.length; j++) {
                const alternative = result[j];
                const transcript = alternative.transcript.toLowerCase().trim();
                const confidence = alternative.confidence;

                console.log(`Voice input: "${transcript}" (confidence: ${confidence})`);

                // Check for exact command matches
                if (this.commands.has(transcript) && confidence > bestConfidence) {
                    bestMatch = { command: transcript, confidence: confidence };
                    bestConfidence = confidence;
                }

                // Check for partial matches
                for (const [command, action] of this.commands.entries()) {
                    if (transcript.includes(command) && confidence > bestConfidence) {
                        bestMatch = { command: command, confidence: confidence };
                        bestConfidence = confidence;
                    }
                }
            }
        }

        if (bestMatch && bestConfidence >= this.confidenceThreshold) {
            this.executeCommand(bestMatch.command);
        } else {
            // Send to server for advanced processing
            this.processWithServer(results[0][0].transcript);
        }
    }

    async processWithServer(transcript) {
        this.showFeedback('Processing command...', 'info');
        this.updateUI('processing');

        try {
            const response = await fetch('/api/voice/command', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ command: transcript })
            });

            const data = await response.json();

            if (response.ok) {
                this.handleServerResponse(data);
            } else {
                this.showFeedback(data.error || 'Command not understood', 'error');
            }
        } catch (error) {
            console.error('Voice command processing error:', error);
            this.showFeedback('Failed to process command', 'error');
        } finally {
            this.updateUI();
        }
    }

    handleServerResponse(data) {
        const result = data.result;
        
        switch (result.action) {
            case 'navigate':
                this.showFeedback(result.message, 'success');
                setTimeout(() => {
                    window.location.href = result.url;
                }, 1000);
                break;
                
            case 'info':
                this.showFeedback(result.message, 'info');
                break;
                
            case 'chat':
                this.showFeedback(result.message, 'warning');
                break;
                
            default:
                this.showFeedback('Command executed', 'success');
        }

        // Play TTS response if available
        if (data.tts_file) {
            this.playTTS(data.tts_file);
        }
    }

    executeCommand(commandText) {
        const command = this.commands.get(commandText);
        
        switch (command.action) {
            case 'navigate':
                this.showFeedback(`Opening ${commandText}...`, 'success');
                setTimeout(() => {
                    window.location.href = command.url;
                }, 1000);
                break;
                
            case 'system':
                this.executeSystemCommand(command.command);
                break;
        }

        this.lastCommand = commandText;
    }

    executeSystemCommand(command) {
        switch (command) {
            case 'stop':
                this.stopListening();
                this.showFeedback('Voice commands stopped', 'info');
                break;
                
            case 'help':
                this.showHelp();
                break;
        }
    }

    handleError(event) {
        let message = 'Voice recognition error';
        
        switch (event.error) {
            case 'no-speech':
                message = 'No speech detected. Try again.';
                break;
            case 'audio-capture':
                message = 'Microphone not accessible';
                break;
            case 'not-allowed':
                message = 'Microphone permission denied';
                break;
            case 'network':
                message = 'Network error occurred';
                break;
        }

        this.showFeedback(message, 'error');
        console.error('Voice recognition error:', event.error);
    }

    updateUI(state = null) {
        const btn = document.getElementById('voiceCommandBtn');
        if (!btn) return;

        btn.classList.remove('listening', 'processing');
        
        if (state === 'processing') {
            btn.classList.add('processing');
        } else if (this.isListening) {
            btn.classList.add('listening');
        }
    }

    showFeedback(message, type = 'info') {
        // Remove existing feedback
        const existing = document.querySelector('.voice-feedback');
        if (existing) {
            existing.remove();
        }

        // Create new feedback
        const feedback = document.createElement('div');
        feedback.className = `voice-feedback ${type}`;
        feedback.textContent = message;
        
        document.body.appendChild(feedback);
        
        // Show with animation
        setTimeout(() => {
            feedback.classList.add('show');
        }, 10);
        
        // Auto-hide after 3 seconds
        setTimeout(() => {
            feedback.classList.remove('show');
            setTimeout(() => {
                if (feedback.parentNode) {
                    feedback.parentNode.removeChild(feedback);
                }
            }, 300);
        }, 3000);
    }

    showHelp() {
        const modal = document.getElementById('voiceHelpModal');
        if (modal) {
            modal.classList.add('show');
        }
    }

    hideHelp() {
        const modal = document.getElementById('voiceHelpModal');
        if (modal) {
            modal.classList.remove('show');
        }
    }

    playTTS(filename) {
        try {
            const audio = new Audio(`/api/audio/${filename}`);
            audio.play().catch(error => {
                console.error('Error playing TTS audio:', error);
            });
        } catch (error) {
            console.error('Error creating audio element:', error);
        }
    }

    // Public methods for external use
    isAvailable() {
        return this.isSupported;
    }

    getCurrentState() {
        return {
            supported: this.isSupported,
            listening: this.isListening,
            lastCommand: this.lastCommand
        };
    }
}

// Initialize voice command system when DOM is loaded
let voiceSystem = null;

document.addEventListener('DOMContentLoaded', function() {
    voiceSystem = new VoiceCommandSystem();
    
    // Make it globally available
    window.voiceSystem = voiceSystem;
    
    // Add keyboard shortcut (Ctrl/Cmd + Shift + V)
    document.addEventListener('keydown', function(e) {
        if ((e.ctrlKey || e.metaKey) && e.shiftKey && e.key === 'V') {
            e.preventDefault();
            if (voiceSystem.isAvailable()) {
                voiceSystem.toggleListening();
            }
        }
    });
});

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = VoiceCommandSystem;
}
