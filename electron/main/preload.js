const { contextBridge, ipcRenderer } = require('electron');

// Expose protected methods that allow the renderer process to use
// the ipcRenderer without exposing the entire object
contextBridge.exposeInMainWorld('electronAPI', {
  // Orb control methods
  orbQuery: (text) => ipcRenderer.invoke('orb-query', text),
  orbCursorMove: (x, y, orbX, orbY) => ipcRenderer.invoke('orb:cursor-move', x, y, orbX, orbY),
  getOrbStatus: () => ipcRenderer.invoke('orb:get-status'),

  // Window control methods
  minimizeWindow: () => ipcRenderer.invoke('window:minimize'),
  closeWindow: () => ipcRenderer.invoke('window:close'),
  setIgnoreMouseEvents: (ignore, options) => ipcRenderer.invoke('window:set-ignore-mouse-events', ignore, options),
  setAlwaysOnTop: (enabled) => ipcRenderer.invoke('window:set-always-on-top', enabled),

  // Event listeners
  onOrbPositionUpdate: (callback) => ipcRenderer.on('orb:position-update', callback),
  onOrbStatusChange: (callback) => ipcRenderer.on('orb:status-change', callback),
  onCognitivePulse: (callback) => ipcRenderer.on('orb:cognitive-pulse', callback),

  // Music control
  playMusic: (service, query) => ipcRenderer.invoke('music:play', { service, query }),
  pauseMusic: (service) => ipcRenderer.invoke('music:pause', { service })
});
