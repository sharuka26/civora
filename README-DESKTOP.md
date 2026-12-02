# Civora Desktop (Windows)

This folder is a desktop wrapper around the included original Civora web project. The original HTML, CSS, JavaScript, Python backend, and starting `database.json` live in `civora/`.

## Run during development

1. Install Node.js LTS and Python 3 on Windows.
2. From this folder, run `npm install` once.
3. Run `npm start`.

Electron starts `civora/backend/server.py` automatically and opens Civora in a desktop window.

## Build the installer

After the one-time `npm install`, run:

```powershell
npm run dist
```

The command installs PyInstaller for the active Python installation, packages the backend as `CivoraBackend.exe`, then creates the NSIS installer in `release/`.

## Data location

The installed app stores its editable database under the Windows user profile's Civora app-data folder. Updating or reinstalling the app will not overwrite an existing user's saved database.

## Notes

- No external Python packages are required by Civora itself.
- The project currently uses port 5000 for its local API and UI server. Close another copy of Civora if that port is occupied.
- An unsigned installer can cause Windows SmartScreen to show a warning; code signing is required for a production distribution.
