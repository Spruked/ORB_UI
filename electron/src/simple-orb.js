// Simple ORB UI for Electron with Cursor Following
console.log('Enhanced ORB loading...');

class EnhancedOrb {
  constructor() {
    console.log('Creating Enhanced ORB...');
    this.position = { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    this.targetPosition = { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    this.cursorPosition = { x: window.innerWidth / 2, y: window.innerHeight / 2 };
    this.followDistance = 350; // Distance to maintain from cursor
    this.lerpFactor = 0.05; // Smooth movement factor
    this.isListening = false;
    this.pulseInterval = null;
    this.userName = 'User';
    this.orbName = 'ORB';
    this.orbGender = 'female';
    this.orbColor = '#4A90E2';

    this.loadUserPreferences();
    this.createOrb();
    console.log('About to setup movement...');
    this.setupMovement();
    console.log('About to setup speech recognition...');
    this.setupSpeechRecognition();
    console.log('About to start pulsing...');
    this.startPulsing();
    console.log('About to start animation loop...');
    this.startAnimationLoop();

    console.log('Enhanced ORB created successfully');
  }

  loadUserPreferences() {
    try {
      const prefs = localStorage.getItem('orb_user_preferences');
      if (prefs) {
        const data = JSON.parse(prefs);
        this.userName = data.userName || 'User';
        this.orbName = data.orbName || 'ORB';
        this.orbGender = data.orbGender || 'female';
        this.orbColor = data.orbColor || '#4A90E2';
      }

      // Load vault data
      this.loadVaultData();
    } catch (e) {
      console.log('No saved preferences found');
    }
  }

  loadVaultData() {
    try {
      const response = fetch('./user_vault.json');
      response.then(r => r.json()).then(data => {
        this.vaultData = data;
        this.updateVaultWithCurrentSession();
      }).catch(e => {
        console.log('Vault not found, creating default');
        this.vaultData = {
          user_profile: {
            user_id: 'anonymous_' + Date.now(),
            created_at: new Date().toISOString(),
            last_active: new Date().toISOString(),
            preferences: {
              orb_name: this.orbName,
              orb_gender: this.orbGender,
              orb_color: this.orbColor
            }
          },
          behavior_metadata: {
            total_interactions: 0,
            sessions: []
          }
        };
      });
    } catch (e) {
      console.log('Error loading vault:', e);
    }
  }

  updateVaultWithCurrentSession() {
    if (!this.vaultData) return;

    this.vaultData.user_profile.last_active = new Date().toISOString();
    this.vaultData.user_profile.preferences.orb_name = this.orbName;
    this.vaultData.user_profile.preferences.orb_gender = this.orbGender;
    this.vaultData.user_profile.preferences.orb_color = this.orbColor;

    // Add session data
    const sessionData = {
      start_time: new Date().toISOString(),
      interactions: 0,
      speech_events: 0
    };

    if (!this.vaultData.behavior_metadata.sessions) {
      this.vaultData.behavior_metadata.sessions = [];
    }
    this.vaultData.behavior_metadata.sessions.push(sessionData);

    this.saveVaultData();
  }

  saveVaultData() {
    // In a real implementation, this would save to a secure local file
    // For now, we'll store in localStorage as a demonstration
    localStorage.setItem('orb_vault_data', JSON.stringify(this.vaultData));
  }

  saveUserPreferences() {
    const prefs = {
      userName: this.userName,
      orbName: this.orbName,
      orbGender: this.orbGender,
      orbColor: this.orbColor,
      lastUpdated: new Date().toISOString()
    };
    localStorage.setItem('orb_user_preferences', JSON.stringify(prefs));
  }

  createOrb() {
    // Create the main orb container
    this.orb = document.createElement('div');
    this.orb.style.position = 'fixed';
    this.orb.style.left = `${this.position.x - 50}px`;
    this.orb.style.top = `${this.position.y - 50}px`;
    this.orb.style.width = '100px';
    this.orb.style.height = '100px';
    this.orb.style.borderRadius = '50%';
    this.orb.style.background = `radial-gradient(circle, ${this.orbColor}, #1a1a2e)`;
    this.orb.style.boxShadow = `0 0 30px ${this.orbColor}, inset 0 0 20px rgba(74, 144, 226, 0.5)`;
    this.orb.style.cursor = 'pointer';
    this.orb.style.zIndex = '99999';
    this.orb.style.transition = 'all 0.3s ease';
    this.orb.title = `Click to talk to ${this.orbName}`;

    // Add name label
    this.nameLabel = document.createElement('div');
    this.nameLabel.style.position = 'absolute';
    this.nameLabel.style.top = '-30px';
    this.nameLabel.style.left = '50%';
    this.nameLabel.style.transform = 'translateX(-50%)';
    this.nameLabel.style.color = 'white';
    this.nameLabel.style.fontSize = '12px';
    this.nameLabel.style.fontWeight = 'bold';
    this.nameLabel.style.textShadow = '0 0 5px rgba(0,0,0,0.8)';
    this.nameLabel.style.pointerEvents = 'none';
    this.nameLabel.textContent = this.orbName;
    this.orb.appendChild(this.nameLabel);

    // Add hover effect
    this.orb.addEventListener('mouseenter', () => {
      this.orb.style.boxShadow = `0 0 40px ${this.orbColor}, inset 0 0 25px rgba(74, 144, 226, 0.7)`;
      this.orb.style.transform = 'scale(1.1)';
    });

    this.orb.addEventListener('mouseleave', () => {
      this.orb.style.boxShadow = `0 0 30px ${this.orbColor}, inset 0 0 20px rgba(74, 144, 226, 0.5)`;
      this.orb.style.transform = 'scale(1.0)';
    });

    // Add click effect
    this.orb.addEventListener('click', () => {
      console.log(`${this.orbName} clicked!`);
      this.handleOrbClick();
    });

    document.body.appendChild(this.orb);
    console.log('Enhanced ORB element added to DOM');
  }

  setupMovement() {
    console.log('Setting up cursor tracking...');

    // Track mouse position globally
    document.addEventListener('mousemove', (e) => {
      this.cursorPosition.x = e.clientX;
      this.cursorPosition.y = e.clientY;

      // Calculate ideal position (350px from cursor)
      const dx = e.clientX - this.position.x;
      const dy = e.clientY - this.position.y;
      const distance = Math.sqrt(dx * dx + dy * dy);

      if (distance > 0) {
        // Position ORB at 350px from cursor, opposite direction of current position
        const angle = Math.atan2(dy, dx);
        this.targetPosition.x = e.clientX - Math.cos(angle) * 350;
        this.targetPosition.y = e.clientY - Math.sin(angle) * 350;
      }

      // Keep within screen bounds (with some margin for the ORB size)
      const margin = 60;
      this.targetPosition.x = Math.max(margin, Math.min(window.innerWidth - margin, this.targetPosition.x));
      this.targetPosition.y = Math.max(margin, Math.min(window.innerHeight - margin, this.targetPosition.y));
    });

    // Add visual feedback for mouse movement
    let lastMoveTime = 0;
    document.addEventListener('mousemove', (e) => {
      const now = Date.now();
      if (now - lastMoveTime > 100) { // Throttle feedback
        this.orb.style.transform = 'scale(1.05)';
        setTimeout(() => {
          this.orb.style.transform = 'scale(1.0)';
        }, 150);
        lastMoveTime = now;
      }
    });
  }

  setupSpeechRecognition() {
    if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
      const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      this.recognition = new SpeechRecognition();
      this.recognition.continuous = true;
      this.recognition.interimResults = false;
      this.recognition.lang = 'en-US';

      this.recognition.onresult = (event) => {
        const transcript = event.results[event.results.length - 1][0].transcript.toLowerCase();
        console.log('Speech recognized:', transcript);

        // Check for wake words
        if (transcript.includes('hey orb') || transcript.includes(`hey ${this.orbName.toLowerCase()}`) ||
            transcript.includes('orb') && (transcript.includes('listen') || transcript.includes('talk'))) {
          this.handleWakeWord();
        }
      };

      this.recognition.onend = () => {
        if (this.isListening) {
          this.recognition.start();
        }
      };

      this.recognition.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
      };

      // Start listening
      this.startListening();
    } else {
      console.log('Speech recognition not supported');
    }
  }

