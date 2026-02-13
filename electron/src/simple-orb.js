// Clean, Simple ORB with Manual Dragging and Dropdown Comms
console.log('🚀 Clean ORB Loading...');

class CleanOrb {
  constructor() {
    this.orb = null;
    this.commsBlock = null;
    this.isDragging = false;
    this.dragOffset = { x: 0, y: 0 };
    this.position = { x: 100, y: 100 }; // Start in top-left corner for visibility
    this.displayInfo = null;
    this.orbName = 'ORB'; // Default name
    this.status = 'ready'; // ready, listening, processing, error
    this.permissions = {
      desktop: false,
      browser: false,
      voice: false
    };
    this.trackingEnabled = false;
    this.mouseTrackingHandler = null;
    this.lastMousePos = {x: window.innerWidth / 2, y: window.innerHeight / 2};
    this.orbState = 'idle';
    this.autonomyLevel = 'medium'; // low, medium, high
    this.idleDriftInterval = null;
    this.isDissolving = false;
    this.windowPassthroughState = null;
    this.passthroughRestoreTimer = null;
    this.isContextMenuOpen = false;
    this.commsOutsideHandler = null;
    this.activeContextMenuCleanup = null;
    this.desktopBounds = { x: 0, y: 0, width: window.innerWidth, height: window.innerHeight };
    this.primaryDisplayBounds = null;
    this.mouseMonitorInterval = null;
    this.mouseInOrbZone = false;
    this.mouseMonitorBusy = false;
    this.init();
  }

  async init() {
    console.log('🔧 ORB Init starting...');
    console.log('Window dimensions:', window.innerWidth, 'x', window.innerHeight);
    console.log('orbAPI available:', !!window.orbAPI);

    // Get display information first
    try {
      if (window.orbAPI && window.orbAPI.getDisplayInfo) {
        this.displayInfo = await window.orbAPI.getDisplayInfo();
        console.log('Display info loaded:', this.displayInfo);
        if (this.displayInfo.totalBounds) {
          this.desktopBounds = this.displayInfo.totalBounds;
        }
        const displays = this.displayInfo.displays || [];
        const primaryDisplay = displays.find((display) => display.primary) || displays[0];
        if (primaryDisplay && primaryDisplay.bounds) {
          this.primaryDisplayBounds = primaryDisplay.bounds;
          const initialPos = this.calculateInitialPosition(primaryDisplay.bounds);
          this.position.x = initialPos.x;
          this.position.y = initialPos.y;
          this.lastMousePos = { x: initialPos.x + 125, y: initialPos.y + 125 };
        } else {
          this.centerOrbWithinDesktop();
        }
      } else {
        console.error('orbAPI.getDisplayInfo not available');
        throw new Error('API not available');
      }
    } catch (error) {
      console.log('Failed to get display info, using defaults:', error);
      this.displayInfo = {
        totalBounds: { x: 0, y: 0, width: window.innerWidth, height: window.innerHeight }
      };
      this.desktopBounds = this.displayInfo.totalBounds;
      this.centerOrbWithinDesktop();
    }

    console.log('Creating ORB...');
    this.createOrb();
    // Global mouse position tracking
    document.addEventListener('mousemove', (e) => {
      this.lastMousePos = {x: e.clientX, y: e.clientY};
    });
    console.log('Setting up dragging...');
    this.setupDragging();
    console.log('Adding effects...');
    this.addEffects();
    console.log('✨ Clean ORB Ready!');

    // Force position update
    console.log('Forcing position update...');
    this.updatePosition();
    this.updateWindowPassthrough(true, true);
    console.log('Final position:', this.position);
  }

  createOrb() {
    // Add CSS animations for orbiting particles
    const style = document.createElement('style');
    style.textContent = `
      @keyframes orbit {
        0% { transform: translate(-50%, -50%) rotate(0deg) translateX(60px) rotate(0deg); }
        100% { transform: translate(-50%, -50%) rotate(360deg) translateX(60px) rotate(-360deg); }
      }
      @keyframes authority-pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.04); }
      }
      @keyframes breathe {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.02); }
      }
    `;
    document.head.appendChild(style);

    // Create the main ORB element
    this.orb = document.createElement('div');
    this.orb.id = 'clean-orb';

    // Basic styling - green/blue gradient, orb with subtle rings
    Object.assign(this.orb.style, {
      position: 'fixed',
      width: '250px', // Smaller size
      height: '250px',
      borderRadius: '50%',
      background: 'radial-gradient(circle at 30% 30%, #00ff88, #0088ff, #004488)',
      boxShadow: `
        0 0 40px #00ff88, 
        0 0 80px #0088ff, 
        0 0 120px #004488,
        inset 0 0 40px rgba(255,255,255,0.4),
        0 0 0 2px rgba(255,255,255,0.1),
        0 0 0 8px rgba(0,255,136,0.05),
        0 0 0 16px rgba(0,136,255,0.03),
        0 0 0 24px rgba(0,68,136,0.02)
      `,
      cursor: 'grab',
      zIndex: '999999',
      transition: 'all 0.3s ease',
      userSelect: 'none',
      pointerEvents: 'auto',
      border: '2px solid rgba(255,255,255,0.3)',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      overflow: 'hidden'
    });

    // Status indicator (small dot at top)
    const statusIndicator = document.createElement('div');
    statusIndicator.id = 'orb-status';
    Object.assign(statusIndicator.style, {
      position: 'absolute',
      top: '15px', // Adjusted for orb
      width: '14px', // Slightly larger status dot
      height: '14px',
      borderRadius: '50%',
      background: '#00ff88',
      boxShadow: '0 0 10px #00ff88',
      transition: 'all 0.3s ease'
    });
    this.orb.appendChild(statusIndicator);

    // ORB name display
    const nameDisplay = document.createElement('div');
    nameDisplay.id = 'orb-name';
    nameDisplay.textContent = this.orbName;
    Object.assign(nameDisplay.style, {
      color: '#ffffff',
      fontSize: '20px', // Larger font for orb
      fontWeight: 'bold',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      textShadow: '0 0 8px rgba(0,255,136,0.8)',
      marginTop: '40px', // Adjusted for orb
      opacity: '0.8',
      transition: 'all 0.3s ease'
    });
    this.orb.appendChild(nameDisplay);

    // Add inner glow
    const innerGlow = document.createElement('div');
    Object.assign(innerGlow.style, {
      position: 'absolute',
      top: '50%',
      left: '50%',
      width: '140px', // Scaled for larger orb
      height: '140px',
      borderRadius: '50%',
      background: 'radial-gradient(circle, rgba(255,255,255,0.9), rgba(255,255,255,0.6), transparent)',
      transform: 'translate(-50%, -50%)',
      pointerEvents: 'none',
      boxShadow: 'inset 0 0 20px rgba(255,255,255,0.8)'
    });
    this.orb.appendChild(innerGlow);

    // Create transparent buttons container (initially hidden)
    const buttonsContainer = document.createElement('div');
    buttonsContainer.id = 'orb-buttons';
    Object.assign(buttonsContainer.style, {
      position: 'absolute',
      top: '50%',
      left: '50%',
      transform: 'translate(-50%, -50%)',
      display: 'flex',
      flexDirection: 'column',
      gap: '8px',
      opacity: '0',
      pointerEvents: 'none',
      transition: 'all 0.3s ease',
      zIndex: '1000000'
    });

    // Desktop permissions button
    const desktopBtn = this.createPermissionButton('🖥️', 'Desktop Access', 'desktop');
    buttonsContainer.appendChild(desktopBtn);

    // Browser permissions button
    const browserBtn = this.createPermissionButton('🌐', 'Browser Access', 'browser');
    buttonsContainer.appendChild(browserBtn);

    // Voice/Listening button
    const voiceBtn = this.createPermissionButton('🎤', 'Voice & Listening', 'voice');
    buttonsContainer.appendChild(voiceBtn);

    this.orb.appendChild(buttonsContainer);

    // Add orbiting particles for premium effect
    for (let i = 0; i < 6; i++) {
      const particle = document.createElement('div');
      const angle = (i / 6) * Math.PI * 2;
      const radius = 60;

      Object.assign(particle.style, {
        position: 'absolute',
        top: '50%',
        left: '50%',
        width: '4px',
        height: '4px',
        borderRadius: '50%',
        background: '#00ffff',
        boxShadow: '0 0 8px #00ffff',
        pointerEvents: 'none',
        transform: `translate(-50%, -50%) translate(${Math.cos(angle) * radius}px, ${Math.sin(angle) * radius}px)`,
        animation: `orbit 8s linear infinite`,
        animationDelay: `${i * 0.3}s`
      });

      this.orb.appendChild(particle);
    }

    // Add to DOM
    console.log('Adding ORB to DOM...');
    document.body.appendChild(this.orb);
    console.log('ORB added to DOM, element:', this.orb);
    console.log('ORB style:', this.orb.style.cssText);
    this.updatePosition();
    console.log('ORB positioned at:', this.position);
    this.updateOrbSize();
    this.startIdleDrift();
    this.startMouseProximityMonitor();
    window.orbInstance = this;
  }

