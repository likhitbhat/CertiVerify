@echo off
setlocal
cd /d "%~dp0"
title CertiVerify Backend Server (FastAPI)

set "PYTHON_EXE=%~dp0backend\.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" set "PYTHON_EXE=python"

echo ===================================================
echo  Starting CertiVerify Backend Server on port 8000
echo  FastAPI OpenAPI Docs: http://127.0.0.1:8000/docs
echo ===================================================

"%PYTHON_EXE%" -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000
echo.
echo Backend server stopped.
pause
