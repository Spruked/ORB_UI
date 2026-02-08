const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('orbAPI', {
  queryOrb: (text) => ipcRenderer.invoke('orb-query', text),
  stopCore: (coreName) => ipcRenderer.invoke('orb-stop-core', coreName),
  restartCore: (coreName) => ipcRenderer.invoke('orb-restart-core', coreName),
  stopAll: () => ipcRenderer.invoke('orb-stop-all'),
  getSystemStatus: () => ipcRenderer.invoke('orb-get-status'),
  getLogs: (limit) => ipcRenderer.invoke('orb-get-logs', limit),
  sendToPython: (type, data) => ipcRenderer.invoke('orb-query', { type, data }),
  requestResearch: (query) => ipcRenderer.invoke('request_research', query),
  onCoreStatus: (callback) => ipcRenderer.on('core-status', (_e, data) => callback(data)),
  onOrbLog: (callback) => ipcRenderer.on('orb-log', (_e, data) => callback(data)),
  onSystemStatus: (callback) => ipcRenderer.on('system-status', (_e, data) => callback(data)),
  onAppShutdown: (callback) => ipcRenderer.on('app-shutdown', callback),
  removeAllListeners: (channel) => ipcRenderer.removeAllListeners(channel),
});
