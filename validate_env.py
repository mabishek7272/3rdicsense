#!/usr/bin/env python3
"""
Environment Configuration Validator for C.SENSE System
Validates that all required environment variables are properly configured
"""

import os
import sys
from dotenv import load_dotenv
from urllib.parse import urlparse
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

# Load environment variables
load_dotenv('.env.production')

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.ENDC}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.ENDC}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.ENDC}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.ENDC}")

def validate_required_vars():
    """Validate required environment variables"""
    print(f"\n{Colors.BOLD}1. Checking Required Environment Variables{Colors.ENDC}")
    
    required_vars = {
        'MONGO_URL': 'MongoDB connection string',
        'DATABASE_NAME': 'Database name',
        'SECRET_KEY': 'JWT secret key',
        'BACKEND_HOST': 'Backend host',
        'BACKEND_PORT': 'Backend port'
    }
    
    missing_vars = []
    
    for var, description in required_vars.items():
        value = os.getenv(var)
        if value:
            # Mask sensitive values
            if 'SECRET' in var or 'PASSWORD' in var or 'MONGO_URL' in var:
                display_value = f"{value[:10]}...{value[-4:]}" if len(value) > 14 else "***"
            else:
                display_value = value
            print_success(f"{var}: {display_value}")
        else:
            print_error(f"{var}: Not set ({description})")
            missing_vars.append(var)
    
    return len(missing_vars) == 0

def validate_mongodb_url():
    """Validate MongoDB URL format"""
    print(f"\n{Colors.BOLD}2. Validating MongoDB URL Format{Colors.ENDC}")
    
    mongo_url = os.getenv('MONGO_URL')
    if not mongo_url:
        print_error("MONGO_URL not set")
        return False
    
    try:
        parsed = urlparse(mongo_url)
        
        if parsed.scheme != 'mongodb':
            print_error(f"Invalid scheme: {parsed.scheme} (should be 'mongodb')")
            return False
        
        if not parsed.hostname:
            print_error("No hostname found in MongoDB URL")
            return False
        
        if not parsed.username:
            print_warning("No username found in MongoDB URL")
        
        if not parsed.password:
            print_warning("No password found in MongoDB URL")
        
        print_success(f"MongoDB URL format is valid")
        print_info(f"Host: {parsed.hostname}")
        print_info(f"Port: {parsed.port or 27017}")
        print_info(f"Database: {parsed.path.lstrip('/')}")
        
        return True
        
    except Exception as e:
        print_error(f"Invalid MongoDB URL format: {e}")
        return False

async def test_mongodb_connection():
    """Test MongoDB connection"""
    print(f"\n{Colors.BOLD}3. Testing MongoDB Connection{Colors.ENDC}")
    
    mongo_url = os.getenv('MONGO_URL')
    database_name = os.getenv('DATABASE_NAME')
    
    if not mongo_url or not database_name:
        print_error("MongoDB URL or database name not configured")
        return False
    
    try:
        print_info("Attempting to connect to MongoDB...")
        client = AsyncIOMotorClient(mongo_url, serverSelectionTimeoutMS=5000)
        
        # Test connection
        await client.admin.command('ping')
        print_success("MongoDB connection successful")
        
        # Test database access
        db = client[database_name]
        collections = await db.list_collection_names()
        print_success(f"Database access successful ({len(collections)} collections found)")
        
        # Test basic operations
        users_count = await db.users.count_documents({})
        cameras_count = await db.cameras.count_documents({})
        print_info(f"Users: {users_count}, Cameras: {cameras_count}")
        
        client.close()
        return True
        
    except Exception as e:
        print_error(f"MongoDB connection failed: {e}")
        return False

def validate_security_settings():
    """Validate security settings"""
    print(f"\n{Colors.BOLD}4. Checking Security Settings{Colors.ENDC}")
    
    secret_key = os.getenv('SECRET_KEY')
    if secret_key:
        if len(secret_key) < 32:
            print_warning("SECRET_KEY is shorter than 32 characters (recommended minimum)")
        else:
            print_success("SECRET_KEY length is adequate")
        
        if secret_key in ['your-secret-key', 'change-me', 'secret']:
            print_error("SECRET_KEY appears to be a default/weak value")
            return False
        else:
            print_success("SECRET_KEY appears to be custom")
    
    # Check for development values in production
    environment = os.getenv('ENVIRONMENT', 'development')
    if environment == 'production':
        print_success("Environment set to production")
        
        debug = os.getenv('DEBUG', 'False').lower()
        if debug == 'true':
            print_warning("DEBUG is enabled in production environment")
        else:
            print_success("DEBUG is disabled")
    else:
        print_info(f"Environment: {environment}")
    
    return True

def validate_frontend_config():
    """Validate frontend configuration"""
    print(f"\n{Colors.BOLD}5. Checking Frontend Configuration{Colors.ENDC}")
    
    frontend_vars = [
        'VITE_API_BASE_URL',
        'VITE_WS_BASE_URL',
        'VITE_DETECTION_SERVICE_URL'
    ]
    
    all_valid = True
    
    for var in frontend_vars:
        value = os.getenv(var)
        if value:
            if value.startswith('http://localhost') or value.startswith('http://127.0.0.1'):
                print_warning(f"{var}: Using localhost URL in production")
            else:
                print_success(f"{var}: {value}")
        else:
            print_info(f"{var}: Not set (may use defaults)")
    
    return all_valid

def check_file_permissions():
    """Check environment file permissions"""
    print(f"\n{Colors.BOLD}6. Checking File Permissions{Colors.ENDC}")
    
    env_files = [
        '.env.production',
        'backend/.env.production',
        'C_sense_CRM/backend/.env.production'
    ]
    
    for env_file in env_files:
        if os.path.exists(env_file):
            stat = os.stat(env_file)
            mode = oct(stat.st_mode)[-3:]
            
            if mode == '600':
                print_success(f"{env_file}: Secure permissions ({mode})")
            elif mode in ['644', '664']:
                print_warning(f"{env_file}: Readable by others ({mode})")
            else:
                print_info(f"{env_file}: Permissions {mode}")
        else:
            print_info(f"{env_file}: File not found")

async def main():
    """Main validation function"""
    print(f"{Colors.BOLD}C.SENSE Environment Configuration Validator{Colors.ENDC}")
    print("=" * 50)
    
    results = []
    
    # Run all validations
    results.append(validate_required_vars())
    results.append(validate_mongodb_url())
    results.append(await test_mongodb_connection())
    results.append(validate_security_settings())
    results.append(validate_frontend_config())
    
    # Check file permissions (informational)
    check_file_permissions()
    
    # Summary
    print(f"\n{Colors.BOLD}Validation Summary{Colors.ENDC}")
    print("=" * 50)
    
    passed = sum(results)
    total = len(results)
    
    if passed == total:
        print_success(f"All {total} validations passed!")
        print_info("Your environment configuration is ready for production")
        return 0
    else:
        print_error(f"{passed}/{total} validations passed")
        print_warning("Please fix the issues above before deploying to production")
        return 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Validation cancelled by user{Colors.ENDC}")
        sys.exit(1)
    except Exception as e:
        print_error(f"Validation failed with error: {e}")
        sys.exit(1)