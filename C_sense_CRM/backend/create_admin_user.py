#!/usr/bin/env python3
"""
Script to create an admin user for Csense CRM
"""
import asyncio
import sys
import os
from passlib.context import CryptContext
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('.env.production')

MONGODB_URL = os.getenv('MONGODB_URL', 'mongodb://localhost:27017/csense_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def create_admin_user():
    """Create an admin user in the database"""
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    users_collection = db.users
    
    try:
        admin_email = "admin@csense.ai"
        admin_password = "admin123"
        admin_full_name = "CRM Administrator"
        
        # Check if admin user already exists
        existing_user = await users_collection.find_one({"email": admin_email})
        
        if existing_user:
            print(f"✅ Admin user already exists with email: {admin_email}")
            print(f"📧 Email: {admin_email}")
            print(f"🔑 Password: {admin_password}")
            return
        
        # Create admin user document (compatible with main backend structure)
        admin_user = {
            "email": admin_email,
            "password": admin_password,  # Plain text as used by main backend
            "first_name": "CRM",
            "last_name": "Administrator",
            "phone": "+1234567890",
            "provider": "email",
            "is_active": True,
            "onboarding_completed": True,
            "organization_name": "Csense AI",
            "organization_type": "technology",
            "address": "Admin Office",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Insert the admin user
        result = await users_collection.insert_one(admin_user)
        
        if result.inserted_id:
            print("🎉 Admin user created successfully!")
            print(f"📧 Email: {admin_email}")
            print(f"🔑 Password: {admin_password}")
            print(f"👤 Role: admin")
            print(f"🆔 User ID: {admin_user['_id']}")
        else:
            print("❌ Failed to create admin user")
            
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        sys.exit(1)
    finally:
        client.close()

async def create_test_customer_user():
    """Create a test customer user"""
    
    # Connect to MongoDB
    client = AsyncIOMotorClient(MONGODB_URL)
    db = client[DATABASE_NAME]
    users_collection = db.users
    
    try:
        # Customer user credentials
        customer_email = "customer@test.com"
        customer_password = "customer123"
        customer_full_name = "Test Customer"
        
        # Check if customer user already exists
        existing_user = await users_collection.find_one({"email": customer_email})
        
        if existing_user:
            print(f"✅ Customer user already exists with email: {customer_email}")
            return
        
        # Create customer user document (compatible with main backend structure)
        customer_user = {
            "email": customer_email,
            "password": customer_password,  # Plain text as used by main backend
            "first_name": "Test",
            "last_name": "Customer",
            "phone": "+1234567891",
            "provider": "email",
            "is_active": True,
            "onboarding_completed": True,
            "organization_name": "Test Company",
            "organization_type": "business",
            "address": "Test Address",
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        
        # Insert the customer user
        result = await users_collection.insert_one(customer_user)
        
        if result.inserted_id:
            print("🎉 Customer user created successfully!")
            print(f"📧 Email: {customer_email}")
            print(f"🔑 Password: {customer_password}")
            print(f"👤 Role: customer")
        else:
            print("❌ Failed to create customer user")
            
    except Exception as e:
        print(f"❌ Error creating customer user: {e}")
    finally:
        client.close()

async def main():
    print("🚀 Creating test users for Csense CRM...")
    print("=" * 50)
    
    await create_admin_user()
    print()
    await create_test_customer_user()
    
    print()
    print("=" * 50)
    print("✅ User creation completed!")
    print()
    print("🌐 You can now sign in at: http://localhost:3001")
    print("📚 API Documentation: http://localhost:8000/docs")

if __name__ == "__main__":
    asyncio.run(main())