  startListening() {
    if (this.recognition) {
      this.isListening = true;
      this.recognition.start();
      console.log('Speech recognition started');
    }
  }

  stopListening() {
    if (this.recognition) {
      this.isListening = false;
      this.recognition.stop();
      console.log('Speech recognition stopped');
    }
  }

  handleWakeWord() {
    console.log(`${this.orbName} summoned!`);
    this.showListeningIndicator();

    // Track speech event in vault
    if (this.vaultData) {
      this.vaultData.behavior_metadata.total_interactions++;
      if (this.vaultData.behavior_metadata.sessions && this.vaultData.behavior_metadata.sessions.length > 0) {
        const currentSession = this.vaultData.behavior_metadata.sessions[this.vaultData.behavior_metadata.sessions.length - 1];
        currentSession.speech_events++;
      }
      this.saveVaultData();
    }

    // Here you would integrate with the backend for actual conversation
    setTimeout(() => {
      this.hideListeningIndicator();
    }, 3000);
  }

  showListeningIndicator() {
    // Clear normal pulsing
    if (this.pulseInterval) {
      clearInterval(this.pulseInterval);
    }

    // Strong listening pulse
    let pulseCount = 0;
    this.listeningPulseInterval = setInterval(() => {
      pulseCount++;
      const intensity = 0.5 + Math.sin(pulseCount * 0.5) * 0.5; // Stronger, faster pulse
      this.orb.style.boxShadow = `0 0 ${40 + intensity * 30}px #34d399, inset 0 0 25px rgba(52, 211, 153, 0.6)`;
      this.orb.style.opacity = 1.0;
    }, 30);

    // Auto-stop after 5 seconds if not manually stopped
    setTimeout(() => {
      if (this.isListening) {
        this.hideListeningIndicator();
      }
    }, 5000);
  }

