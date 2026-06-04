#!/bin/bash

echo "🚀 Deploying CRM System..."

# Navigate to CRM directory
cd /var/www/csense/C_sense_CRM

# Pull latest changes
echo "📥 Pulling latest changes..."
git pull origin main

# Install/update backend dependencies
echo "🐍 Installing backend dependencies..."
source /var/www/csense/backend/venv/bin/activate
cd backend
pip install -r requirements.txt

# Install/update frontend dependencies and build
echo "⚛️ Building frontend..."
cd ../frontend
npm install
npm run build

# Copy PM2 configs
echo "📋 Setting up PM2 configs..."
cd ..
cp pm2-crm-backend.json /var/www/csense/
cp pm2-crm-frontend.json /var/www/csense/

# Stop existing PM2 processes
echo "🛑 Stopping existing processes..."
pm2 stop crm-backend crm-frontend 2>/dev/null || true
pm2 delete crm-backend crm-frontend 2>/dev/null || true

# Start new PM2 processes
echo "▶️ Starting CRM services..."
pm2 start /var/www/csense/pm2-crm-backend.json
pm2 start /var/www/csense/pm2-crm-frontend.json

# Setup nginx
echo "🌐 Setting up nginx..."
sudo cp nginx-crm-site.conf /etc/nginx/sites-available/crm.csense.airivu.in
sudo ln -sf /etc/nginx/sites-available/crm.csense.airivu.in /etc/nginx/sites-enabled/

# Test and reload nginx
echo "🔄 Reloading nginx..."
sudo nginx -t && sudo systemctl reload nginx

# Save PM2 processes
pm2 save

echo "✅ CRM deployment complete!"
echo ""
echo "🌟 Services Status:"
pm2 status | grep crm
echo ""
echo "🔗 Access URLs:"
echo "   Frontend: https://crm.csense.airivu.in"
echo "   API Docs: https://crm.csense.airivu.in/docs"
echo "   Health: https://crm.csense.airivu.in/health"
echo ""
echo "👤 Login: admin@csense.ai / admin123"