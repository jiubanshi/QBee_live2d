const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('qbeeDesktop', {
  setMouseInside: (inside) => ipcRenderer.send('pet-mouse-inside', Boolean(inside)),
  onTrayCommand: (handler) => {
    if (typeof handler !== 'function') return;
    ipcRenderer.on('tray-command', (_evt, payload) => handler(payload));
  },
});
