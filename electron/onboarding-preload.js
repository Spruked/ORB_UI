const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('orbAPI', {
  completeOnboarding: (config) => ipcRenderer.send('onboarding-complete', config)
});
