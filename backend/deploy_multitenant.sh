#!/bin/bash
# Multi-tenant Deployment Script

echo "🚀 Deploying Multi-tenant C.SENSE Backend"
echo "========================================"

# Stop current backend
echo "🛑 Stopping current backend..."
pm2 stop csense-backend

# Backup current main.py
echo "💾 Creating backup..."
cp main.py main_backup_$(date +%Y%m%d_%H%M%S).py

# Deploy updated backend
echo "🔄 Deploying updated backend..."
cp main_updated.py main.py

# Update environment variables
echo "🔧 Updating environment..."
if [ ! -f .env.production ]; then
    cp .env.migration .env.production
fi

# Restart backend
echo "🚀 Starting updated backend..."
pm2 start csense-backend

# Verify deployment
echo "✅ Verifying deployment..."
sleep 3
pm2 status

echo "🎉 Deployment complete!"
echo "📋 Test with: curl -X POST http://localhost:8005/api/health"