  hideListeningIndicator() {
    if (this.listeningPulseInterval) {
      clearInterval(this.listeningPulseInterval);
      this.listeningPulseInterval = null;
    }
    // Resume normal pulsing
    this.startPulsing();
  }

  startPulsing() {
    console.log('Starting elegant pulsing...');
    this.pulseInterval = setInterval(() => {
      if (!this.isListening) {
        // Gentle pulse for idle state
        const intensity = 0.8 + Math.sin(Date.now() * 0.003) * 0.2; // Smooth sine wave
        this.orb.style.boxShadow = `0 0 ${25 + intensity * 15}px ${this.orbColor}, inset 0 0 15px rgba(74, 144, 226, 0.3)`;
        this.orb.style.opacity = 0.9 + intensity * 0.1;
      }
    }, 50); // Smooth 20fps pulsing
  }

  startAnimationLoop() {
    console.log('Starting smooth animation loop...');
    const animate = () => {
      // Calculate distance to target
      const dx = this.targetPosition.x - this.position.x;
      const dy = this.targetPosition.y - this.position.y;
      const distance = Math.sqrt(dx * dx + dy * dy);

      // Only move if we're more than 5px from target (prevents jitter)
      if (distance > 5) {
        // Use stronger lerp for more responsive movement
        const lerpFactor = Math.min(0.15, distance / 100); // Adaptive speed based on distance
        this.position.x += dx * lerpFactor;
        this.position.y += dy * lerpFactor;

        this.updatePosition();
      }

      requestAnimationFrame(animate);
    };
    requestAnimationFrame(animate);
  }

  updatePosition() {
    this.orb.style.left = `${this.position.x - 50}px`;
    this.orb.style.top = `${this.position.y - 50}px`;
  }

  handleOrbClick() {
    // Track interaction in vault
    if (this.vaultData) {
      this.vaultData.behavior_metadata.total_interactions++;
      this.saveVaultData();
    }

    this.showOnboarding();
  }

