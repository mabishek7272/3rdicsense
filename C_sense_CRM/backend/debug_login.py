#!/usr/bin/env python3
"""
Debug login issues
"""
import asyncio
import sys
import os

# Add the app directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext

async def test_database_connection():
    """Test if we can connect to database and find users"""
    print("🔍 Testing database connection...")
    
    try:
        # Connect to MongoDB
        client = AsyncIOMotorClient("mongodb://localhost:27017")
        db = client["csense_crm"]
        
        # Test connection
        await client.admin.command('ping')
        print("✅ Database connection successful")
        
        # Check if users collection exists
        collections = await db.list_collection_names()
        print(f"📁 Available collections: {collections}")
        
        # Check for admin user
        admin_user = await db.users.find_one({"email": "admin@csense.ai"})
        if admin_user:
            print("✅ Admin user found in database")
            print(f"   Email: {admin_user.get('email')}")
            print(f"   Role: {admin_user.get('role')}")
            print(f"   ID: {admin_user.get('_id')}")
            
            # Test password verification
            pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
            
            stored_hash = admin_user.get('hashed_password')
            test_password = "admin123"
            
            if stored_hash:
                is_valid = pwd_context.verify(test_password, stored_hash)
                print(f"🔑 Password verification: {'✅ VALID' if is_valid else '❌ INVALID'}")
            else:
                print("❌ No hashed password found")
        else:
            print("❌ Admin user not found in database")
            
            # Let's see what users exist
            users_count = await db.users.count_documents({})
            print(f"👥 Total users in database: {users_count}")
            
            if users_count > 0:
                print("📋 Existing users:")
                async for user in db.users.find().limit(5):
                    print(f"   - {user.get('email')} ({user.get('role')})")
        
        client.close()
        
    except Exception as e:
        print(f"❌ Database error: {e}")

async def test_auth_functions():
    """Test the auth functions directly"""
    print("\n🧪 Testing auth functions...")
    
    try:
        # Import auth functions
        sys.path.insert(0, os.path.dirname(__file__))
        from app.routers.auth import get_user_by_email, authenticate_user
        from app.database import connect_to_mongo, close_mongo_connection
        
        # Connect to database
        await connect_to_mongo()
        
        # Test get_user_by_email
        print("🔍 Testing get_user_by_email...")
        user = await get_user_by_email("admin@csense.ai")
        if user:
            print(f"✅ User found: {user.email} ({user.role})")
        else:
            print("❌ User not found")
            
        # Test authenticate_user
        print("🔐 Testing authenticate_user...")
        auth_user = await authenticate_user("admin@csense.ai", "admin123")
        if auth_user:
            print(f"✅ Authentication successful: {auth_user.email}")
        else:
            print("❌ Authentication failed")
            
        await close_mongo_connection()
        
    except Exception as e:
        print(f"❌ Auth function error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    print("🚀 Debugging Csense CRM Login Issues...")
    print("=" * 50)
    
    asyncio.run(test_database_connection())
    asyncio.run(test_auth_functions())
    
    print("\n" + "=" * 50)
    print("✅ Debug completed!")
