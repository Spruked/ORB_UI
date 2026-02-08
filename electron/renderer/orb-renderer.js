class CursorTrackingOrb {
  constructor() {
    this.orb = document.getElementById('orb');
    this.targetX = window.innerWidth / 2;
    this.targetY = window.innerHeight / 2;
    this.currentX = this.targetX;
    this.currentY = this.targetY;
    this.distance = 350;
    this.smoothing = 0.08;
    
    this.init();
  }
  
  init() {
    document.addEventListener('mousemove', (e) => {
      this.updateTargetPosition(e.clientX, e.clientY);
    });
    
    this.orb.addEventListener('click', () => {
      this.handleOrbClick();
    });
    
    this.orb.addEventListener('contextmenu', (e) => {
      e.preventDefault();
      this.showContextMenu(e.clientX, e.clientY);
    });
    
    this.animate();
  }
  
  updateTargetPosition(mouseX, mouseY) {
    const centerX = window.innerWidth / 2;
    const centerY = window.innerHeight / 2;
    const angle = Math.atan2(mouseY - centerY, mouseX - centerX);
    
    this.targetX = mouseX + Math.cos(angle) * this.distance;
    this.targetY = mouseY + Math.sin(angle) * this.distance;
    
    this.targetX = Math.max(50, Math.min(window.innerWidth - 50, this.targetX));
    this.targetY = Math.max(50, Math.min(window.innerHeight - 50, this.targetY));
  }
  
  animate() {
    this.currentX += (this.targetX - this.currentX) * this.smoothing;
    this.currentY += (this.targetY - this.currentY) * this.smoothing;
    
    this.orb.style.left = `${this.currentX}px`;
    this.orb.style.top = `${this.currentY}px`;
    this.orb.style.transform = 'translate(-50%, -50%)';
    
    requestAnimationFrame(() => this.animate());
  }
  
  handleOrbClick() {
    if (window.voiceRecognition) {
      window.voiceRecognition.speak('Yes? I am listening.');
    }
    this.pulse();
  }
  
  pulse() {
    this.orb.classList.add('pulse');
    setTimeout(() => this.orb.classList.remove('pulse'), 1000);
  }
  
  showContextMenu(x, y) {
    // Remove existing menu
    const existing = document.getElementById('orb-context-menu');
    if (existing) existing.remove();
    
    const menu = document.createElement('div');
    menu.id = 'orb-context-menu';
    menu.style.cssText = `
      position: fixed;
      left: ${x}px;
      top: ${y}px;
      background: #1a1a2e;
      border: 1px solid #4a90e2;
      border-radius: 8px;
      padding: 8px 0;
      z-index: 10000;
      box-shadow: 0 4px 12px rgba(74, 144, 226, 0.3);
      min-width: 120px;
    `;
    
    const settingsItem = document.createElement('div');
    settingsItem.textContent = 'Settings';
    settingsItem.style.cssText = `
      padding: 8px 16px;
      cursor: pointer;
      color: #4a90e2;
      font-size: 14px;
    `;
    settingsItem.onmouseover = () => settingsItem.style.background = 'rgba(74, 144, 226, 0.1)';
    settingsItem.onmouseout = () => settingsItem.style.background = 'transparent';
    settingsItem.onclick = () => {
      menu.remove();
      if (window.onboarding) {
        window.onboarding.showSettings();
      }
    };
    
    const aboutItem = document.createElement('div');
    aboutItem.textContent = 'About ORB';
    aboutItem.style.cssText = `
      padding: 8px 16px;
      cursor: pointer;
      color: #4a90e2;
      font-size: 14px;
    `;
    aboutItem.onmouseover = () => aboutItem.style.background = 'rgba(74, 144, 226, 0.1)';
    aboutItem.onmouseout = () => aboutItem.style.background = 'transparent';
    aboutItem.onclick = () => {
      menu.remove();
      this.showAbout();
    };
    
    const exitItem = document.createElement('div');
    exitItem.textContent = 'Exit';
    exitItem.style.cssText = `
      padding: 8px 16px;
      cursor: pointer;
      color: #e74c3c;
      font-size: 14px;
    `;
    exitItem.onmouseover = () => exitItem.style.background = 'rgba(231, 76, 60, 0.1)';
    exitItem.onmouseout = () => exitItem.style.background = 'transparent';
    exitItem.onclick = () => {
      menu.remove();
      if (window.orbAPI) {
        window.orbAPI.stopAll();
      }
    };
    
    menu.appendChild(settingsItem);
    menu.appendChild(aboutItem);
    menu.appendChild(exitItem);
    document.body.appendChild(menu);
    
    // Close menu on click outside
    document.addEventListener('click', () => menu.remove(), { once: true });
  }
  
  showAbout() {
    const modal = document.createElement('div');
    modal.style.cssText = `
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      height: 100%;
      background: rgba(0,0,0,0.9);
      display: flex;
      justify-content: center;
      align-items: center;
      z-index: 10000;
    `;
    
    modal.innerHTML = `
      <div style="background:#1a1a2e;padding:40px;border-radius:20px;max-width:400px;width:90%;color:white;text-align:center;box-shadow:0 0 40px rgba(74,144,226,0.3);">
        <h1 style="color:#4a90e2;margin-top:0;">SF-ORB</h1>
        <p>Personal Cognitive Assistant</p>
        <p style="font-size:14px;color:#888;">Powered by Caleon Prime</p>
        <p style="font-size:12px;color:#666;">Version 1.0.0</p>
        <button onclick="this.parentElement.parentElement.remove()" style="padding:12px 24px;background:#4a90e2;color:white;border:none;border-radius:8px;cursor:pointer;margin-top:20px;">Close</button>
      </div>
    `;
    
    document.body.appendChild(modal);
  }
}