  showOnboarding() {
    // Create onboarding modal
    const modal = document.createElement('div');
    modal.style.position = 'fixed';
    modal.style.top = '0';
    modal.style.left = '0';
    modal.style.width = '100%';
    modal.style.height = '100%';
    modal.style.background = 'rgba(0,0,0,0.8)';
    modal.style.zIndex = '100000';
    modal.style.display = 'flex';
    modal.style.alignItems = 'center';
    modal.style.justifyContent = 'center';

    const content = document.createElement('div');
    content.style.background = '#1a1a2e';
    content.style.padding = '30px';
    content.style.borderRadius = '10px';
    content.style.maxWidth = '500px';
    content.style.color = 'white';
    content.style.fontFamily = 'Arial, sans-serif';

    content.innerHTML = `
      <h2>Welcome to ${this.orbName}!</h2>
      <p>Let's personalize your experience.</p>

      <div style="margin: 20px 0;">
        <label>What should I call you?</label><br>
        <input type="text" id="userName" value="${this.userName}" style="width: 100%; padding: 8px; margin: 5px 0; border-radius: 5px; border: none;">
      </div>

      <div style="margin: 20px 0;">
        <label>What would you like to name your ORB?</label><br>
        <input type="text" id="orbName" value="${this.orbName}" style="width: 100%; padding: 8px; margin: 5px 0; border-radius: 5px; border: none;">
      </div>

      <div style="margin: 20px 0;">
        <label>ORB Gender:</label><br>
        <select id="orbGender" style="width: 100%; padding: 8px; margin: 5px 0; border-radius: 5px; border: none;">
          <option value="female" ${this.orbGender === 'female' ? 'selected' : ''}>Female</option>
          <option value="male" ${this.orbGender === 'male' ? 'selected' : ''}>Male</option>
        </select>
      </div>

      <div style="margin: 20px 0;">
        <label>ORB Color:</label><br>
        <input type="color" id="orbColor" value="${this.orbColor}" style="width: 100%; padding: 8px; margin: 5px 0; border-radius: 5px; border: none; height: 40px;">
      </div>

      <div style="margin: 20px 0; font-size: 12px; color: #888;">
        <p><strong>Privacy Notice:</strong> We only collect anonymous usage metadata to improve your experience. No personal data is shared externally.</p>
        <p><strong>Local Vault:</strong> A personal vault file is created locally to store your preferences and behavior patterns, helping ${this.orbName} learn and improve over time.</p>
        <p><a href="#" id="privacyLink" style="color: #4A90E2;">Privacy Policy</a> | <a href="#" id="termsLink" style="color: #4A90E2;">Terms of Service</a> | <a href="#" id="manualLink" style="color: #4A90E2;">User Manual</a></p>
      </div>

      <button id="saveBtn" style="width: 100%; padding: 12px; background: #4A90E2; color: white; border: none; border-radius: 5px; cursor: pointer;">Save & Continue</button>
    `;

    modal.appendChild(content);
    document.body.appendChild(modal);

    // Add link event listeners
    document.getElementById('privacyLink').addEventListener('click', (e) => {
      e.preventDefault();
      this.showPrivacyPolicy();
    });

    document.getElementById('termsLink').addEventListener('click', (e) => {
      e.preventDefault();
      this.showTermsOfService();
    });

    document.getElementById('manualLink').addEventListener('click', (e) => {
      e.preventDefault();
      this.showUserManual();
    });

    // Handle save button
    document.getElementById('saveBtn').addEventListener('click', () => {
      this.userName = document.getElementById('userName').value;
      this.orbName = document.getElementById('orbName').value;
      this.orbGender = document.getElementById('orbGender').value;
      this.orbColor = document.getElementById('orbColor').value;

      this.saveUserPreferences();
      this.updateOrbAppearance();
      this.updateVaultWithPreferences();

      document.body.removeChild(modal);
      this.showWelcomeMessage();
    });
  }

  updateOrbAppearance() {
    this.orb.style.background = `radial-gradient(circle, ${this.orbColor}, #1a1a2e)`;
    this.orb.style.boxShadow = `0 0 30px ${this.orbColor}, inset 0 0 20px rgba(74, 144, 226, 0.5)`;
    this.nameLabel.textContent = this.orbName;
    this.orb.title = `Click to talk to ${this.orbName}`;
  }

  updateVaultWithPreferences() {
    if (this.vaultData) {
      this.vaultData.user_profile.preferences.orb_name = this.orbName;
      this.vaultData.user_profile.preferences.orb_gender = this.orbGender;
      this.vaultData.user_profile.preferences.orb_color = this.orbColor;
      this.vaultData.privacy_notice.user_consent_given = true;
      this.vaultData.privacy_notice.consent_timestamp = new Date().toISOString();
      this.saveVaultData();
    }
  }

