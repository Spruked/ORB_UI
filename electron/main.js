const { app, BrowserWindow, ipcMain, screen } = require('electron');
const { spawn } = require('child_process');
const path = require('path');

// SF-ORB Python backend process
let pythonBackend = null;
let mainWindow = null;

function createWindow() {
  const primaryDisplay = screen.getPrimaryDisplay();
  const { width, height } = primaryDisplay.workAreaSize;

  mainWindow = new BrowserWindow({
    width: 400,
    height: 400,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    resizable: false,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js')
    }
  });

  mainWindow.loadFile(path.join(__dirname, 'src/index.html'));
  
  // Position orb bottom-right
  mainWindow.setPosition(width - 420, height - 420);
}

function startPythonBackend() {
  // Use the sentinel shell which is configured for high-density IPC
  const scriptPath = path.join(__dirname, 'src/orb_sentinel_shell.py');
  pythonBackend = spawn('python', [scriptPath], {
    stdio: ['pipe', 'pipe', 'pipe'],
    env: { ...process.env, PYTHONUNBUFFERED: "1" }
  });
  
  pythonBackend.stdout.on('data', (data) => {
    const lines = data.toString().split('\n');
    for (const line of lines) {
      if (line.trim()) {
        try {
          const msg = JSON.parse(line);
          if (mainWindow) {
            mainWindow.webContents.send('orb-state', msg);
          }
          console.log(`SF-ORB:`, msg);
        } catch (e) {
          console.log(`SF-ORB Log: ${line}`);
        }
      }
    }
  });
  
  pythonBackend.stderr.on('data', (data) => {
    console.error(`SF-ORB Error: ${data}`);
  });
  
  pythonBackend.on('close', (code) => {
    console.log(`SF-ORB exited with code ${code}`);
  });
}

// IPC handlers for UI ↔ Python communication
ipcMain.handle('orb-command', async (event, command) => {
  // Send to Python backend
  if (pythonBackend && pythonBackend.stdin) {
    pythonBackend.stdin.write(JSON.stringify(command) + '\n');
    return { status: 'sent', command };
  }
  return { status: 'error', message: 'Backend not running' };
});

app.whenReady().then(() => {
  startPythonBackend();
  createWindow();
  
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (pythonBackend) {
    pythonBackend.kill();
  }
  if (process.platform !== 'darwin') app.quit();
});

app.whenReady().then(() => {
  startPythonBackend();
  createWindow();
  
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (pythonBackend) {
    pythonBackend.kill();
  }
  if (process.platform !== 'darwin') app.quit();
});
