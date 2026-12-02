@echo off
title Civora TN Opportunity Platform Launcher
echo ===============================================================
echo     CIVORA - Tamil Nadu Opportunity Discovery Platform
echo ===============================================================
echo.
echo Starting Civora Backend Server on http://localhost:5000 ...
echo Opening Civora Web Application in your Browser...
echo.

start "" "http://localhost:5000"
python backend\server.py

pause
