@echo off
echo 🚀 Starting Csense CRM Development Environment

REM Check if we're in the right directory
if not exist package.json (
    echo ❌ Please run this script from the frontend directory
    pause
    exit /b 1
)

REM Check if node_modules exists
if not exist node_modules (
    echo 📦 Installing dependencies...
    npm install
)

REM Start the development server
echo 🌐 Starting frontend development server...
npm run dev

pause
