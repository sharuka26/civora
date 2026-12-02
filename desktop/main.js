"use strict";

const { app, BrowserWindow, dialog, shell } = require("electron");
const { spawn } = require("child_process");
const fs = require("fs");
const http = require("http");
const path = require("path");

const PORT = 5000;
const SERVER_URL = `http://127.0.0.1:${PORT}`;
const STARTUP_TIMEOUT_MS = Number(process.env.CIVORA_STARTUP_TIMEOUT_MS) || 20000;
const STDERR_TAIL_LINES = 60;

let backendProcess;
let mainWindow;
let backendOwnedByUs = false; // false if we're reusing an already-healthy backend we didn't spawn
const stderrTail = [];

const localAppData = process.env.LOCALAPPDATA || app.getPath("appData");
const userDataPath = path.join(localAppData, "CivoraDesktop");
app.setPath("userData", userDataPath);

const logFile = path.join(userDataPath, "civora-desktop.log");
function writeLog(msg) {
  try {
    if (!fs.existsSync(userDataPath)) fs.mkdirSync(userDataPath, { recursive: true });
    const line = `[${new Date().toISOString()}] ${msg}\n`;
    fs.appendFileSync(logFile, line, "utf8");
  } catch (e) {}
  console.log(msg);
}

writeLog(`Civora starting. isPackaged=${app.isPackaged}, pid=${process.pid}`);

// --- Single instance lock -------------------------------------------------
const gotLock = app.requestSingleInstanceLock();
writeLog(`requestSingleInstanceLock: gotLock=${gotLock}`);
if (!gotLock) {
  writeLog("Another instance is running. Quitting.");
  app.quit();
} else {
  app.on("second-instance", () => {
    writeLog("second-instance event triggered");
    if (mainWindow) {
      if (mainWindow.isMinimized()) mainWindow.restore();
      mainWindow.focus();
    }
  });
}

function desktopPaths() {
  const resourceRoot = app.isPackaged ? process.resourcesPath : path.join(__dirname, "..");
  return {
    civoraDir: path.join(resourceRoot, "civora"),
    executable: path.join(resourceRoot, "backend", "CivoraBackend.exe"),
    initialDatabase: path.join(resourceRoot, "initial-database.json"),
    dataDir: path.join(app.getPath("userData"), "data")
  };
}

function pingHealth(timeoutMs = 1500) {
  return new Promise((resolve) => {
    const request = http.get(`${SERVER_URL}/api/health`, (response) => {
      response.resume();
      resolve(response.statusCode === 200);
    });
    request.on("error", () => resolve(false));
    request.setTimeout(timeoutMs, () => {
      request.destroy();
      resolve(false);
    });
  });
}

function startBackend() {
  const paths = desktopPaths();
  const environment = {
    ...process.env,
    CIVORA_PORT: String(PORT),
    CIVORA_STATIC_DIR: paths.civoraDir,
    CIVORA_DATA_DIR: paths.dataDir
  };

  const serverPy = path.join(paths.civoraDir, "backend", "server.py");
  if (fs.existsSync(serverPy)) {
    writeLog(`startBackend: launching python with ${serverPy}`);
    backendProcess = spawn("python", [serverPy], {
      cwd: paths.civoraDir,
      env: environment,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"]
    });
  } else if (app.isPackaged) {
    if (!fs.existsSync(paths.executable)) {
      throw new Error(`Backend executable not found at: ${paths.executable}`);
    }
    writeLog(`startBackend: launching executable ${paths.executable}`);
    backendProcess = spawn(paths.executable, [], {
      cwd: paths.civoraDir,
      env: environment,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"]
    });
  } else {
    backendProcess = spawn("python", [serverPy], {
      cwd: paths.civoraDir,
      env: environment,
      stdio: ["ignore", "pipe", "pipe"]
    });
  }
  backendOwnedByUs = true;

  const captureLine = (prefix) => (data) => {
    const text = data.toString();
    console.log(`${prefix} ${text.trim()}`);
    for (const line of text.split(/\r?\n/)) {
      if (!line) continue;
      stderrTail.push(line);
      if (stderrTail.length > STDERR_TAIL_LINES) stderrTail.shift();
    }
  };
  if (backendProcess.stdout) backendProcess.stdout.on("data", captureLine("[BACKEND]"));
  if (backendProcess.stderr) backendProcess.stderr.on("data", captureLine("[BACKEND ERR]"));

  backendProcess.on("error", (error) => {
    writeLog(`backend spawn error: ${error.message}`);
    stderrTail.push(`spawn error: ${error.message}`);
    console.error("Could not start Civora backend:", error);
  });

  backendProcess.on("exit", (code, signal) => {
    writeLog(`backendProcess exited: code=${code}, signal=${signal}`);
  });
}

process.on("uncaughtException", (err) => {
  writeLog(`uncaughtException in main process: ${err && err.stack ? err.stack : err}`);
});

process.on("unhandledRejection", (reason) => {
  writeLog(`unhandledRejection in main process: ${reason}`);
});

process.on("exit", (code) => {
  writeLog(`main process exit event with code: ${code}`);
});

