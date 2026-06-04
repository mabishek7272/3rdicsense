# C.SENSE CRM - Production Setup Guide

## Overview
This CRM system is designed to manage customers, devices, subscriptions, and alerts for the C.SENSE AI surveillance platform. It integrates with your existing production database and provides a comprehensive admin interface.

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   CRM Frontend  │    │   CRM Backend   │    │   MongoDB       │
│   (React/Vite)  │◄──►│   (FastAPI)     │◄──►│   Production    │
│   Port: 3001    │    │   Port: 8006    │    │   Database      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Nginx       │    │   API Routes    │    │  Collections:   │
│   Reverse       │    │   - Auth        │    │  - crm_users    │
│   Proxy         │    │   - Customers   │    │  - crm_customers│
│   SSL/HTTPS     │    │   - Devices     │    │  - crm_devices  │
└─────────────────┘    │   - Alerts      │    │  - crm_alerts   │
                       │   - Dashboard   │    │  - crm_subs     │
                       └─────────────────┘    └─────────────────┘
```

## 🚀 Quick Start

### 1. Setup Integration
```bash
# Run the integration setup script
python setup-crm-integration.py
```

### 2. Deploy to Production
```bash
# Make deployment script executable
chmod +x deploy-production.sh

# Deploy CRM system
./deploy-production.sh
```

### 3. Configure Nginx
```bash
# Copy Nginx configuration
sudo cp nginx-crm.conf /etc/nginx/sites-available/crm-csense
sudo ln -s /etc/nginx/sites-available/crm-csense /etc/nginx/sites-enabled/

# Test and reload Nginx
sudo nginx -t
sudo systemctl reload nginx
```

### 4. Create Super Admin
```bash
# Create super admin user
docker exec csense-crm-backend python create_admin_user.py
```

## 🔐 Authentication & Access

### Super Admin Credentials
- **Email**: `superadmin@csense.airivu.in`
- **Password**: `CsenseAdmin2024!`
- **Role**: `superadmin` (full access to all CRM features)

### Access URLs
- **CRM Frontend**: https://crm.csense.airivu.in
- **CRM API**: https://crm-api.csense.airivu.in
- **API Documentation**: https://crm-api.csense.airivu.in/docs

## 📊 Features

### Dashboard
- Customer overview and statistics
- Device status monitoring
- Alert management
- Revenue and subscription tracking

### Customer Management
- Add/Edit/Delete customers
- Company information and contacts
- Subscription management
- Device assignments

### Device Management
- Device registration and monitoring
- Status tracking (online/offline)
- Location and configuration management
- Integration with main C.SENSE system

### Alert Management
- Real-time alert monitoring
- Alert acknowledgment and resolution
- Customer-specific alert filtering
- Integration with detection system

### Subscription Management
- Plan management and billing
- Feature access control
- Usage monitoring
- Renewal tracking

## 🔧 Configuration

### Environment Variables

#### Backend (.env.production)
```env
ENVIRONMENT=production
MONGODB_URL=mongodb://csense_admin:CsenseSecure2024!@103.118.158.92:27017/csense_production_db?authSource=csense_production_db
DATABASE_NAME=csense_production_db
SECRET_KEY=csense-crm-production-secret-key-2024-ultra-secure
ALLOWED_ORIGINS=https://crm.csense.airivu.in,https://csense.airivu.in
CSENSE_API_URL=https://csense.airivu.in
```

#### Frontend (.env)
```env
VITE_API_URL=https://crm-api.csense.airivu.in
```

## 🔗 Integration Points

### Database Integration
- Uses same MongoDB instance as main C.SENSE system
- Separate collections with `crm_` prefix
- Shared user authentication for device access

### API Integration
- Connects to main C.SENSE API for device data
- Syncs alerts from detection system
- Integrates with user management system

### Data Flow
```
Main C.SENSE System → MongoDB → CRM Backend → CRM Frontend
                   ↓
            Detection Alerts → CRM Alerts → Customer Notifications
```

## 🛠️ Development

### Local Development
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Building for Production
```bash
# Backend Docker build
docker build -t csense-crm-backend ./backend

# Frontend Docker build
docker build -t csense-crm-frontend ./frontend
```

## 📝 API Endpoints

### Authentication
- `POST /api/auth/login` - User login
- `GET /api/auth/me` - Get current user
- `GET /api/auth/users` - List users (admin only)

### Customers
- `GET /api/customers` - List customers
- `POST /api/customers` - Create customer
- `GET /api/customers/{id}` - Get customer details
- `PUT /api/customers/{id}` - Update customer
- `DELETE /api/customers/{id}` - Delete customer

### Devices
- `GET /api/devices` - List devices
- `POST /api/devices` - Register device
- `GET /api/devices/{id}` - Get device details
- `PUT /api/devices/{id}` - Update device
- `POST /api/devices/{id}/heartbeat` - Device heartbeat

### Alerts
- `GET /api/alerts` - List alerts
- `GET /api/alerts/{id}` - Get alert details
- `PUT /api/alerts/{id}/acknowledge` - Acknowledge alert
- `PUT /api/alerts/{id}/resolve` - Resolve alert

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics

## 🔒 Security

### Authentication
- JWT-based authentication
- Role-based access control (superadmin, admin, customer)
- Secure password hashing with bcrypt

### Network Security
- HTTPS only in production
- CORS configured for specific domains
- Security headers via Nginx

### Database Security
- MongoDB authentication enabled
- Connection string with credentials
- Separate collections for CRM data

## 🚨 Monitoring & Maintenance

### Health Checks
- Backend health endpoint: `/health`
- Docker container health checks
- Database connection monitoring

### Logs
```bash
# View CRM backend logs
docker logs csense-crm-backend

# View CRM frontend logs
docker logs csense-crm-frontend
```

### Backup
- MongoDB data is backed up with main system
- CRM-specific collections: `crm_*`
- File uploads in `/var/www/crm-uploads/`

## 🆘 Troubleshooting

### Common Issues

1. **Database Connection Failed**
   - Check MongoDB credentials in `.env.production`
   - Verify network connectivity to database server
   - Check firewall rules

2. **CORS Errors**
   - Verify `ALLOWED_ORIGINS` in backend config
   - Check Nginx CORS headers
   - Ensure frontend URL matches allowed origins

3. **Authentication Issues**
   - Verify JWT secret key configuration
   - Check token expiration settings
   - Ensure user exists in database

4. **API Not Accessible**
   - Check Docker container status
   - Verify port mappings (8006 for backend)
   - Check Nginx configuration and SSL certificates

### Support
For technical support, contact the development team or check the API documentation at `/docs`.

## 📈 Future Enhancements

- Real-time notifications via WebSocket
- Advanced analytics and reporting
- Mobile app integration
- Multi-tenant support
- Advanced billing and invoicing
- Integration with external CRM systems