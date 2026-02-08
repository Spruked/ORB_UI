const { app } = require('electron');
const path = require('path');
const fs = require('fs');
const os = require('os');

class ORBInstaller {
  constructor() {
    this.configPath = path.join(os.homedir(), '.orb-ui', 'config.json');
    this.desktopPath = path.join(os.homedir(), 'Desktop');
    this.startupPath = this.getStartupPath();
  }
  
  getStartupPath() {
    if (process.platform === 'win32') {
      return path.join(os.homedir(), 'AppData', 'Roaming', 'Microsoft', 'Windows', 'Start Menu', 'Programs', 'Startup');
    } else if (process.platform === 'darwin') {
      return path.join(os.homedir(), 'Library', 'LaunchAgents');
    }
    return path.join(os.homedir(), '.config', 'autostart');
  }
  
  async install() {
    // Create config directory
    fs.mkdirSync(path.dirname(this.configPath), { recursive: true });
    
    // Check if first run
    if (!fs.existsSync(this.configPath)) {
      return { firstRun: true, configPath: this.configPath };
    }
    
    try {
        const config = JSON.parse(fs.readFileSync(this.configPath, 'utf8'));
        return { firstRun: false, config, configPath: this.configPath };
    } catch (e) {
        return { firstRun: true, configPath: this.configPath };
    }
  }
  
  createDesktopShortcut() {
    if (process.platform === 'win32') {
      try {
        const ws = require('windows-shortcuts');
        const shortcutPath = path.join(this.desktopPath, 'ORB-UI.lnk');
        ws.create(shortcutPath, {
          target: process.execPath,
          icon: path.join(__dirname, 'assets', 'orb-icon.ico')
        });
      } catch (e) {
        console.error('Failed to create Windows shortcut:', e);
      }
    }
    // Linux/Mac use .desktop files or other mechanisms
  }
  
  setStartup(enabled) {
    app.setLoginItemSettings({
      openAtLogin: enabled,
      path: process.execPath,
    });
  }
}

module.exports = ORBInstaller;