  updateOrbSize() {
    const sizeMap = {
      idle: 1.0,        // Base scale
      thinking: 1.25,   // 25% larger
      alert: 1.5,       // 50% larger
      converged: 1.375, // 37.5% larger
          this.clampPosition();
      this.orb.style.animation = 'breathe 8s ease-in-out infinite';
    } else {
      this.orb.style.animation = 'none';
    }

    clampPosition() {
      const orbSize = this.orb?.offsetWidth || 250;
      const maxX = Math.max(0, (window.innerWidth || 0) - orbSize);
      const maxY = Math.max(0, (window.innerHeight || 0) - orbSize);
      this.position.x = Math.max(0, Math.min(maxX, this.position.x));
      this.position.y = Math.max(0, Math.min(maxY, this.position.y));
    }

    calculateInitialPosition(displayBounds) {
      const orbSize = 250;
      const offsetX = this.desktopBounds?.x || 0;
      const offsetY = this.desktopBounds?.y || 0;
      const localX = displayBounds.x - offsetX;
      const localY = displayBounds.y - offsetY;
      const tentativeX = localX + (displayBounds.width / 2) - (orbSize / 2);
      const tentativeY = localY + (displayBounds.height / 2) - (orbSize / 2);
      const maxX = Math.max(0, (window.innerWidth || this.desktopBounds.width || orbSize) - orbSize);
      const maxY = Math.max(0, (window.innerHeight || this.desktopBounds.height || orbSize) - orbSize);
      return {
        x: Math.max(0, Math.min(maxX, tentativeX)),
        y: Math.max(0, Math.min(maxY, tentativeY))
      };
    }

    centerOrbWithinDesktop() {
      const orbSize = 250;
      const width = window.innerWidth || this.desktopBounds.width || orbSize;
      const height = window.innerHeight || this.desktopBounds.height || orbSize;
      this.position.x = Math.max(0, (width / 2) - (orbSize / 2));
      this.position.y = Math.max(0, (height / 2) - (orbSize / 2));
      this.clampPosition();
    }

    getDesktopOffset() {
      return {
        x: this.desktopBounds?.x || 0,
        y: this.desktopBounds?.y || 0
      };
    }

    getOrbGlobalBounds(padding = 0) {
      const orbSize = this.orb?.offsetWidth || 250;
      const offset = this.getDesktopOffset();
      const left = this.position.x + offset.x - padding;
      const top = this.position.y + offset.y - padding;
      return {
        left,
        right: left + orbSize + (padding * 2),
        top,
        bottom: top + orbSize + (padding * 2)
      };
    }

    startMouseProximityMonitor() {
      if (!window.orbAPI || !window.orbAPI.getMousePosition) return;
      if (this.mouseMonitorInterval) clearInterval(this.mouseMonitorInterval);
      this.mouseMonitorInterval = setInterval(async () => {
        if (this.isDissolving) return;
        if (this.mouseMonitorBusy) return;
        this.mouseMonitorBusy = true;
        try {
          const mousePoint = await window.orbAPI.getMousePosition();
          if (!mousePoint) return;
          const offset = this.getDesktopOffset();
          this.lastMousePos = {
            x: mousePoint.x - offset.x,
            y: mousePoint.y - offset.y
          };
          const bounds = this.getOrbGlobalBounds(20);
          const withinOrb = mousePoint.x >= bounds.left && mousePoint.x <= bounds.right && mousePoint.y >= bounds.top && mousePoint.y <= bounds.bottom;
          if (withinOrb && !this.mouseInOrbZone) {
            this.mouseInOrbZone = true;
            this.updateWindowPassthrough(false);
          } else if (!withinOrb && this.mouseInOrbZone && !this.isDragging && !this.commsBlock && !this.isContextMenuOpen) {
            this.mouseInOrbZone = false;
            this.updateWindowPassthrough(true);
          }
        } catch (monitorError) {
          console.error('Mouse proximity monitor error:', monitorError);
        } finally {
          this.mouseMonitorBusy = false;
        }
      }, 120);
    }
  }

  startIdleDrift() {
    if (this.idleDriftInterval) clearInterval(this.idleDriftInterval);
    const driftSpeed = { low: 3000, medium: 1500, high: 750 }[this.autonomyLevel] || 1500;
    this.idleDriftInterval = setInterval(() => {
      if (this.orbState === 'idle' && !this.isDragging && !this.trackingEnabled) {
        // Subtle drift: move 1-3px randomly for smoother feel
        const driftX = (Math.random() - 0.5) * 4; // -2 to 2
        const driftY = (Math.random() - 0.5) * 4;
        this.position.x += driftX;
        this.position.y += driftY;
        // Keep within bounds
        if (this.displayInfo && this.displayInfo.totalBounds) {
          const bounds = this.displayInfo.totalBounds;
          this.position.x = Math.max(bounds.x, Math.min(bounds.x + bounds.width - 250, this.position.x));
          this.position.y = Math.max(bounds.y, Math.min(bounds.y + bounds.height - 250, this.position.y));
        }
        this.updatePosition();
      }
    }, driftSpeed);
  }

