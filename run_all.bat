@echo off
setlocal
cd /d "%~dp0"
title CertiVerify Launcher

echo ===================================================
echo  Launching CertiVerify Full-Stack Application
echo  Backend API:  http://127.0.0.1:8000/docs
echo  Frontend UI:  http://localhost:3000
echo ===================================================

start "CertiVerify Backend" cmd /c ""%~dp0run_backend.bat""
timeout /t 2 /nobreak > nul
start "CertiVerify Frontend" cmd /c ""%~dp0run_frontend.bat""
timeout /t 3 /nobreak > nul
start "" "http://localhost:3000"

echo.
echo Both servers launched in separate windows and browser opened!
echo Close those server windows when you want to stop CertiVerify.
pause
