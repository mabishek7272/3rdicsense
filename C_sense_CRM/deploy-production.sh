#!/bin/bash

# C.SENSE CRM Production Deployment Script

echo "🚀 Starting C.SENSE CRM Production Deployment..."
echo "=================================================="

# Create necessary directories
echo "📁 Creating directories..."
sudo mkdir -p /var/www/crm-uploads
sudo chown -R www-data:www-data /var/www/crm-uploads

# Create Docker network if it doesn't exist
echo "🌐 Setting up Docker network..."
docker network create csense-network 2>/dev/null || echo "Network already exists"

# Build and start services
echo "🔨 Building and starting CRM services..."
docker-compose -f docker-compose.production.yml down
docker-compose -f docker-compose.production.yml build --no-cache
docker-compose -f docker-compose.production.yml up -d

# Wait for services to start
echo "⏳ Waiting for services to start..."
sleep 10

# Create super admin user
echo "👤 Creating super admin user..."
docker exec csense-crm-backend python create_admin_user.py

# Check service status
echo "🔍 Checking service status..."
docker-compose -f docker-compose.production.yml ps

echo ""
echo "✅ CRM Deployment completed!"
echo "=================================================="
echo "🌐 CRM Frontend: http://your-domain:3001"
echo "🔧 CRM API: http://your-domain:8006"
echo "📚 API Docs: http://your-domain:8006/docs"
echo ""
echo "🔑 Super Admin Credentials:"
echo "   Email: superadmin@csense.airivu.in"
echo "   Password: CsenseAdmin2024!"
echo ""
echo "⚠️  Remember to:"
echo "   1. Configure reverse proxy (Nginx) for HTTPS"
echo "   2. Set up proper domain names"
echo "   3. Configure email settings"
echo "   4. Change default passwords"