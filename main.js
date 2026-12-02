"use strict";

const { app, BrowserWindow, dialog } = require("electron");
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
app.setPath("userData", path.join(localAppData, "CivoraDesktop"));

// --- Single instance lock -------------------------------------------------
// Without this, launching Civora twice (e.g. double-clicking the shortcut
// while it is still starting) spawns a second backend process that fails to
// bind port 5000 and dies, wasting startup time and cluttering logs.
const gotLock = app.requestSingleInstanceLock();
if (!gotLock) {
  app.quit();
} else {
  app.on("second-instance", () => {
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

  if (app.isPackaged) {
    if (!fs.existsSync(paths.executable)) {
      throw new Error(`Backend executable not found at: ${paths.executable}`);
    }
    backendProcess = spawn(paths.executable, [], {
      cwd: paths.civoraDir,
      env: environment,
      windowsHide: true,
      stdio: ["ignore", "pipe", "pipe"]
    });
  } else {
    backendProcess = spawn("python", [path.join(paths.civoraDir, "backend", "server.py")], {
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
    stderrTail.push(`spawn error: ${error.message}`);
    console.error("Could not start Civora backend:", error);
  });
}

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
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 920,
    minWidth: 1024,
    minHeight: 680,
    title: "Civora",
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true
    }
  });
  mainWindow.loadURL(SERVER_URL);
}

app.whenReady().then(async () => {
  if (!gotLock) return; // a second instance: the lock owner handles startup
  try {
    // A backend may already be listening on 5000 — e.g. left over from a
    // previous session that was force-killed rather than closed normally,
    // so it never got the chance to be terminated. Reuse it instead of
    // spawning a second process that will just fail to bind the port.
    const alreadyHealthy = await pingHealth(800);
    if (alreadyHealthy) {
      console.log("An existing healthy Civora backend was found on port 5000; reusing it.");
      backendOwnedByUs = false;
    } else {
      startBackend();
    }
    await waitForServer();
    createWindow();
  } catch (error) {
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
  if (BrowserWindow.getAllWindows().length === 0) createWindow();
});

// This app only supports Windows; without this handler the process (and its
// spawned backend) can be left running invisibly after the window closes,
// which is exactly the kind of orphaned process that causes port 5000 to
// be occupied on the next launch.
app.on("window-all-closed", () => {
  app.quit();
});

app.on("before-quit", () => {
  if (backendOwnedByUs && backendProcess && !backendProcess.killed) {
    backendProcess.kill();
  }
});
