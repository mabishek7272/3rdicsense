#!/bin/bash

# Csense CRM Development Setup Script
echo "🚀 Setting up Csense CRM Development Environment"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 18 or higher."
    exit 1
fi

# Check if MongoDB is running (optional)
if ! command -v mongod &> /dev/null; then
    echo "⚠️  MongoDB is not installed locally. You can use Docker or MongoDB Atlas."
fi

echo "📦 Setting up Backend..."
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Copy environment file
if [ ! -f .env ]; then
    cp .env.example .env
    echo "✅ Created .env file from template. Please update with your configuration."
fi

cd ..

echo "🌐 Setting up Frontend..."
cd frontend

# Install Node.js dependencies
npm install

# Create environment file
if [ ! -f .env ]; then
    echo "VITE_API_URL=http://localhost:8000" > .env
    echo "✅ Created frontend .env file."
fi

cd ..

echo "🎉 Setup complete!"
echo ""
echo "📋 Next steps:"
echo "1. Update backend/.env with your MongoDB connection string"
echo "2. Start MongoDB (if using local installation)"
echo "3. Run the backend: cd backend && source venv/bin/activate && uvicorn main:app --reload"
echo "4. Run the frontend: cd frontend && npm run dev"
echo ""
echo "🌟 Access your application:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"
echo ""
echo "👤 Default admin credentials:"
echo "   Email: admin@csense.ai"
echo "   Password: admin123"