function waitForServer(timeoutMs = STARTUP_TIMEOUT_MS) {
  const started = Date.now();
  console.log(`Waiting for backend server on ${SERVER_URL}...`);
  return new Promise((resolve, reject) => {
    let settled = false;
    const finish = (fn, arg) => {
      if (settled) return;
      settled = true;
      if (backendProcess) backendProcess.removeListener("exit", onExit);
      fn(arg);
    };

    // If the backend process we spawned dies before ever answering a
    // health check, don't wait out the full timeout — report immediately
    // with whatever it printed to stderr.
    const onExit = (code, signal) => {
      finish(
        reject,
        new Error(
          `Civora's backend process exited before it was ready (code ${code}, signal ${signal || "none"}).\n\n` +
            (stderrTail.length ? `Last output:\n${stderrTail.join("\n")}` : "No output was captured from the process.")
        )
      );
    };
    if (backendProcess) backendProcess.once("exit", onExit);

    const attempt = async () => {
      const elapsed = Date.now() - started;
      const healthy = await pingHealth();
      if (settled) return;
      if (healthy) {
        console.log(`✓ Backend is healthy (${elapsed}ms)`);
        return finish(resolve);
      }
      retry();
    };
    const retry = () => {
      const elapsed = Date.now() - started;
      if (elapsed >= timeoutMs) {
        finish(
          reject,
          new Error(
            `Civora's local service did not start within ${Math.round(timeoutMs / 1000)} seconds.\n\n` +
              (stderrTail.length
                ? `Last backend output:\n${stderrTail.join("\n")}`
                : "The backend produced no output. It may be blocked by antivirus/firewall, or the executable failed to launch.")
          )
        );
      } else {
        setTimeout(attempt, 300);
      }
    };
    attempt();
  });
}

function createWindow() {
  writeLog("createWindow: creating BrowserWindow");
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1024,
    minHeight: 680,
    title: "Civora",
    backgroundColor: "#FAF5FF",
    show: false,
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });

  mainWindow.once("ready-to-show", () => {
    writeLog("mainWindow: ready-to-show fired, showing window");
    mainWindow.show();
  });

  // Open all external official application links in system default browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    writeLog(`setWindowOpenHandler: opening external portal link: ${url}`);
    if (url.startsWith("http://") || url.startsWith("https://")) {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });

  mainWindow.webContents.on("will-navigate", (event, url) => {
    if (url.startsWith("http://127.0.0.1") || url.startsWith("http://localhost") || url.startsWith("file://")) {
      return;
    }
    event.preventDefault();
    writeLog(`will-navigate: opening external portal link: ${url}`);
    shell.openExternal(url);
  });

  mainWindow.webContents.on("did-finish-load", () => {
    writeLog("mainWindow: did-finish-load fired successfully");
  });

  mainWindow.webContents.on("did-fail-load", (event, errorCode, errorDescription) => {
    writeLog(`mainWindow did-fail-load: ${errorDescription} (${errorCode}). Retrying...`);
    setTimeout(() => {
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.loadURL(SERVER_URL);
      }
    }, 500);
  });

  mainWindow.webContents.on("render-process-gone", (event, details) => {
    writeLog(`mainWindow render-process-gone: ${JSON.stringify(details)}`);
  });

  mainWindow.webContents.on("console-message", (event, level, message, line, sourceId) => {
    writeLog(`[RENDERER] ${message} (${sourceId}:${line})`);
  });

  mainWindow.on("close", (e) => {
    writeLog("mainWindow close event fired");
  });

  mainWindow.on("closed", () => {
    writeLog("mainWindow closed event fired");
    mainWindow = null;
  });

  setTimeout(() => {
    if (mainWindow && !mainWindow.isDestroyed() && !mainWindow.isVisible()) {
      writeLog("mainWindow fallback: 3s timer fired, showing window");
      mainWindow.show();
    }
  }, 3000);

  writeLog(`mainWindow: loading ${SERVER_URL}`);
  mainWindow.loadURL(SERVER_URL);
}

app.whenReady().then(async () => {
  writeLog("app.whenReady resolved");
  if (!gotLock) return; // a second instance: the lock owner handles startup
  try {
    const alreadyHealthy = await pingHealth(800);
    writeLog(`pingHealth: alreadyHealthy=${alreadyHealthy}`);
    if (alreadyHealthy) {
      writeLog("An existing healthy Civora backend was found on port 5000; reusing it.");
      backendOwnedByUs = false;
    } else {
      startBackend();
    }
    await waitForServer();
    createWindow();
  } catch (error) {
    writeLog(`Startup failed: ${error.message}`);
    console.error("Startup failed:", error.message);
    await dialog.showMessageBox({
      type: "error",
      title: "Civora could not start",
      message: "Civora's local service did not start correctly.",
      detail: error.message
    });
    app.quit();
  }
});

app.on("activate", () => {
  writeLog("app activate event");
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});

app.on("window-all-closed", () => {
  writeLog("window-all-closed fired. Calling app.quit()");
  app.quit();
});

app.on("before-quit", () => {
  writeLog("before-quit fired");
  if (backendOwnedByUs && backendProcess && !backendProcess.killed) {
    backendProcess.kill();
  }
});