  updateWindowPassthrough(shouldPassthrough, force = false) {
    if (!window.orbAPI || !window.orbAPI.setMousePassthrough) return;
    if (!force && this.windowPassthroughState === shouldPassthrough) return;
    window.orbAPI.setMousePassthrough(shouldPassthrough);
    this.windowPassthroughState = shouldPassthrough;
  }

  claimMouseFocus() {
    clearTimeout(this.passthroughRestoreTimer);
    this.mouseInOrbZone = true;
    this.updateWindowPassthrough(false);
  }

  schedulePassthroughRestore(delay = 200) {
    clearTimeout(this.passthroughRestoreTimer);
    this.passthroughRestoreTimer = setTimeout(() => {
      if (!this.commsBlock && !this.isContextMenuOpen && !this.isDragging && !this.isDissolving) {
        this.mouseInOrbZone = false;
        this.updateWindowPassthrough(true);
      }
    }, delay);
  }

  createPermissionButton(icon, label, type) {
    const button = document.createElement('div');
    Object.assign(button.style, {
      width: '60px', // Larger buttons for bigger orb
      height: '60px',
      borderRadius: '50%',
      background: 'rgba(0, 20, 40, 0.8)',
      border: '1px solid rgba(0, 255, 136, 0.5)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      fontSize: '24px', // Larger icons
      cursor: 'pointer',
      transition: 'all 0.2s ease',
      backdropFilter: 'blur(10px)',
      boxShadow: '0 2px 8px rgba(0, 255, 136, 0.3)',
      position: 'relative'
    });

    button.textContent = icon;
    button.title = label;

    // Add permission status indicator
    const statusDot = document.createElement('div');
    Object.assign(statusDot.style, {
      position: 'absolute',
      top: '4px',
      right: '4px',
      width: '10px', // Larger status dot
      height: '10px',
      borderRadius: '50%',
      background: this.permissions[type] ? '#00ff88' : '#ff4444',
      border: '1px solid rgba(255, 255, 255, 0.8)'
    });
    button.appendChild(statusDot);

    // Hover effects
    button.onmouseenter = () => {
      button.style.background = 'rgba(0, 255, 136, 0.2)';
      button.style.borderColor = '#00ff88';
      button.style.boxShadow = '0 4px 12px rgba(0, 255, 136, 0.5)';
      button.style.transform = 'scale(1.1)';
    };

    button.onmouseleave = () => {
      button.style.background = 'rgba(0, 20, 40, 0.8)';
      button.style.borderColor = 'rgba(0, 255, 136, 0.5)';
      button.style.boxShadow = '0 2px 8px rgba(0, 255, 136, 0.3)';
      button.style.transform = 'scale(1.0)';
    };

    // Click handler
    button.onclick = (e) => {
      e.stopPropagation();
      this.togglePermission(type);
    };

    // Right-click menu
    button.oncontextmenu = (e) => {
      e.preventDefault();
      e.stopPropagation();
      this.showButtonContextMenu(e, type);
    };

    return button;
  }

  setupDragging() {
    console.log('🎯 Setting up manual dragging...');

    // Add visual feedback that ORB is draggable
    this.orb.style.cursor = 'grab';

    // Mouse down - start dragging
    this.orb.addEventListener('mousedown', (e) => {
      if (e.button === 0) { // Left click only
        this.isDragging = true;
        this.dragOffset.x = e.clientX - this.position.x;
        this.dragOffset.y = e.clientY - this.position.y;
        this.orb.style.cursor = 'grabbing';
        this.orb.style.transform = 'scale(1.1)';
        this.claimMouseFocus();
        e.preventDefault();
        console.log('Started dragging ORB');
      }
    });

    // Mouse move - drag the orb
    document.addEventListener('mousemove', (e) => {
      if (this.isDragging) {
        this.position.x = e.clientX - this.dragOffset.x;
        this.position.y = e.clientY - this.dragOffset.y;
        this.clampPosition();

        this.updatePosition();
      }
    });

    // Mouse up - stop dragging
    document.addEventListener('mouseup', (e) => {
      if (this.isDragging) {
        this.isDragging = false;
        this.orb.style.cursor = 'grab';
        this.orb.style.transform = 'scale(1.0)';
        this.schedulePassthroughRestore();
        console.log('Stopped dragging ORB');
      }
    });

    // Click event for comms (only if not dragging)
    this.orb.addEventListener('click', (e) => {
      if (!this.isDragging) {
        console.log('🎯 ORB clicked!');
        this.toggleCommsBlock();
        e.stopPropagation();
      }
    });

    console.log('✅ Dragging setup complete');
  }

  togglePermission(type) {
    this.permissions[type] = !this.permissions[type];
    console.log(`${type} permission ${this.permissions[type] ? 'enabled' : 'disabled'}`);

    // Update button status dot
    const buttons = this.orb.querySelectorAll('#orb-buttons > div');
    buttons.forEach((btn, index) => {
      const statusDot = btn.querySelector('div');
      if (statusDot) {
        const permType = ['desktop', 'browser', 'voice'][index];
        statusDot.style.background = this.permissions[permType] ? '#00ff88' : '#ff4444';
      }
    });

    // Show feedback
    this.showResponse(`${type.charAt(0).toUpperCase() + type.slice(1)} ${this.permissions[type] ? 'enabled' : 'disabled'}`);
  }

  updateStatus(newStatus) {
    this.status = newStatus;
    const statusIndicator = this.orb.querySelector('#orb-status');
    if (statusIndicator) {
      let color, shadow;
      switch (newStatus) {
        case 'ready':
          color = '#00ff88';
          shadow = '0 0 8px #00ff88';
          break;
        case 'listening':
          color = '#ffff00';
          shadow = '0 0 12px #ffff00';
          break;
        case 'processing':
          color = '#ff8800';
          shadow = '0 0 12px #ff8800';
          break;
        case 'error':
          color = '#ff4444';
          shadow = '0 0 12px #ff4444';
          break;
        default:
          color = '#00ff88';
          shadow = '0 0 8px #00ff88';
      }
      // Update orb state and size
      const stateMap = {
        ready: 'idle',
        listening: 'alert',
        processing: 'thinking',
        error: 'alert'
      };
      this.orbState = stateMap[newStatus] || 'idle';
      this.updateOrbSize();
      statusIndicator.style.background = color;
      statusIndicator.style.boxShadow = shadow;
    }
    console.log('Status updated to:', newStatus);
  }

  renameOrb(newName) {
    if (newName && newName.trim()) {
      this.orbName = newName.trim();
      const nameDisplay = this.orb.querySelector('#orb-name');
      if (nameDisplay) {
        nameDisplay.textContent = this.orbName;
      }
      console.log('ORB renamed to:', this.orbName);
      this.showResponse(`ORB renamed to "${this.orbName}"`);
    }
  }

