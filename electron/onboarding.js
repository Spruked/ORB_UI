const { ipcMain, BrowserWindow } = require('electron');
const path = require('path');
const fs = require('fs');

class ORBOnboarding {
  constructor(configPath) {
    this.configPath = configPath;
    this.window = null;
  }
  
  async start() {
    this.window = new BrowserWindow({
      width: 800,
      height: 600,
      resizable: false,
      frame: false, // Cleaner onboarding
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        preload: path.join(__dirname, 'onboarding-preload.js')
      }
    });
    
    this.window.loadFile(path.join(__dirname, 'onboarding', 'index.html'));
    
    return new Promise((resolve) => {
      ipcMain.once('onboarding-complete', (event, config) => {
        this.saveConfig(config);
        this.window.close();
        resolve(config);
      });
    });
  }
  
  saveConfig(config) {
    // Validate color scheme (architectural meaning preserved)
    const validSchemes = ['default', 'ocean', 'forest', 'sunset', 'monochrome'];
    if (!validSchemes.includes(config.colorScheme)) {
      config.colorScheme = 'default';
    }
    
    // Core type validation
    const validCores = ['pulse', 'image', 'animation'];
    if (!validCores.includes(config.coreType)) {
      config.coreType = 'pulse';
    }
    
    fs.writeFileSync(this.configPath, JSON.stringify({
      ...config,
      installedAt: new Date().toISOString(),
      version: '1.0.0'
    }, null, 2));
  }
}

module.exports = ORBOnboarding;
