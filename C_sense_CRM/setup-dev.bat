@echo off
REM Csense CRM Development Setup Script for Windows
echo 🚀 Setting up Csense CRM Development Environment

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python is not installed. Please install Python 3.8 or higher.
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Node.js is not installed. Please install Node.js 18 or higher.
    pause
    exit /b 1
)

echo 📦 Setting up Backend...
cd backend

REM Create virtual environment
python -m venv venv
call venv\Scripts\activate.bat

REM Install Python dependencies
pip install -r requirements.txt

REM Copy environment file
if not exist .env (
    copy .env.example .env
    echo ✅ Created .env file from template. Please update with your configuration.
)

cd ..

echo 🌐 Setting up Frontend...
cd frontend

REM Install Node.js dependencies
npm install

REM Create environment file
if not exist .env (
    echo VITE_API_URL=http://localhost:8000 > .env
    echo ✅ Created frontend .env file.
)

cd ..

echo 🎉 Setup complete!
echo.
echo 📋 Next steps:
echo 1. Update backend\.env with your MongoDB connection string
echo 2. Start MongoDB (if using local installation)
echo 3. Run the backend: cd backend ^&^& venv\Scripts\activate ^&^& uvicorn main:app --reload
echo 4. Run the frontend: cd frontend ^&^& npm run dev
echo.
echo 🌟 Access your application:
echo    Frontend: http://localhost:3000
echo    Backend API: http://localhost:8000
echo    API Docs: http://localhost:8000/docs
echo.
echo 👤 Default admin credentials:
echo    Email: admin@csense.ai
echo    Password: admin123

pause
