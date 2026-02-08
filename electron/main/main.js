const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('path');
const os = require('os');
const fs = require('fs');

// Disable GPU for CPU-only operation
app.disableHardwareAcceleration();

// Fix cache permissions
const userDataPath = path.join(os.homedir(), '.orb-ui');
if (!fs.existsSync(userDataPath)) fs.mkdirSync(userDataPath, { recursive: true });
app.setPath('userData', userDataPath);

let mainWindow;

function createWindow() {
  const primaryDisplay = screen.getPrimaryDisplay();
  const { width, height } = primaryDisplay.workAreaSize;

  mainWindow = new BrowserWindow({
    width: width,
    height: height,
    x: 0,
    y: 0,

    frame: false,
    transparent: true,
    resizable: false,
    movable: false,
    fullscreenable: false,
    skipTaskbar: true,
    alwaysOnTop: true,

    hasShadow: false,
    backgroundColor: '#00000000',

    webPreferences: {
      preload: path.join(__dirname, '..', 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  mainWindow.setAlwaysOnTop(true, 'floating');
  mainWindow.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: true });

  // IMPORTANT: allow clicking the orb
  mainWindow.setIgnoreMouseEvents(false);

  mainWindow.loadFile(path.join(__dirname, '..', 'src', 'index.html'));
  mainWindow.focus();
  // mainWindow.webContents.openDevTools(); // Remove in production
}

app.whenReady().then(createWindow);
app.on('window-all-closed', () => app.quit());

// IPC handlers
ipcMain.handle('create-user-vault', async (e, data) => {
  return { status: 'success', user: data.userName };
});

ipcMain.on('voice-command', (e, cmd) => {
  console.log('Voice command received:', cmd);
  // TODO: Process voice commands
});

ipcMain.on('quit-app', () => {
  app.quit();
});
