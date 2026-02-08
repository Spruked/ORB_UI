class OnboardingSystem {
  constructor(mode = 'onboarding') {
    this.mode = mode;
    this.step = 0;
    this.userData = {
      userName: '',
      userEmail: '',
      userInfo: '',
      orbName: '',
      orbGender: 'female',
      orbColor: '#4a90e2',
      acceptedTerms: false,
      acceptedPrivacy: false
    };
    
    if (this.mode === 'onboarding') {
      this.checkFirstRun();
    }
  }
  
  checkFirstRun() {
    if (!localStorage.getItem('orbOnboardingComplete')) {
      this.showOnboarding();
    } else {
      this.loadUserPreferences();
    }
  }
  
  showSettings() {
    this.mode = 'settings';
    this.step = 1; // Skip welcome, go to user info
    this.loadUserPreferences();
    this.showOnboarding();
  }
  
  showOnboarding() {
    const modal = document.createElement('div');
    modal.id = 'onboarding-modal';
    modal.innerHTML = this.getHTML();
    document.body.appendChild(modal);
    
    // For settings mode, start at step 1 and populate fields
    if (this.mode === 'settings') {
      this.step = 1;
      document.querySelector(`[data-step="0"]`).style.display = 'none';
      document.querySelector(`[data-step="1"]`).style.display = 'block';
      this.populateSettingsFields();
    }
  }
  
  getHTML() {
    return `
      <div style="position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.9);display:flex;justify-content:center;align-items:center;z-index:10000;">
        <div style="background:#1a1a2e;padding:40px;border-radius:20px;max-width:500px;width:90%;color:white;box-shadow:0 0 40px rgba(74,144,226,0.3);">
          
          <div class="step" data-step="0">
            <h1 style="color:#4a90e2;margin-top:0;">${this.mode === 'settings' ? 'ORB Settings' : 'Welcome to SF-ORB'}</h1>
            <p>${this.mode === 'settings' ? 'Configure your ORB preferences' : 'Your personal cognitive assistant powered by Caleon Prime.'}</p>
            <button onclick="onboarding.nextStep()" style="padding:12px 24px;background:#4a90e2;color:white;border:none;border-radius:8px;cursor:pointer;">${this.mode === 'settings' ? 'Configure' : 'Get Started'}</button>
            ${this.mode === 'onboarding' ? `<div style="margin-top:20px;font-size:12px;">
              <a href="#" onclick="onboarding.showPrivacy()" style="color:#4a90e2;">Privacy Policy</a> | 
              <a href="#" onclick="onboarding.showTerms()" style="color:#4a90e2;">Terms of Service</a> |
              <a href="#" onclick="onboarding.showManual()" style="color:#4a90e2;">User Manual</a>
            </div>` : ''}
          </div>
          
          <div class="step hidden" data-step="1" style="display:none;">
            <h2 style="color:#4a90e2;">Tell Us About You</h2>
            <input type="text" id="user-name" placeholder="What should I call you?" style="width:100%;padding:12px;margin:10px 0;background:#0f0f1e;border:1px solid #333;color:white;border-radius:8px;">
            <input type="email" id="user-email" placeholder="Your email" style="width:100%;padding:12px;margin:10px 0;background:#0f0f1e;border:1px solid #333;color:white;border-radius:8px;">
            <textarea id="user-info" placeholder="Tell me about yourself (optional)" style="width:100%;padding:12px;margin:10px 0;background:#0f0f1e;border:1px solid #333;color:white;border-radius:8px;height:80px;"></textarea>
            ${this.mode === 'settings' ? `<div style="margin:20px 0;padding:15px;background:rgba(255,255,255,0.05);border-radius:8px;">
              <h3 style="color:#4a90e2;margin-top:0;">ORB Swarm Research</h3>
              <textarea id="research-query" placeholder="Enter your research query..." style="width:100%;padding:12px;margin:10px 0;background:#0f0f1e;border:1px solid #333;color:white;border-radius:8px;height:60px;"></textarea>
              <button onclick="onboarding.requestResearch()" style="padding:10px 20px;background:#2ecc71;color:white;border:none;border-radius:8px;cursor:pointer;">Request Research</button>
            </div>` : ''}
            <p style="font-size:12px;color:#888;">Stored locally only. Metadata improves your experience.</p>
            <button onclick="onboarding.prevStep()" style="padding:12px 24px;background:transparent;color:#4a90e2;border:1px solid #4a90e2;border-radius:8px;cursor:pointer;margin-right:10px;">Back</button>
            <button onclick="onboarding.saveUserInfo()" style="padding:12px 24px;background:#4a90e2;color:white;border:none;border-radius:8px;cursor:pointer;">Continue</button>
          </div>
          
          <div class="step hidden" data-step="2" style="display:none;">
            <h2 style="color:#4a90e2;">Configure Your ORB</h2>
            <input type="text" id="orb-name" placeholder="Name your ORB" style="width:100%;padding:12px;margin:10px 0;background:#0f0f1e;border:1px solid #333;color:white;border-radius:8px;">
            
            <div style="margin:20px 0;">
              <p>Select voice:</p>
              <label style="display:block;margin:10px 0;cursor:pointer;">
                <input type="radio" name="orb-gender" value="female" checked style="margin-right:10px;"> Female Voice
              </label>
              <label style="display:block;margin:10px 0;cursor:pointer;">
                <input type="radio" name="orb-gender" value="male" style="margin-right:10px;"> Male Voice
              </label>
            </div>
            
            <div style="margin:20px 0;">
              <p>Choose color:</p>
              <div style="display:flex;gap:10px;margin-top:10px;">
                <div class="color-opt selected" data-color="#4a90e2" onclick="onboarding.selectColor(this)" style="width:40px;height:40px;border-radius:50%;background:#4a90e2;cursor:pointer;border:3px solid white;"></div>
                <div class="color-opt" data-color="#e74c3c" onclick="onboarding.selectColor(this)" style="width:40px;height:40px;border-radius:50%;background:#e74c3c;cursor:pointer;border:3px solid transparent;"></div>
                <div class="color-opt" data-color="#2ecc71" onclick="onboarding.selectColor(this)" style="width:40px;height:40px;border-radius:50%;background:#2ecc71;cursor:pointer;border:3px solid transparent;"></div>
                <div class="color-opt" data-color="#9b59b6" onclick="onboarding.selectColor(this)" style="width:40px;height:40px;border-radius:50%;background:#9b59b6;cursor:pointer;border:3px solid transparent;"></div>
              </div>
            </div>
            
            <button onclick="onboarding.prevStep()" style="padding:12px 24px;background:transparent;color:#4a90e2;border:1px solid #4a90e2;border-radius:8px;cursor:pointer;margin-right:10px;">Back</button>
            <button onclick="onboarding.saveOrbConfig()" style="padding:12px 24px;background:#4a90e2;color:white;border:none;border-radius:8px;cursor:pointer;">Continue</button>
          </div>
          
          <div class="step hidden" data-step="3" style="display:none;">
            <h2 style="color:#4a90e2;">${this.mode === 'settings' ? 'Save Settings' : 'Legal & Privacy'}</h2>
            ${this.mode === 'onboarding' ? `<label style="display:block;margin:10px 0;cursor:pointer;">
              <input type="checkbox" id="accept-terms" style="margin-right:10px;">
              I agree to <a href="#" onclick="onboarding.showTerms()" style="color:#4a90e2;">Terms of Service</a>
            </label>
            <label style="display:block;margin:10px 0;cursor:pointer;">
              <input type="checkbox" id="accept-privacy" style="margin-right:10px;">
              I agree to <a href="#" onclick="onboarding.showPrivacy()" style="color:#4a90e2;">Privacy Policy</a>
            </label>
            
            <div style="font-size:12px;color:#888;margin:15px 0;padding:10px;background:rgba(255,255,255,0.05);border-radius:8px;">
              <strong>Local Vault:</strong> A secure vault will be created on your device. 
              Data stays local unless you explicitly share it.
            </div>` : ''}
            
            <button onclick="onboarding.prevStep()" style="padding:12px 24px;background:transparent;color:#4a90e2;border:1px solid #4a90e2;border-radius:8px;cursor:pointer;margin-right:10px;">Back</button>
            <button onclick="onboarding.complete()" style="padding:12px 24px;background:#4a90e2;color:white;border:none;border-radius:8px;cursor:pointer;">${this.mode === 'settings' ? 'Save Changes' : 'Complete Setup'}</button>
          </div>
          
        </div>
      </div>
    `;
  }
  
  selectColor(el) {
    document.querySelectorAll('.color-opt').forEach(o => o.style.border = '3px solid transparent');
    el.style.border = '3px solid white';
    el.classList.add('selected');
  }
  
  nextStep() {
    document.querySelector(`[data-step="${this.step}"]`).style.display = 'none';
    this.step++;
    document.querySelector(`[data-step="${this.step}"]`).style.display = 'block';
  }
  
  prevStep() {
    document.querySelector(`[data-step="${this.step}"]`).style.display = 'none';
    this.step--;
    document.querySelector(`[data-step="${this.step}"]`).style.display = 'block';
  }
  
  saveUserInfo() {
    this.userData.userName = document.getElementById('user-name').value;
    this.userData.userEmail = document.getElementById('user-email').value;
    this.userData.userInfo = document.getElementById('user-info').value;
    
    if (!this.userData.userName) {
      alert('Please tell me what to call you!');
      return;
    }
    this.nextStep();
  }
  
  requestResearch() {
    const query = document.getElementById('research-query').value.trim();
    if (!query) {
      alert('Please enter a research query!');
      return;
    }
    if (window.orbAPI) {
      window.orbAPI.requestResearch(query).then(result => {
        alert('Research request sent! Check logs for results.');
        document.getElementById('research-query').value = '';
      }).catch(err => {
        alert('Error sending research request: ' + err.message);
      });
    } else {
      alert('ORB API not available.');
    }
  }
  
  saveOrbConfig() {
    this.userData.orbName = document.getElementById('orb-name').value;
    this.userData.orbGender = document.querySelector('input[name="orb-gender"]:checked').value;
    this.userData.orbColor = document.querySelector('.color-opt.selected').dataset.color;
    
    if (!this.userData.orbName) {
      alert('Please give me a name!');
      return;
    }
    
    if (window.voiceRecognition) {
      window.voiceRecognition.setWakeWord(this.userData.orbName.toLowerCase());
    }
    
    this.nextStep();
  }
  
  complete() {
    if (this.mode === 'onboarding') {
      if (!document.getElementById('accept-terms').checked || !document.getElementById('accept-privacy').checked) {
        alert('Please accept both Terms and Privacy Policy');
        return;
      }
      this.userData.acceptedTerms = true;
      this.userData.acceptedPrivacy = true;
      localStorage.setItem('orbOnboardingComplete', 'true');
    }
    
    localStorage.setItem('orbUserPrefs', JSON.stringify(this.userData));
    
    if (window.orbAPI) {
      window.orbAPI.sendToPython('create-user-vault', this.userData);
    }
    
    this.applySettings();
    document.getElementById('onboarding-modal').remove();
    
    if (this.mode === 'onboarding' && window.voiceRecognition) {
      window.voiceRecognition.speak(
        `Hello ${this.userData.userName}! I am ${this.userData.orbName}. Say "${this.userData.orbName}" to get my attention.`
      );
    } else if (this.mode === 'settings' && window.voiceRecognition) {
      window.voiceRecognition.speak('Settings updated successfully.');
    }
  }
  
  applySettings() {
    const orb = document.getElementById('orb');
    const color = this.userData.orbColor;
    if (orb && color) {
      orb.style.background = `radial-gradient(circle at 30% 30%, ${color}, ${this.darken(color, 40)})`;
      orb.style.boxShadow = `0 0 20px ${color}99`;
    }
  }
  
  darken(color, percent) {
    const num = parseInt(color.replace('#', ''), 16);
    const amt = Math.round(2.55 * percent);
    const R = Math.max((num >> 16) - amt, 0);
    const G = Math.max((num >> 8 & 0x00FF) - amt, 0);
    const B = Math.max((num & 0x0000FF) - amt, 0);
    return '#' + (0x1000000 + R * 0x10000 + G * 0x100 + B).toString(16).slice(1);
  }
  
  loadUserPreferences() {
    const prefs = JSON.parse(localStorage.getItem('orbUserPrefs') || '{}');
    if (prefs.orbName && window.voiceRecognition) {
      window.voiceRecognition.setWakeWord(prefs.orbName.toLowerCase());
    }
    this.userData = prefs;
    this.applySettings();
  }
  
  populateSettingsFields() {
    const prefs = JSON.parse(localStorage.getItem('orbUserPrefs') || '{}');
    
    // Populate user info
    document.getElementById('user-name').value = prefs.userName || '';
    document.getElementById('user-email').value = prefs.userEmail || '';
    document.getElementById('user-info').value = prefs.userInfo || '';
    
    // Populate orb config
    document.getElementById('orb-name').value = prefs.orbName || '';
    
    // Set gender radio
    const genderRadios = document.querySelectorAll('input[name="orb-gender"]');
    genderRadios.forEach(radio => {
      radio.checked = radio.value === (prefs.orbGender || 'female');
    });
    
    // Set color
    const colorOpts = document.querySelectorAll('.color-opt');
    colorOpts.forEach(opt => {
      opt.classList.remove('selected');
      opt.style.border = '3px solid transparent';
      if (opt.dataset.color === (prefs.orbColor || '#4a90e2')) {
        opt.classList.add('selected');
        opt.style.border = '3px solid white';
      }
    });
  }
  
  showPrivacy() { window.open('https://your-domain.com/privacy', '_blank'); }
  showTerms() { window.open('https://your-domain.com/terms', '_blank'); }
  showManual() { window.open('https://your-domain.com/manual', '_blank'); }
}