  changeTheme(colors) {
    // Update orb background and boxShadow
    this.orb.style.background = `radial-gradient(circle at 30% 30%, ${colors[0]}, ${colors[1]}, ${colors[2]})`;
    this.orb.style.boxShadow = `
      0 0 40px ${colors[0]}, 
      0 0 80px ${colors[1]}, 
      0 0 120px ${colors[2]},
      inset 0 0 40px rgba(255,255,255,0.4),
      0 0 0 2px rgba(255,255,255,0.1),
      0 0 0 8px rgba(${this.hexToRgb(colors[0])},0.05),
      0 0 0 16px rgba(${this.hexToRgb(colors[1])},0.03),
      0 0 0 24px rgba(${this.hexToRgb(colors[2])},0.02)
    `;
    // Update status indicator to match theme
    const statusIndicator = this.orb.querySelector('#orb-status');
    if (statusIndicator) {
      statusIndicator.style.background = colors[0];
      statusIndicator.style.boxShadow = `0 0 10px ${colors[0]}`;
    }
    // Update name textShadow
    const nameDisplay = this.orb.querySelector('#orb-name');
    if (nameDisplay) {
      nameDisplay.style.textShadow = `0 0 8px rgba(${this.hexToRgb(colors[0])},0.8)`;
    }
    console.log('Theme changed to:', colors);
    this.showResponse('Theme updated!');
  }

  hexToRgb(hex) {
    const result = /^#?([a-f\d]{2})([a-f\d]{2})([a-f\d]{2})$/i.exec(hex);
    return result ? `${parseInt(result[1], 16)}, ${parseInt(result[2], 16)}, ${parseInt(result[3], 16)}` : '255,255,255';
  }

