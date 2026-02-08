const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('orbAPI', {
  createUserVault: (data) => ipcRenderer.invoke('create-user-vault', data),
  sendVoiceCommand: (cmd) => ipcRenderer.send('voice-command', cmd),
  quit: () => ipcRenderer.send('quit-app')
});
