const { app, BrowserWindow } = require("electron");

const webUrl = process.env.SMS_WEB_URL || "http://localhost:3000";
let allowedOrigin = null;
try {
  allowedOrigin = new URL(webUrl).origin;
} catch {
  allowedOrigin = null;
}

function createWindow() {
  const window = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 1024,
    minHeight: 700,
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      sandbox: true,
      allowRunningInsecureContent: false,
    },
  });

  const webUrl = process.env.SMS_WEB_URL || "http://localhost:3000";
  window.loadURL(webUrl);
  window.webContents.setWindowOpenHandler(({ url }) => {
    if (allowedOrigin && new URL(url).origin === allowedOrigin) {
      return { action: "allow", overrideBrowserWindowOptions: { webPreferences: { nodeIntegration: false, contextIsolation: true, sandbox: true } } };
    }
    return { action: "deny" };
  });
  window.webContents.on("will-navigate", (event, url) => {
    if (!allowedOrigin || new URL(url).origin !== allowedOrigin) event.preventDefault();
  });
}

app.whenReady().then(() => {
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});