  setCenterImage(file) {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      // Remove existing image if any
      const existingImg = this.orb.querySelector('#orb-center-image');
      if (existingImg) existingImg.remove();
      
      const img = document.createElement('img');
      img.id = 'orb-center-image';
      img.src = e.target.result;
      Object.assign(img.style, {
        position: 'absolute',
        top: '50%',
        left: '50%',
        transform: 'translate(-50%, -50%)',
        width: '100px',
        height: '100px',
        borderRadius: '50%',
        objectFit: 'cover',
        pointerEvents: 'none',
        zIndex: '1'
      });
      this.orb.appendChild(img);
      this.showResponse('Center image set!');
    };
    reader.readAsDataURL(file);
  }

  showButtonContextMenu(e, type) {
    // Remove existing menu
    if (this.activeContextMenuCleanup) {
      this.activeContextMenuCleanup();
      this.activeContextMenuCleanup = null;
    }
    const existingMenu = document.querySelector('#orb-context-menu');
    if (existingMenu) existingMenu.remove();

    const menu = document.createElement('div');
    menu.id = 'orb-context-menu';
    Object.assign(menu.style, {
      position: 'fixed',
      top: `${e.clientY}px`,
      left: `${e.clientX}px`,
      background: 'rgba(255, 255, 255, 0.98)',
      border: '1px solid #00ffff',
      borderRadius: '6px',
      padding: '5px 0',
      zIndex: '10001',
      boxShadow: '0 4px 12px rgba(0, 255, 255, 0.3)',
      minWidth: '120px'
    });

    let handleOutside;
    const closeMenu = () => {
      if (menu.isConnected) menu.remove();
      if (handleOutside) {
        document.removeEventListener('click', handleOutside);
      }
      this.isContextMenuOpen = false;
      this.schedulePassthroughRestore();
      if (this.activeContextMenuCleanup === closeMenu) {
        this.activeContextMenuCleanup = null;
      }
    };

    handleOutside = (evt) => {
      if (!menu.contains(evt.target)) {
        closeMenu();
      }
    };

    const options = [
      { text: 'Toggle', action: () => this.togglePermission(type) },
      { text: 'Info', action: () => this.showResponse(`${type.charAt(0).toUpperCase() + type.slice(1)} permission: ${this.permissions[type] ? 'Enabled' : 'Disabled'}`) },
      { text: 'Reset', action: () => { this.permissions[type] = false; this.updatePermissionButtons(); this.showResponse(`${type} permission reset`); } }
    ];

    options.forEach(opt => {
      const item = document.createElement('div');
      item.textContent = opt.text;
      Object.assign(item.style, {
        padding: '8px 12px',
        color: '#000000',
        cursor: 'pointer',
        fontSize: '14px',
        fontFamily: 'system-ui, -apple-system, sans-serif'
      });
      item.onmouseover = () => item.style.background = 'rgba(0, 255, 255, 0.1)';
      item.onmouseout = () => item.style.background = 'none';
      item.onclick = () => {
        opt.action();
        closeMenu();
      };
      menu.appendChild(item);
    });

    document.body.appendChild(menu);

    this.isContextMenuOpen = true;
    this.claimMouseFocus();
    setTimeout(() => document.addEventListener('click', handleOutside), 10);
    this.activeContextMenuCleanup = closeMenu;
  }

  showOrbContextMenu(e) {
    e.preventDefault();
    e.stopPropagation();

    if (this.activeContextMenuCleanup) {
      this.activeContextMenuCleanup();
      this.activeContextMenuCleanup = null;
    }

    const existingMenu = document.querySelector('#orb-root-context');
    if (existingMenu) existingMenu.remove();

    const menu = document.createElement('div');
    menu.id = 'orb-root-context';
    Object.assign(menu.style, {
      position: 'fixed',
      top: `${e.clientY}px`,
      left: `${e.clientX}px`,
      background: 'rgba(255, 255, 255, 0.98)',
      border: '1px solid rgba(0, 255, 136, 0.4)',
      borderRadius: '10px',
      padding: '6px 0',
      boxShadow: '0 12px 30px rgba(0, 0, 0, 0.25)',
      minWidth: '200px',
      zIndex: '1000001',
      backdropFilter: 'blur(12px)',
      fontFamily: 'system-ui, -apple-system, sans-serif'
    });

    let dismissHandler;
    const closeMenu = () => {
      if (menu.isConnected) menu.remove();
      if (dismissHandler) {
        document.removeEventListener('click', dismissHandler);
      }
      this.isContextMenuOpen = false;
      this.schedulePassthroughRestore();
      if (this.activeContextMenuCleanup === closeMenu) {
        this.activeContextMenuCleanup = null;
      }
    };

    dismissHandler = (evt) => {
      if (!menu.contains(evt.target)) {
        closeMenu();
      }
    };

    const options = [
      { label: 'Summon to Cursor', action: () => this.summonToCursor() },
      { label: this.trackingEnabled ? 'Disable Mouse Tracking' : 'Enable Mouse Tracking', action: () => this.toggleMouseTracking() },
      { label: this.commsBlock ? 'Hide Comms Panel' : 'Open Comms Panel', action: () => this.toggleCommsBlock() },
      { label: 'Restart ORB', action: () => window.location.reload() },
      { separator: true },
      { label: 'Rename ORB', action: () => {
          const nextName = prompt('Enter new ORB name:', this.orbName);
          if (nextName) this.renameOrb(nextName);
        }
      },
      { label: 'Diagnostics', action: () => {
          this.showResponse(`Status: ${this.status}\nDesktop: ${this.permissions.desktop}\nBrowser: ${this.permissions.browser}\nVoice: ${this.permissions.voice}`);
        }
      },
      { separator: true },
      { label: 'Wind Dissolve Exit', accent: true, action: () => this.dissolveOrb() }
    ];

    options.forEach((opt) => {
      if (opt.separator) {
        const divider = document.createElement('div');
        divider.style.cssText = 'height:1px; margin:4px 12px; background: rgba(0,0,0,0.08)';
        menu.appendChild(divider);
        return;
      }

      const item = document.createElement('div');
      item.textContent = opt.label;
      Object.assign(item.style, {
        padding: '8px 18px',
        fontSize: '14px',
        cursor: 'pointer',
        color: opt.accent ? '#004433' : '#041423',
        fontWeight: opt.accent ? '600' : '400',
        transition: 'background 0.2s ease, transform 0.2s ease'
      });

      item.onmouseenter = () => {
        item.style.background = 'rgba(0, 255, 136, 0.12)';
        item.style.transform = 'translateX(4px)';
      };
      item.onmouseleave = () => {
        item.style.background = 'transparent';
        item.style.transform = 'translateX(0)';
      };
      item.onclick = () => {
        opt.action();
        closeMenu();
      };
      menu.appendChild(item);
    });

    document.body.appendChild(menu);
    this.isContextMenuOpen = true;
    this.claimMouseFocus();
    setTimeout(() => document.addEventListener('click', dismissHandler), 50);
    this.activeContextMenuCleanup = closeMenu;
  }

  dissolveOrb() {
    if (this.isDissolving) return;
    this.isDissolving = true;
    if (this.mouseMonitorInterval) {
      clearInterval(this.mouseMonitorInterval);
      this.mouseMonitorInterval = null;
    }
    this.mouseInOrbZone = false;
    this.updateWindowPassthrough(true);

    const orbRect = this.orb.getBoundingClientRect();
    const centerX = orbRect.left + orbRect.width / 2;
    const centerY = orbRect.top + orbRect.height / 2;

    // Soften orb before particles burst
    this.orb.style.transition = 'transform 0.8s ease-out, opacity 0.8s ease-out, filter 0.8s ease-out';
    this.orb.style.transform = 'scale(1.18)';
    this.orb.style.opacity = '0';
    this.orb.style.filter = 'blur(10px) saturate(140%)';
    this.orb.style.pointerEvents = 'none';

    // Create particle burst
    const burst = document.createElement('div');
    burst.id = 'particle-burst';
    Object.assign(burst.style, {
      position: 'fixed',
      top: `${centerY}px`,
      left: `${centerX}px`,
      width: '280px',
      height: '280px',
      transform: 'translate(-50%, -50%)',
      pointerEvents: 'none',
      zIndex: '999998'
    });

    for (let i = 0; i < 520; i++) {
      const particle = document.createElement('div');
      const angle = Math.random() * 360;
      const distance = 90 + Math.random() * 240;
      const delay = Math.random() * 0.6;
      const hue = 180 + Math.random() * 120;
      const size = 2 + Math.random() * 3.5;
      const angleRad = (angle * Math.PI) / 180;
      const finalX = distance * Math.cos(angleRad);
      const finalY = distance * Math.sin(angleRad);
      particle.className = 'orb-wind-particle';
      Object.assign(particle.style, {
        position: 'absolute',
        top: '50%',
        left: '50%',
        width: `${size}px`,
        height: `${size}px`,
        background: `radial-gradient(circle, hsla(${hue}, 100%, 90%, 0.95), hsla(${hue}, 85%, 60%, 0.35))`,
        borderRadius: '50%',
        boxShadow: `0 0 10px hsla(${hue}, 100%, 80%, 0.9)`,
        transform: 'translate(-50%, -50%)',
        opacity: '0',
        filter: 'blur(0.4px)',
        mixBlendMode: 'screen',
        animation: `wind-burst ${1.8 + Math.random() * 0.9}s ease-out forwards, wind-drift 2.4s linear forwards`,
        animationDelay: `${delay}s`
      });
      particle.style.setProperty('--angle', `${angle}deg`);
      particle.style.setProperty('--distance', `${distance}px`);
      particle.style.setProperty('--delay', `${delay}s`);
      particle.style.setProperty('--hue', `${hue}`);
      particle.style.setProperty('--finalX', `${finalX}px`);
      particle.style.setProperty('--finalY', `${finalY}px`);
      burst.appendChild(particle);
    }

    document.body.appendChild(burst);

    // Add burst animation CSS
    const style = document.createElement('style');
    style.textContent = `
      @keyframes wind-burst {
        0% {
          transform: translate(-50%, -50%) scale(0.4);
          opacity: 0;
        }
        12% {
          transform: translate(-50%, -50%) scale(1);
          opacity: 1;
        }
        100% {
          transform:
            translate(-50%, -50%)
            translateX(var(--finalX))
            translateY(var(--finalY))
            scale(0.05);
          opacity: 0;
        }
      }

      @keyframes wind-drift {
        0%   { transform: translateX(0); }
        100% { transform: translateX(-90px); }
      }

      .orb-wind-particle::after {
        content: '';
        position: absolute;
        top: 50%;
        left: 50%;
        width: 200%;
        height: 40%;
        border-radius: 999px;
        background: linear-gradient(90deg, hsla(var(--hue), 80%, 90%, 0.5), transparent);
        transform: translate(-50%, -50%) rotate(calc(var(--angle)));
        filter: blur(4px);
        opacity: 0.5;
        animation: trail-fade 1.4s ease-out forwards;
        animation-delay: var(--delay);
      }

      @keyframes trail-fade {
        0% { opacity: 0.6; }
        100% { opacity: 0; }
      }
    `;
    document.head.appendChild(style);

    // Hide orb body shortly after fade
    setTimeout(() => {
      this.orb.style.display = 'none';
    }, 700);

    // Remove after animation
    setTimeout(() => {
      burst.remove();
      style.remove();
      this.isDissolving = false;
      // Hide window
      if (window.orbAPI && window.orbAPI.hideWindow) {
        window.orbAPI.hideWindow();
      } else {
        // Fallback: close window
        window.close();
      }
    }, 2500);
  }

  updatePermissionButtons() {
    const buttons = this.orb.querySelectorAll('#orb-buttons > div');
    buttons.forEach((btn, index) => {
      const statusDot = btn.querySelector('div');
      if (statusDot) {
        const permType = ['desktop', 'browser', 'voice'][index];
        statusDot.style.background = this.permissions[permType] ? '#00ff88' : '#ff4444';
      }
    });
  }

  startMouseTracking() {
    if (this.mouseTrackingHandler) return;
    this.updateWindowPassthrough(false, true);
    this.mouseTrackingHandler = (e) => {
      if (this.isDragging) return; // Don't track while dragging
      const mouseX = e.clientX;
      const mouseY = e.clientY;
      // Offset to center the orb on mouse
      this.position.x = mouseX - 125; // 250/2 = 125
      this.position.y = mouseY - 125;
      this.updatePosition();
    };
    document.addEventListener('mousemove', this.mouseTrackingHandler);
    console.log('Mouse tracking started');
  }

  stopMouseTracking() {
    if (this.mouseTrackingHandler) {
      document.removeEventListener('mousemove', this.mouseTrackingHandler);
      this.mouseTrackingHandler = null;
      console.log('Mouse tracking stopped');
      this.schedulePassthroughRestore();
    }
  }

  toggleMouseTracking() {
    this.trackingEnabled = !this.trackingEnabled;
    if (this.trackingEnabled) {
      this.startMouseTracking();
    } else {
      this.stopMouseTracking();
    }
    this.showResponse(`Mouse tracking ${this.trackingEnabled ? 'enabled' : 'disabled'}`);
  }

  summonToCursor() {
    // Move to last known mouse position
    this.position.x = this.lastMousePos.x - 125;
    this.position.y = this.lastMousePos.y - 125;
    this.clampPosition();
    this.updatePosition();
    this.showResponse('ORB summoned to cursor!');
  }

  toggleCommsBlock() {
    // If comms block exists, remove it
    if (this.commsBlock) {
      if (this.commsOutsideHandler) {
        document.removeEventListener('click', this.commsOutsideHandler);
        this.commsOutsideHandler = null;
      }
      this.commsBlock.remove();
      this.commsBlock = null;
      console.log('Comms block closed');
      this.schedulePassthroughRestore();
      return;
    }

    this.claimMouseFocus();

    // Create dropdown comms block
    this.commsBlock = document.createElement('div');
    this.commsBlock.id = 'orb-comms-block';
    Object.assign(this.commsBlock.style, {
      position: 'fixed',
      top: `${this.position.y + 120}px`, // Drop down from orb
      left: `${this.position.x - 50}px`, // Center on orb
      width: '350px',
      background: 'rgba(0, 10, 30, 0.98)',
      border: '2px solid #00ffff',
      borderRadius: '15px',
      padding: '20px',
      zIndex: '10000',
      boxShadow: '0 8px 32px rgba(0, 255, 255, 0.3), 0 0 0 1px rgba(255, 255, 255, 0.1)',
      backdropFilter: 'blur(20px)',
      transform: 'translateY(-10px) scale(0.95)',
      opacity: '0',
      transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
      pointerEvents: 'auto'
    });

    // Animate in
    setTimeout(() => {
      this.commsBlock.style.transform = 'translateY(0) scale(1)';
      this.commsBlock.style.opacity = '1';
    }, 10);

    // Header
    const header = document.createElement('div');
    header.style.cssText = `
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 15px;
      padding-bottom: 10px;
      border-bottom: 1px solid rgba(0, 255, 255, 0.3);
    `;

    const title = document.createElement('h3');
    title.textContent = '🤖 ORB Assistant';
    title.style.cssText = `
      color: #00ffff;
      margin: 0;
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 16px;
      font-weight: 600;
    `;

    const closeBtn = document.createElement('button');
    closeBtn.textContent = '×';
    closeBtn.style.cssText = `
      background: none;
      border: none;
      color: #00ffff;
      font-size: 24px;
      cursor: pointer;
      padding: 0;
      width: 30px;
      height: 30px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: background 0.2s;
    `;
    closeBtn.onmouseover = () => closeBtn.style.background = 'rgba(0, 255, 255, 0.1)';
    closeBtn.onmouseout = () => closeBtn.style.background = 'none';
    closeBtn.onclick = () => this.toggleCommsBlock();

    header.appendChild(title);
    header.appendChild(closeBtn);
    this.commsBlock.appendChild(header);

    // Input area
    const inputContainer = document.createElement('div');
    inputContainer.style.marginBottom = '15px';

    const input = document.createElement('textarea');
    input.placeholder = 'Ask me anything...';
    Object.assign(input.style, {
      width: '100%',
      minHeight: '60px',
      padding: '12px',
      border: '1px solid #00ffff',
      borderRadius: '8px',
      background: 'rgba(0, 0, 0, 0.5)',
      color: '#ffffff',
      fontSize: '14px',
      fontFamily: 'system-ui, -apple-system, sans-serif',
      outline: 'none',
      resize: 'vertical',
      boxSizing: 'border-box',
      transition: 'border-color 0.2s'
    });
    input.onfocus = () => input.style.borderColor = '#00aaff';
    input.onblur = () => input.style.borderColor = '#00ffff';

    inputContainer.appendChild(input);
    this.commsBlock.appendChild(inputContainer);

    // Appearance settings
    const appearanceContainer = document.createElement('div');
    appearanceContainer.style.marginBottom = '15px';

    const appearanceTitle = document.createElement('h4');
    appearanceTitle.textContent = 'Appearance';
    appearanceTitle.style.cssText = `
      color: #00ffff;
      margin: 0 0 10px 0;
      font-family: system-ui, -apple-system, sans-serif;
      font-size: 14px;
      font-weight: 600;
    `;
    appearanceContainer.appendChild(appearanceTitle);

    // Color themes
    const themeContainer = document.createElement('div');
    themeContainer.style.cssText = `
      display: flex;
      gap: 5px;
      margin-bottom: 10px;
      flex-wrap: wrap;
    `;

    const themes = [
      { name: 'Default', colors: ['#00ff88', '#0088ff', '#004488'] },
      { name: 'Purple', colors: ['#8a2be2', '#0000ff', '#4b0082'] },
      { name: 'Red', colors: ['#ff4444', '#ff8800', '#aa0000'] },
      { name: 'Gold', colors: ['#ffd700', '#ff8c00', '#daa520'] }
    ];

    themes.forEach(theme => {
      const btn = document.createElement('button');
      btn.textContent = theme.name;
      btn.style.cssText = `
        padding: 5px 10px;
        background: linear-gradient(135deg, ${theme.colors[0]}, ${theme.colors[1]});
        color: white;
        border: none;
        border-radius: 4px;
        cursor: pointer;
        font-size: 12px;
        transition: transform 0.1s;
      `;
      btn.onmousedown = () => btn.style.transform = 'scale(0.95)';
      btn.onmouseup = () => btn.style.transform = 'scale(1)';
      btn.onclick = () => this.changeTheme(theme.colors);
      themeContainer.appendChild(btn);
    });

    appearanceContainer.appendChild(themeContainer);

    // Image option
    const imageContainer = document.createElement('div');
    const imageLabel = document.createElement('label');
    imageLabel.textContent = 'Center Image: ';
    imageLabel.style.cssText = `
      color: #ffffff;
      font-size: 12px;
      margin-right: 5px;
    `;
    const imageInput = document.createElement('input');
    imageInput.type = 'file';
    imageInput.accept = 'image/*';
    imageInput.style.cssText = `
      font-size: 12px;
    `;
    imageInput.onchange = (e) => this.setCenterImage(e.target.files[0]);
    imageContainer.appendChild(imageLabel);
    imageContainer.appendChild(imageInput);
    appearanceContainer.appendChild(imageContainer);

    // Tracking toggle
    const trackingContainer = document.createElement('div');
    trackingContainer.style.marginTop = '10px';
    const trackingLabel = document.createElement('label');
    trackingLabel.textContent = 'Mouse Tracking: ';
    trackingLabel.style.cssText = `
      color: #ffffff;
      font-size: 12px;
      margin-right: 5px;
    `;
    const trackingCheckbox = document.createElement('input');
    trackingCheckbox.type = 'checkbox';
    trackingCheckbox.checked = this.trackingEnabled;
    trackingCheckbox.onchange = () => {
      this.trackingEnabled = trackingCheckbox.checked;
      if (this.trackingEnabled) {
        this.startMouseTracking();
      } else {
        this.stopMouseTracking();
      }
      this.showResponse(`Mouse tracking ${this.trackingEnabled ? 'enabled' : 'disabled'}`);
    };
    trackingContainer.appendChild(trackingLabel);
    trackingContainer.appendChild(trackingCheckbox);
    appearanceContainer.appendChild(trackingContainer);

    // Autonomy level
    const autonomyContainer = document.createElement('div');
    autonomyContainer.style.marginTop = '10px';
    const autonomyLabel = document.createElement('label');
    autonomyLabel.textContent = 'Autonomy Level: ';
    autonomyLabel.style.cssText = `
      color: #ffffff;
      font-size: 12px;
      margin-right: 5px;
    `;
    const autonomySelect = document.createElement('select');
    autonomySelect.style.cssText = `
      font-size: 12px;
      background: rgba(0,0,0,0.5);
      color: #ffffff;
      border: 1px solid #00ffff;
      border-radius: 4px;
      padding: 2px 5px;
    `;
    ['low', 'medium', 'high'].forEach(level => {
      const option = document.createElement('option');
      option.value = level;
      option.textContent = level.charAt(0).toUpperCase() + level.slice(1);
      if (level === this.autonomyLevel) option.selected = true;
      autonomySelect.appendChild(option);
    });
    autonomySelect.onchange = () => {
      this.autonomyLevel = autonomySelect.value;
      this.startIdleDrift(); // Restart with new speed
      this.showResponse(`Autonomy level set to ${this.autonomyLevel}`);
    };
    autonomyContainer.appendChild(autonomyLabel);
    autonomyContainer.appendChild(autonomySelect);
    appearanceContainer.appendChild(autonomyContainer);

    this.commsBlock.appendChild(appearanceContainer);

    // Button container
    const buttonContainer = document.createElement('div');
    buttonContainer.style.cssText = `
      display: flex;
      gap: 10px;
      justify-content: flex-end;
    `;

    // Voice button
    const voiceBtn = document.createElement('button');
    voiceBtn.textContent = '🎤 Voice';
    voiceBtn.style.cssText = `
      padding: 8px 15px;
      background: linear-gradient(135deg, #0080ff, #00aaff);
      color: white;
      border: none;
      border-radius: 6px;
      cursor: pointer;
      font-size: 14px;
      font-weight: 500;
      transition: transform 0.1s, box-shadow 0.1s;
    `;
    voiceBtn.onmousedown = () => {
      voiceBtn.style.transform = 'scale(0.95)';
      voiceBtn.style.boxShadow = '0 2px 8px rgba(0, 128, 255, 0.3)';
    };
    voiceBtn.onmouseup = () => {
      voiceBtn.style.transform = 'scale(1)';
      voiceBtn.style.boxShadow = 'none';
    };
    voiceBtn.onclick = () => {
      this.startVoiceInput();
      this.toggleCommsBlock();
    };

    // Send button
    const sendBtn = document.createElement('button');
    sendBtn.textContent = 'Send';
    sendBtn.style.cssText = `
      padding: 8px 20px;
      background: linear-gradient(135deg, #00ff80, #00ffaa);
      color: #000;
      border: none;
      border-radius: 6px;
      cursor: pointer;
      font-size: 14px;
      font-weight: 600;
      transition: transform 0.1s, box-shadow 0.1s;
    `;
    sendBtn.onmousedown = () => {
      sendBtn.style.transform = 'scale(0.95)';
      sendBtn.style.boxShadow = '0 2px 8px rgba(0, 255, 128, 0.3)';
    };
    sendBtn.onmouseup = () => {
      sendBtn.style.transform = 'scale(1)';
      sendBtn.style.boxShadow = 'none';
    };
    sendBtn.onclick = () => {
      const query = input.value.trim();
      if (query) {
        this.processQuery(query);
        this.toggleCommsBlock();
      }
    };

    buttonContainer.appendChild(voiceBtn);
    buttonContainer.appendChild(sendBtn);
    this.commsBlock.appendChild(buttonContainer);

    // Handle Enter key (Ctrl+Enter for multi-line)
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
        sendBtn.click();
      }
    });

    // Add to DOM
    document.body.appendChild(this.commsBlock);
    input.focus();

    // Close on outside click
    this.commsOutsideHandler = (event) => {
      if (!this.commsBlock || event.target === this.orb) return;
      if (!this.commsBlock.contains(event.target)) {
        this.toggleCommsBlock();
      }
    };
    setTimeout(() => document.addEventListener('click', this.commsOutsideHandler), 100);

    console.log('Comms block opened');
  }

  async startVoiceInput() {
    try {
      if (window.orbAPI && window.orbAPI.sendVoiceCommand) {
        // For now, just show a message - voice recognition would need additional setup
        alert('Voice input activated! (Speech recognition not yet implemented)');

        // You could implement voice recognition here using Web Speech API
        // const recognition = new webkitSpeechRecognition();
        // recognition.onresult = (event) => {
        //   const transcript = event.results[0][0].transcript;
        //   this.processQuery(transcript);
        // };
        // recognition.start();
      }
    } catch (error) {
      console.log('Voice input error:', error);
      alert('Voice input not available');
    }
  }

  async processQuery(query) {
    console.log('🎯 Processing query:', query);

    // Set status to processing
    this.updateStatus('processing');

    // Check for special commands
    const lowerQuery = query.toLowerCase().trim();

    if (lowerQuery.includes('summon') || lowerQuery.includes('come here') || lowerQuery.includes('orb come')) {
      this.summonToCursor();
      this.updateStatus('ready');
      return;
    }

    if (lowerQuery.startsWith('rename ') || lowerQuery.startsWith('name ')) {
      const newName = query.replace(/^(rename|name)\s+/i, '');
      this.renameOrb(newName);
      this.updateStatus('ready');
      return;
    }

    if (lowerQuery === 'status') {
      this.showResponse(`Status: ${this.status}\nPermissions: Desktop=${this.permissions.desktop}, Browser=${this.permissions.browser}, Voice=${this.permissions.voice}`);
      this.updateStatus('ready');
      return;
    }

    // Show processing feedback
    this.showResponse(`Processing: "${query}"...`);

    try {
      // Send to main process for processing
      if (window.orbAPI && window.orbAPI.sendVoiceCommand) {
        console.log('Sending command to main process...');
        window.orbAPI.sendVoiceCommand(query);
        this.showResponse(`✅ Query sent: "${query}"`);
        console.log('Query sent successfully');
      } else {
        console.error('orbAPI.sendVoiceCommand not available');
        this.showResponse(`❌ API not available. Echo: "${query}"`);
      }
    } catch (error) {
      console.error('Query processing error:', error);
      this.showResponse(`❌ Error: ${error.message}`);
      this.updateStatus('error');
    }

    // Reset status after processing
    setTimeout(() => this.updateStatus('ready'), 1000);
  }

  showResponse(message) {
    console.log('📝 Showing response:', message);

    // If comms block is open, show response there
    if (this.commsBlock) {
      // Create or update response area in comms block
      let responseArea = this.commsBlock.querySelector('.response-area');
      if (!responseArea) {
        responseArea = document.createElement('div');
        responseArea.className = 'response-area';
        responseArea.style.cssText = `
          margin-top: 15px;
          padding: 12px;
          background: rgba(0, 255, 128, 0.1);
          border: 1px solid #00ff80;
          border-radius: 8px;
          color: #ffffff;
          font-size: 14px;
          white-space: pre-wrap;
          max-height: 200px;
          overflow-y: auto;
        `;
        this.commsBlock.appendChild(responseArea);
      }
      responseArea.textContent = message;
      return;
    }

    // Otherwise, show a temporary notification near the orb
    const notification = document.createElement('div');
    Object.assign(notification.style, {
      position: 'fixed',
      top: `${this.position.y - 60}px`,
      left: `${this.position.x}px`,
      background: 'rgba(0, 20, 40, 0.95)',
      border: '2px solid #00ffff',
      borderRadius: '10px',
      padding: '10px 15px',
      zIndex: '9999',
      maxWidth: '250px',
      boxShadow: '0 4px 12px rgba(0, 255, 255, 0.3)',
      fontSize: '12px',
      color: '#ffffff',
      whiteSpace: 'pre-wrap',
      transform: 'translateY(10px)',
      opacity: '0',
      transition: 'all 0.3s ease',
      pointerEvents: 'auto',
      cursor: 'pointer'
    });

    notification.textContent = message;
    document.body.appendChild(notification);

    // Animate in
    setTimeout(() => {
      notification.style.transform = 'translateY(0)';
      notification.style.opacity = '1';
    }, 10);

    // Auto-remove after 4 seconds
    setTimeout(() => {
      notification.style.transform = 'translateY(-10px)';
      notification.style.opacity = '0';
      setTimeout(() => notification.remove(), 300);
    }, 4000);

    // Click to dismiss
    notification.addEventListener('click', () => {
      notification.style.transform = 'translateY(-10px)';
      notification.style.opacity = '0';
      setTimeout(() => notification.remove(), 300);
    });
  }

  updatePosition() {
    if (this.orb) {
      this.clampPosition();
      this.orb.style.left = `${this.position.x}px`;
      this.orb.style.top = `${this.position.y}px`;
    }
  }

  addEffects() {
    // Hover effects for the main orb
    this.orb.addEventListener('mouseenter', () => {
      this.claimMouseFocus();
      this.orb.style.boxShadow = `
        0 0 50px #00ff88, 
        0 0 100px #0088ff, 
        0 0 150px #004488,
        inset 0 0 50px rgba(255,255,255,0.6),
        0 0 0 2px rgba(255,255,255,0.1),
        0 0 0 8px rgba(0,255,136,0.05),
        0 0 0 16px rgba(0,136,255,0.03),
        0 0 0 24px rgba(0,68,136,0.02)
      `;
      this.orb.style.transform = 'scale(1.1)';

      // Show buttons
      const buttonsContainer = this.orb.querySelector('#orb-buttons');
      if (buttonsContainer) {
        buttonsContainer.style.opacity = '1';
        buttonsContainer.style.pointerEvents = 'auto';
      }

      // Highlight name
      const nameDisplay = this.orb.querySelector('#orb-name');
      if (nameDisplay) {
        nameDisplay.style.opacity = '1';
        nameDisplay.style.textShadow = '0 0 12px rgba(0,255,136,1)';
      }
    });

    this.orb.addEventListener('mouseleave', () => {
      this.orb.style.boxShadow = `
        0 0 40px #00ff88, 
        0 0 80px #0088ff, 
        0 0 120px #004488,
        inset 0 0 40px rgba(255,255,255,0.4),
        0 0 0 2px rgba(255,255,255,0.1),
        0 0 0 8px rgba(0,255,136,0.05),
        0 0 0 16px rgba(0,136,255,0.03),
        0 0 0 24px rgba(0,68,136,0.02)
      `;
      this.orb.style.transform = 'scale(1.0)';

      // Hide buttons
      const buttonsContainer = this.orb.querySelector('#orb-buttons');
      if (buttonsContainer) {
        buttonsContainer.style.opacity = '0';
        buttonsContainer.style.pointerEvents = 'none';
      }

      // Dim name
      const nameDisplay = this.orb.querySelector('#orb-name');
      if (nameDisplay) {
        nameDisplay.style.opacity = '0.8';
        nameDisplay.style.textShadow = '0 0 8px rgba(0,255,136,0.8)';
      }

      if (!this.commsBlock && !this.isContextMenuOpen && !this.isDragging) {
        this.schedulePassthroughRestore();
      }
    });

    // Click effects
    this.orb.addEventListener('click', () => {
      // Visual feedback
      this.orb.style.transform = 'scale(0.9)';
      setTimeout(() => {
        this.orb.style.transform = 'scale(1.0)';
      }, 100);

      // Audio feedback (if available)
      if (window.speechSynthesis) {
        const utterance = new SpeechSynthesisUtterance('Hello! I am your ORB assistant.');
        utterance.rate = 0.9;
        utterance.pitch = 1.1;
        window.speechSynthesis.speak(utterance);
      }
    });

    // Right-click menu
    this.orb.addEventListener('contextmenu', (e) => this.showOrbContextMenu(e));
  }
}

// Initialize when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => {
    console.log('DOM loaded, starting ORB...');
    try {
      window.orbInstance = new CleanOrb();
    } catch (error) {
      console.error('Failed to create ORB:', error);
      // Fallback: create a simple visible element
      const fallbackOrb = document.createElement('div');
      fallbackOrb.style.cssText = `
        position: fixed;
        top: 100px;
        left: 100px;
        width: 100px;
        height: 100px;
        background: red;
        border-radius: 50%;
        z-index: 999999;
      `;
      document.body.appendChild(fallbackOrb);
      console.log('Fallback ORB created');
    }
  });
} else {
  console.log('DOM already loaded, starting ORB...');
  try {
    window.orbInstance = new CleanOrb();
  } catch (error) {
    console.error('Failed to create ORB:', error);
    // Fallback: create a simple visible element
    const fallbackOrb = document.createElement('div');
    fallbackOrb.style.cssText = `
      position: fixed;
      top: 100px;
      left: 100px;
      width: 100px;
      height: 100px;
      background: red;
      border-radius: 50%;
      z-index: 999999;
    `;
    document.body.appendChild(fallbackOrb);
    console.log('Fallback ORB created');
  }
}
