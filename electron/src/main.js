const { app, BrowserWindow, ipcMain, dialog, Menu, screen } = require('electron');
const path = require('path');
const fs = require('fs');
const { ORBLauncher } = require('./orb-launcher');

// Disable GPU to avoid renderer blanking on systems where the GPU process crashes
app.commandLine.appendSwitch('disable-gpu');
app.disableHardwareAcceleration();

class ORBElectronApp {
  constructor() {
    this.launcher = null;
    this.mainWindow = null;
    this.logQueue = [];
    this.isQuitting = false;
    this.repoRoot = path.join(__dirname, '..'); // electron folder
  }

  async initialize() {
    try {
      this.launcher = new ORBLauncher(this.repoRoot);
      this.setupLauncherHandlers();
      await this.launcher.startAll();
      await this.createWindow();
      this.setupIpcHandlers();
      this.buildApplicationMenu();
      console.log('✓ ORB-UI UCM_4_Core Electron initialized (stub mode)');
    } catch (error) {
      console.error('Initialization failed:', error);
      this.showErrorDialog('ORB-UI Startup Error', error.message || String(error));
      app.exit(1);
    }
  }

  setupLauncherHandlers() {
    this.launcher.on('log', (log) => {
      const entry = { timestamp: Date.now(), level: 'info', ...log };
      this.logQueue.push(entry);
      if (this.logQueue.length > 1000) this.logQueue.shift();
      if (this.mainWindow) {
        this.mainWindow.webContents.send('orb-log', entry);
      }
    });

    this.launcher.on('core-status', ({ core, status }) => {
      if (this.mainWindow) {
        this.mainWindow.webContents.send('core-status', { core, status });
      }
    });
  }

  async createWindow() {
    // Size the window to cover all displays so the orb can traverse multiple monitors.
    const displays = screen.getAllDisplays();
    const bounds = displays.reduce(
      (acc, d) => {
        const { x, y, width, height } = d.bounds;
        acc.minX = Math.min(acc.minX, x);
        acc.minY = Math.min(acc.minY, y);
        acc.maxX = Math.max(acc.maxX, x + width);
        acc.maxY = Math.max(acc.maxY, y + height);
        return acc;
      },
      { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity }
    );

    const winWidth = bounds.maxX - bounds.minX;
    const winHeight = bounds.maxY - bounds.minY;

    this.mainWindow = new BrowserWindow({
      x: bounds.minX,
      y: bounds.minY,
      width: winWidth,
      height: winHeight,
      frame: false,
      transparent: true,
      alwaysOnTop: true,
      alwaysOnTopLevel: 'screen-saver',
      visibleOnAllWorkspaces: true,
      skipTaskbar: true,
      focusable: true,
      enableLargerThanScreen: true,
      fullscreenable: true,
      backgroundColor: '#00000000',
      webPreferences: {
        nodeIntegration: false,
        contextIsolation: true,
        preload: path.join(__dirname, 'preload.js'),
      },
      show: false,
      icon: path.join(__dirname, 'assets', 'orb-icon.png'),
    });

    // Resolve the orb UI HTML. Prefer workspace-root/browser/index.html; fallback to electron/renderer/index.html
    const candidatePrimary = path.join(this.repoRoot, '..', 'browser', 'index.html');
    const candidateSecondary = path.join(this.repoRoot, 'renderer', 'index.html');
    const uiPath = fs.existsSync(candidatePrimary) ? candidatePrimary : candidateSecondary;
    const exists = fs.existsSync(uiPath);
    console.log('[main] Loading orb UI from:', uiPath, 'exists?', exists);
    if (!exists) {
      this.showErrorDialog('Orb UI missing', `Expected orb UI at:\n${candidatePrimary}\nor\n${candidateSecondary}`);
      throw new Error(`Orb UI HTML not found at ${candidatePrimary} or ${candidateSecondary}`);
    }
    await this.mainWindow.loadFile(uiPath);

    // Force DevTools open to surface renderer errors (close when stable)
    this.mainWindow.webContents.openDevTools({ mode: 'detach' });

    // Pipe renderer console to main process so we can see errors in the terminal
    this.mainWindow.webContents.on('console-message', (_event, level, message, line, sourceId) => {
      const levelLabel = ['LOG', 'WARN', 'ERROR'][level] || 'LOG';
      console.log(`[renderer:${levelLabel}] ${message} (${sourceId}:${line})`);
    });

    // Log load failures explicitly
    this.mainWindow.webContents.on('did-fail-load', (_event, errorCode, errorDescription, validatedURL) => {
      console.error(`Renderer failed to load: ${errorCode} ${errorDescription} (url=${validatedURL})`);
    });


    this.mainWindow.once('ready-to-show', () => {
      // Ensure the window spans all displays (some platforms clamp on creation)
      this.mainWindow.setBounds({
        x: bounds.minX,
        y: bounds.minY,
        width: winWidth,
        height: winHeight,
      }, false);
      this.mainWindow.show();
      this.mainWindow.webContents.send('system-status', this.launcher.getSystemStatus());
    });

    this.mainWindow.on('close', async (event) => {
      if (!this.isQuitting) {
        event.preventDefault();
        await this.shutdown();
      }
    });
  }

