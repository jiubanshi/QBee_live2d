const { app, BrowserWindow, screen, ipcMain, Tray, Menu, nativeImage } = require('electron');
const path = require('path');

let overlayWin = null;
let panelWin = null;
let tray = null;

const state = {
  petVisible: true,
  decorVisible: true,
  laserOn: false,
  clickThroughLocked: false,
};

const TRAY_ICON_DATA_URL = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAABQElEQVR42u2Xa0sCQRSG/dtGGFFEIoUoShRhiJdcNVOym3b/G3lZUytvmaV9fGU/LGzDLp2ZnWUJ9sD5tszzcObMzFmfzwsvBAPtkcKmK9Cv1B0clzEuvMg9Yp59wHf6Hhp8lrzF7OgGn4k6poc1fBxcQ6qIvtCP8gQKfLJ/hfHeJUbxC9iWsAMfxs4xiFbFJWTAB5EzvIcrYhJmcEwXv5ICf9st43XnFFwCZg3HwvWkwPuhEl8VzLrdSoAC7wVP0N0ugkuA3XMrASr8ZatAE9BLxTaclQAV3tnM07bBeMOx3W4Hrm4odAGRo/YXXF3Pob12DHIFnIKTBWTDW4Es/ShqH8mGN1czfMdQNryxkuYT0FI2nPs6lgV/9qcg9BhpKQtu60l2Bc5KuAI3mwl5Gs7R4VRP4w3n+oju/S39y1gChFEpoCZ0WC0AAAAASUVORK5CYII=';
const TARGET_HTML = path.resolve(__dirname, '../dist/pink_demon_rig_preview.html');

function fitOverlayToPrimary() {
  if (!overlayWin || overlayWin.isDestroyed()) return;
  const { width, height, x, y } = screen.getPrimaryDisplay().workArea;
  overlayWin.setBounds({ x, y, width, height });
}

function sendTrayCmd(cmd, value) {
  if (overlayWin && !overlayWin.isDestroyed()) {
    overlayWin.webContents.send('tray-command', { cmd, value });
  }
}

function applyClickThrough(inside) {
  if (!overlayWin || overlayWin.isDestroyed()) return;
  if (state.clickThroughLocked) {
    overlayWin.setIgnoreMouseEvents(true, { forward: true });
    return;
  }
  if (inside) {
    overlayWin.setIgnoreMouseEvents(false);
  } else {
    overlayWin.setIgnoreMouseEvents(true, { forward: true });
  }
}

function createOverlay() {
  const { width, height, x, y } = screen.getPrimaryDisplay().workArea;
  overlayWin = new BrowserWindow({
    x,
    y,
    width,
    height,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    movable: false,
    focusable: false,
    hasShadow: false,
    backgroundColor: '#00000000',
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, 'preload.js'),
    },
  });

  // Keep above regular Windows apps and near the taskbar edge
  overlayWin.setAlwaysOnTop(true, 'screen-saver');
  overlayWin.setVisibleOnAllWorkspaces(true, { visibleOnFullScreen: false });
  overlayWin.setIgnoreMouseEvents(true, { forward: true });
  overlayWin.loadFile(TARGET_HTML, { query: { petOnly: '1' } });

  overlayWin.on('closed', () => { overlayWin = null; });
}

function openControlPanel() {
  if (panelWin && !panelWin.isDestroyed()) {
    panelWin.show();
    panelWin.focus();
    return;
  }
  panelWin = new BrowserWindow({
    width: 1200,
    height: 820,
    title: 'QBee 桌面宠物控制面板',
    autoHideMenuBar: true,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
    },
  });
  panelWin.loadFile(TARGET_HTML);
  panelWin.on('closed', () => { panelWin = null; });
}

function rebuildTrayMenu() {
  if (!tray) return;
  const menu = Menu.buildFromTemplate([
    { label: 'QBee Windows 桌面宠物', enabled: false },
    { type: 'separator' },
    {
      label: state.petVisible ? '隐藏后台小人' : '显示后台小人',
      click: () => {
        state.petVisible = !state.petVisible;
        sendTrayCmd('toggle-pet', state.petVisible);
        rebuildTrayMenu();
      },
    },
    {
      label: state.decorVisible ? '隐藏可交互桌面装饰' : '显示可交互桌面装饰',
      click: () => {
        state.decorVisible = !state.decorVisible;
        sendTrayCmd('toggle-decor', state.decorVisible);
        rebuildTrayMenu();
      },
    },
    {
      label: state.laserOn ? '关闭激光笔逗小人' : '开启激光笔逗小人',
      click: () => {
        state.laserOn = !state.laserOn;
        sendTrayCmd('toggle-laser', state.laserOn);
        rebuildTrayMenu();
      },
    },
    {
      label: '锁定鼠标完全穿透（不可点击小人）',
      type: 'checkbox',
      checked: state.clickThroughLocked,
      click: () => {
        state.clickThroughLocked = !state.clickThroughLocked;
        applyClickThrough(false);
        rebuildTrayMenu();
      },
    },
    {
      label: '重置小人到屏幕底部',
      click: () => sendTrayCmd('reset-pos', true),
    },
    { type: 'separator' },
    { label: '打开完整控制面板', click: () => openControlPanel() },
    { label: '退出桌面宠物', click: () => app.quit() },
  ]);
  tray.setContextMenu(menu);
}

function createTray() {
  const icon = nativeImage.createFromDataURL(TRAY_ICON_DATA_URL);
  tray = new Tray(icon);
  tray.setToolTip('QBee 后台小人（右键控制）');
  tray.on('double-click', () => openControlPanel());
  rebuildTrayMenu();
}

ipcMain.on('pet-mouse-inside', (_evt, inside) => {
  applyClickThrough(Boolean(inside));
});

app.whenReady().then(() => {
  // Workaround for transparent windows on some Windows GPUs if needed
  createOverlay();
  createTray();
  screen.on('display-metrics-changed', fitOverlayToPrimary);
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
