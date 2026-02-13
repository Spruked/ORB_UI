const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('orbAPI', {
  createUserVault: (data) => ipcRenderer.invoke('create-user-vault', data),
  sendVoiceCommand: (cmd) => ipcRenderer.send('voice-command', cmd),
  quit: () => ipcRenderer.send('quit-app'),
  getMousePosition: () => ipcRenderer.invoke('get-mouse-position'),
  getDisplayInfo: () => ipcRenderer.invoke('get-display-info'),
  setMousePassthrough: (shouldPassthrough) => ipcRenderer.send('set-mouse-passthrough', shouldPassthrough)
});