  setupIpcHandlers() {
    ipcMain.handle('orb-query', async (_event, text) => {
      const orbProcess = this.launcher.processes.get('orb');
      if (!orbProcess) {
        throw new Error('ORB orchestrator not running');
      }
      return new Promise((resolve, reject) => {
        const timeout = setTimeout(() => reject(new Error('Query timeout')), 30000);
        const handler = (data) => {
          const line = data.toString();
          if (line.startsWith('{')) {
            try {
              const parsed = JSON.parse(line);
              if (parsed.type === 'result') {
                clearTimeout(timeout);
                orbProcess.stdout.off('data', handler);
                resolve(parsed.data);
              }
            } catch (err) {
              // ignore
            }
          }
        };
        orbProcess.stdout.on('data', handler);
        orbProcess.stdin.write(JSON.stringify({ type: 'query', text }) + '\n');
      });
    });

    ipcMain.handle('orb-stop-core', (_event, coreName) => {
      this.launcher.stopCore(coreName);
    });

    ipcMain.handle('orb-restart-core', async (_event, coreName) => {
      await this.launcher.restartCore(coreName);
    });

    ipcMain.handle('orb-stop-all', () => {
      this.launcher.stopAll();
    });

    ipcMain.handle('orb-get-status', () => {
      return this.launcher.getSystemStatus();
    });

    ipcMain.handle('orb-get-logs', (_event, limit = 100) => {
      return this.logQueue.slice(-limit);
    });
  }

  buildApplicationMenu() {
    const template = [
      {
        label: 'ORB',
        submenu: [
          { role: 'about' },
          { type: 'separator' },
          { role: 'quit' },
        ],
      },
      {
        label: 'System',
        submenu: [
          {
            label: 'Emergency Stop',
            accelerator: 'CmdOrCtrl+E',
            click: () => this.shutdown(),
          },
          {
            label: 'Restart Core',
            submenu: ['kaygee', 'caleon', 'orb', 'orb_x_one', 'ucm_core_ecm'].map((core) => ({
              label: core,
              click: () => this.launcher.restartCore(core),
            })),
          },
        ],
      },
    ];

    const menu = Menu.buildFromTemplate(template);
    Menu.setApplicationMenu(menu);
  }

  async shutdown() {
    if (this.isQuitting) return;
    this.isQuitting = true;
    this.mainWindow?.webContents.send('app-shutdown');
    this.launcher.stopAll();
    await new Promise((resolve) => setTimeout(resolve, 500));
    app.quit();
  }

  showErrorDialog(title, message) {
    dialog.showErrorBox(title, message);
  }
}

const caliApp = new CALIElectronApp();
app.whenReady().then(() => caliApp.initialize());

app.on('window-all-closed', () => {
  app.quit();
});

app.on('before-quit', async () => {
  await caliApp.shutdown();
});
