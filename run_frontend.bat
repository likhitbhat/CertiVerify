@echo off
setlocal
cd /d "%~dp0frontend"
title CertiVerify Frontend Portal (Next.js)

set "NODE_EXE=node"

echo ===================================================
echo  Starting CertiVerify Frontend Portal on port 3000
echo  Portal URL: http://localhost:3000
echo ===================================================

if not exist "node_modules\next\dist\bin\next" (
    echo [Setup] node_modules not found. Running npm install...
    call npm install
    if errorlevel 1 (
        echo [Error] npm install failed.
        pause
        exit /b 1
    )
) else (
    echo [Setup] node_modules already present, skipping npm install.
)

if not exist ".next" (
    echo [Setup] .next build not found. Running npm run build...
    call npm run build
    if errorlevel 1 (
        echo [Error] npm run build failed.
        pause
        exit /b 1
    )
)

"%NODE_EXE%" "node_modules/next/dist/bin/next" start -p 3000
echo.
echo Frontend server stopped.
pause
