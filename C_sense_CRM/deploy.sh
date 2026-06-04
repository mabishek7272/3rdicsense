#!/bin/bash

# Csense CRM Production Deployment Script
echo "🚀 Deploying Csense CRM to Production"

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create production environment file if it doesn't exist
if [ ! -f .env.production ]; then
    cat > .env.production << EOL
# Production Environment Configuration
MONGODB_URL=mongodb://admin:change-this-password@mongodb:27017/csense_crm?authSource=admin
DATABASE_NAME=csense_crm
SECRET_KEY=$(openssl rand -hex 32)
ALLOWED_ORIGINS=https://crm.csense.airivu.ai
DEBUG=false
ENVIRONMENT=production

# MongoDB
MONGO_INITDB_ROOT_USERNAME=admin
MONGO_INITDB_ROOT_PASSWORD=change-this-password
MONGO_INITDB_DATABASE=csense_crm

# Frontend
VITE_API_URL=https://api.csense.airivu.ai
EOL
    echo "✅ Created .env.production file. Please update passwords and URLs."
    echo "⚠️  IMPORTANT: Update the MongoDB password and other sensitive values!"
fi

# Build and start services
echo "🔨 Building Docker images..."
docker-compose -f docker-compose.yml --env-file .env.production build

echo "🚀 Starting services..."
docker-compose -f docker-compose.yml --env-file .env.production up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check if services are running
if docker-compose ps | grep -q "Up"; then
    echo "✅ Services are running successfully!"
    echo ""
    echo "🌟 Deployment Information:"
    echo "   Frontend: http://localhost (port 80)"
    echo "   Backend API: http://localhost:8000"
    echo "   MongoDB: localhost:27017"
    echo ""
    echo "📋 Next steps:"
    echo "1. Configure your domain DNS to point to this server"
    echo "2. Set up SSL certificates (Let's Encrypt recommended)"
    echo "3. Configure firewall rules"
    echo "4. Set up monitoring and backups"
    echo ""
    echo "👤 Default admin credentials:"
    echo "   Email: admin@csense.ai"
    echo "   Password: admin123"
    echo "   ⚠️  Please change the admin password immediately!"
else
    echo "❌ Some services failed to start. Check logs with: docker-compose logs"
    exit 1
fi
