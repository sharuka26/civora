@echo off
title Civora Platform - Tamil Nadu Government Portal
echo =====================================================================
echo          CIVORA - Smart Citizen Scheme and Career Guidance
echo              Strictly Tamil Nadu Government Platform
echo =====================================================================
echo.

:: 1. Check if MySQL is running on port 3307
netstat -ano | findstr ":3307 " >nul
if %ERRORLEVEL% equ 0 (
    echo [OK] MySQL is already running on port 3307.
) else (
    echo [..] Starting MySQL database on port 3307...
    start "Civora MySQL" /min "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysqld.exe" --datadir="C:\Users\Rithik subramaniam\mysql_civora_data" --port=3307 --mysqlx=0 --console
    timeout /t 3 /nobreak >nul
)

:: 2. Check if Spring Boot is running on port 8080
netstat -ano | findstr ":8080 " >nul
if %ERRORLEVEL% equ 0 (
    echo [OK] Spring Boot Backend is already running on port 8080.
) else (
    echo [..] Starting Spring Boot Backend on port 8080...
    start "Civora Spring Boot Backend" "C:\Program Files\Java\jdk-24\bin\java.exe" "@C:/Users/Rithik subramaniam/Documents/workspace-spring-tools-for-eclipse-5.2.0.RELEASE/civora/java_args.txt"
    timeout /t 5 /nobreak >nul
)

echo.
echo =====================================================================
echo  Civora Backend is ACTIVE:
echo   - Spring Boot REST API: http://localhost:8080/api/opportunities
echo   - MySQL Database:       localhost:3307 / civora_db
echo =====================================================================
echo.
pause