  showPrivacyPolicy() {
    this.showModal(`
      <h2>Privacy Policy</h2>
      <h3>Data Collection</h3>
      <p>We collect anonymous usage metadata including:</p>
      <ul>
        <li>Interaction patterns and frequency</li>
        <li>Cursor movement preferences</li>
        <li>Speech recognition usage (anonymized)</li>
        <li>System performance metrics</li>
      </ul>

      <h3>Data Storage</h3>
      <p>All data is stored locally on your device only. We do not transmit any data to external servers.</p>

      <h3>Data Usage</h3>
      <p>Collected data is used solely to improve your ORB's behavior and personalize your experience.</p>

      <h3>Your Rights</h3>
      <p>You can delete all stored data at any time by clearing your browser's local storage.</p>
    `);
  }

  showTermsOfService() {
    this.showModal(`
      <h2>Terms of Service</h2>
      <h3>License</h3>
      <p>This software is provided "as is" for personal use. Commercial use requires separate licensing.</p>

      <h3>User Responsibilities</h3>
      <ul>
        <li>Use the ORB ethically and responsibly</li>
        <li>Do not attempt to reverse engineer or modify the core system</li>
        <li>Report any bugs or security issues promptly</li>
      </ul>

      <h3>Limitations</h3>
      <p>The ORB is an AI assistant designed to enhance productivity. It is not a substitute for professional advice in any field.</p>

      <h3>Updates</h3>
      <p>We may update these terms at any time. Continued use constitutes acceptance of new terms.</p>
    `);
  }

  showUserManual() {
    this.showModal(`
      <h2>User Manual - ORB Assistant</h2>
      <h3>Getting Started</h3>
      <p>Click on ${this.orbName} or say "Hey ${this.orbName}" to begin interacting.</p>

      <h3>Voice Commands</h3>
      <ul>
        <li>"Hey ${this.orbName}" - Wake up the ORB</li>
        <li>"${this.orbName} help" - Get assistance</li>
        <li>"${this.orbName} settings" - Open preferences</li>
      </ul>

      <h3>Customization</h3>
      <p>You can personalize ${this.orbName}'s appearance, name, and behavior through the settings panel.</p>

      <h3>Privacy & Security</h3>
      <p>All your data stays on your device. The ORB learns from your usage patterns to improve over time.</p>

      <h3>Troubleshooting</h3>
      <p>If ${this.orbName} isn't responding, try refreshing the application or checking your microphone permissions.</p>
    `);
  }

  showModal(content) {
    const modal = document.createElement('div');
    modal.style.position = 'fixed';
    modal.style.top = '0';
    modal.style.left = '0';
    modal.style.width = '100%';
    modal.style.height = '100%';
    modal.style.background = 'rgba(0,0,0,0.8)';
    modal.style.zIndex = '100001';
    modal.style.display = 'flex';
    modal.style.alignItems = 'center';
    modal.style.justifyContent = 'center';

    const contentDiv = document.createElement('div');
    contentDiv.style.background = '#1a1a2e';
    contentDiv.style.padding = '30px';
    contentDiv.style.borderRadius = '10px';
    contentDiv.style.maxWidth = '600px';
    contentDiv.style.maxHeight = '80vh';
    contentDiv.style.overflow = 'auto';
    contentDiv.style.color = 'white';
    contentDiv.style.fontFamily = 'Arial, sans-serif';
    contentDiv.innerHTML = content + '<br><button id="closeModal" style="margin-top: 20px; padding: 10px 20px; background: #4A90E2; color: white; border: none; border-radius: 5px; cursor: pointer;">Close</button>';

    modal.appendChild(contentDiv);
    document.body.appendChild(modal);

    document.getElementById('closeModal').addEventListener('click', () => {
      document.body.removeChild(modal);
    });
  }
}

// Initialize the ORB when the page loads
document.addEventListener('DOMContentLoaded', () => {
  console.log('DOM loaded, initializing Enhanced ORB...');
  new EnhancedOrb();
});

// Also try immediate initialization in case DOMContentLoaded already fired
if (document.readyState !== 'loading') {
  console.log('DOM already ready, initializing immediately');
  new EnhancedOrb();
}

console.log('Enhanced ORB script loaded');
