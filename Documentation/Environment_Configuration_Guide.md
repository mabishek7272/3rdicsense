# C.SENSE Environment Configuration Guide

## Overview

This guide explains how to properly configure environment variables for the C.SENSE system. All MongoDB connections and sensitive configuration data now use environment variables instead of hardcoded values.

## Environment Files Structure

```
csense/
├── .env.template                           # Template with all variables
├── backend/
│   ├── .env.production                     # Backend production config
│   └── .env                               # Backend development config
├── frontend/
│   ├── .env.production                     # Frontend production config
│   └── .env                               # Frontend development config
└── C_sense_CRM/
    ├── .env.production                     # CRM root production config
    ├── backend/
    │   └── .env.production                 # CRM backend production config
    └── frontend/
        └── .env.production                 # CRM frontend production config
```

## Key Environment Variables

### Database Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `MONGO_URL` | Main MongoDB connection string | `mongodb://user:pass@host:port/db?authSource=db` |
| `MONGODB_URL` | Alternative MongoDB connection (CRM) | Same as MONGO_URL |
| `DATABASE_NAME` | Database name | `csense_production_db` |

### Backend Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `BACKEND_HOST` | Backend server host | `0.0.0.0` |
| `BACKEND_PORT` | Backend server port | `8005` |
| `SECRET_KEY` | JWT secret key | `your-super-secure-secret-key` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token expiration | `1440` |

### Frontend Configuration

| Variable | Description | Example |
|----------|-------------|---------|
| `VITE_API_BASE_URL` | Backend API URL | `https://csense.airivu.in` |
| `VITE_WS_BASE_URL` | WebSocket URL | `wss://csense.airivu.in` |
| `VITE_DETECTION_SERVICE_URL` | Detection service URL | `https://detection.csense.airivu.in` |

## Security Best Practices

### 1. Never Hardcode Credentials
- ❌ **Wrong**: `mongodb://user:password@host:port/db`
- ✅ **Correct**: `os.getenv('MONGO_URL')`

### 2. Use Strong Secret Keys
```bash
# Generate a secure secret key
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Environment-Specific Configuration
- Development: Use `.env` files
- Production: Use system environment variables or secure secret management

### 4. File Permissions
```bash
# Secure environment files
chmod 600 .env.production
```

## Configuration Files Updated

### Backend Files
1. **`backend/mongodb_connection.py`**
   - Now uses `os.getenv('MONGO_URL')` instead of hardcoded URI
   - Loads from `.env.production` file

2. **`backend/main.py`**
   - Already uses environment variables correctly
   - Loads from `.env.production` file

### CRM Files
1. **`C_sense_CRM/backend/app/config.py`**
   - All settings now use `os.getenv()` with fallbacks
   - Supports both MONGO_URL and MONGODB_URL variables

2. **`C_sense_CRM/backend/create_admin_user.py`**
   - Updated to use environment variables
   - Loads from `.env.production` file

### Frontend Files
- Frontend files already use `VITE_*` environment variables correctly
- No direct MongoDB connections (as expected)

## Migration Steps

### 1. Update Environment Files
```bash
# Copy template and update with your values
cp .env.template .env.production

# Update all environment files with your actual values
# - Replace placeholder URLs with your domain
# - Set secure secret keys
# - Configure database credentials
```

### 2. Verify Configuration
```bash
# Test backend connection
cd backend
python -c "from mongodb_connection import test_async_connection; import asyncio; asyncio.run(test_async_connection())"

# Test CRM connection
cd C_sense_CRM/backend
python create_admin_user.py
```

### 3. Deploy Changes
```bash
# Restart services to pick up new environment variables
pm2 restart all

# Or restart individual services
pm2 restart csense-backend
pm2 restart csense-crm-backend
```

## Environment Variable Precedence

1. **System Environment Variables** (highest priority)
2. **`.env.production` file**
3. **Default fallback values** (lowest priority)

## Troubleshooting

### Common Issues

1. **Connection Refused**
   - Check if `MONGO_URL` is correctly set
   - Verify MongoDB server is running
   - Check firewall settings

2. **Authentication Failed**
   - Verify username/password in connection string
   - Check `authSource` parameter
   - Ensure user has proper permissions

3. **Environment Variables Not Loading**
   - Check file permissions on `.env.production`
   - Verify file exists in correct location
   - Restart application after changes

### Debug Commands

```bash
# Check environment variables
printenv | grep MONGO
printenv | grep VITE_

# Test MongoDB connection
mongosh "mongodb://user:pass@host:port/db?authSource=db"

# Check application logs
pm2 logs csense-backend
pm2 logs csense-crm-backend
```

## Security Considerations

### Production Deployment
1. **Use System Environment Variables**
   ```bash
   export MONGO_URL="mongodb://user:pass@host:port/db?authSource=db"
   export SECRET_KEY="your-secure-secret-key"
   ```

2. **Secure Secret Management**
   - Use AWS Secrets Manager, Azure Key Vault, or similar
   - Rotate secrets regularly
   - Monitor access logs

3. **Network Security**
   - Use VPN or private networks for database connections
   - Enable MongoDB authentication and authorization
   - Use TLS/SSL for all connections

### Development Environment
1. **Local Environment Files**
   ```bash
   # .env (for development)
   MONGO_URL=mongodb://localhost:27017/csense_dev
   SECRET_KEY=dev-secret-key
   ```

2. **Git Security**
   ```bash
   # Add to .gitignore
   .env.production
   .env.local
   *.env
   ```

## Monitoring and Maintenance

### Health Checks
- Monitor database connection status
- Check environment variable loading
- Verify service startup logs

### Regular Tasks
- Rotate secret keys quarterly
- Update database credentials annually
- Review environment configuration monthly

## Support

For issues with environment configuration:
1. Check this documentation
2. Review application logs
3. Verify environment variable values
4. Test database connectivity
5. Contact system administrator if needed