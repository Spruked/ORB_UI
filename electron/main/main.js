const { app, BrowserWindow, ipcMain, screen } = require('electron');
const path = require('path');

let mainWindow;

function createWindow() {
  const displays = screen.getAllDisplays();
  const primaryDisplay = screen.getPrimaryDisplay();

  // Calculate total desktop bounds across all displays
  let totalBounds = { x: 0, y: 0, width: 0, height: 0 };
  displays.forEach(display => {
    const bounds = display.bounds;
    totalBounds.x = Math.min(totalBounds.x, bounds.x);
    totalBounds.y = Math.min(totalBounds.y, bounds.y);
    totalBounds.width = Math.max(totalBounds.width, bounds.x + bounds.width);
    totalBounds.height = Math.max(totalBounds.height, bounds.y + bounds.height);
  });
  totalBounds.width -= totalBounds.x;
  totalBounds.height -= totalBounds.y;

  console.log('Multi-monitor setup:', totalBounds, 'Displays:', displays.length);

  mainWindow = new BrowserWindow({
    x: totalBounds.x,
    y: totalBounds.y,
    width: totalBounds.width,
    height: totalBounds.height,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    focusable: false,
    show: false, // Don't show window initially
    webPreferences: {
      preload: path.join(__dirname, '..', 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  mainWindow.loadFile(path.join(__dirname, '..', 'src', 'index.html'));

  // Show window after it's ready to prevent any flash
  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
    // Default to pass-through so desktop remains clickable
    mainWindow.setIgnoreMouseEvents(true, { forward: true });
  });
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

// IPC handlers
ipcMain.handle('get-mouse-position', async () => {
  try {
    const { screen } = require('electron');
    const mousePos = screen.getCursorScreenPoint();
    console.log('Main process mouse position:', mousePos);

    return {
      x: mousePos.x,
      y: mousePos.y
    };
  } catch (error) {
    console.error('Error getting mouse position:', error);
    return { x: 500, y: 300 }; // Fallback
  }
});

ipcMain.handle('get-display-info', async () => {
  const { screen } = require('electron');
  const displays = screen.getAllDisplays();

  // Calculate total desktop bounds
  let totalBounds = { x: 0, y: 0, width: 0, height: 0 };
  displays.forEach(display => {
    const bounds = display.bounds;
    totalBounds.x = Math.min(totalBounds.x, bounds.x);
    totalBounds.y = Math.min(totalBounds.y, bounds.y);
    totalBounds.width = Math.max(totalBounds.width, bounds.x + bounds.width);
    totalBounds.height = Math.max(totalBounds.height, bounds.y + bounds.height);
  });
  totalBounds.width -= totalBounds.x;
  totalBounds.height -= totalBounds.y;

  return {
    displays: displays,
    totalBounds: totalBounds
  };
});

ipcMain.on('voice-command', (e, cmd) => {
  console.log('Voice/Text command received:', cmd);

  // For now, just log and show a response
  // In a real implementation, this would process the command
  // and potentially send it to the Python backend

  // You could integrate with the existing Python backend here
  // For example, spawn a Python process or send via websocket

  console.log('Command processed:', cmd);
});

ipcMain.on('quit-app', () => {
  app.quit();
});

ipcMain.on('set-mouse-passthrough', (_event, shouldPassthrough) => {
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.setIgnoreMouseEvents(!!shouldPassthrough, { forward: true });
  }
});
