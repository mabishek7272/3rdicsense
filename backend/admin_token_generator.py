#!/usr/bin/env python3
"""
Simple admin script to generate device tokens for edge device registration
"""

import asyncio
import sys
from datetime import datetime, timedelta
import secrets
from mongodb_connection import async_db

async def generate_device_token(device_name="Edge Device", location="", admin_user_id="admin"):
    """Generate a device token for edge device registration"""
    try:
        # Generate unique token
        token = secrets.token_urlsafe(32)
        
        # Store token in database with expiry (24 hours)
        token_data = {
            "token": token,
            "device_name": device_name,
            "location": location,
            "created_by": admin_user_id,
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + timedelta(hours=24),
            "used": False
        }
        
        result = await async_db.device_tokens.insert_one(token_data)
        
        print(f"✅ Device token generated successfully!")
        print(f"📱 Device Name: {device_name}")
        print(f"📍 Location: {location}")
        print(f"🔑 Token: {token}")
        print(f"⏰ Expires: {token_data['expires_at']}")
        print(f"💾 Database ID: {result.inserted_id}")
        
        return token
        
    except Exception as e:
        print(f"❌ Error generating token: {e}")
        return None

async def list_tokens():
    """List all active device tokens"""
    try:
        tokens = await async_db.device_tokens.find({
            "used": False,
            "expires_at": {"$gt": datetime.utcnow()}
        }).to_list(length=None)
        
        if not tokens:
            print("📭 No active tokens found")
            return
        
        print(f"📋 Found {len(tokens)} active tokens:")
        for token in tokens:
            print(f"  🔑 {token['token'][:20]}... | {token['device_name']} | {token['location']} | Expires: {token['expires_at']}")
            
    except Exception as e:
        print(f"❌ Error listing tokens: {e}")

async def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python admin_token_generator.py generate [device_name] [location]")
        print("  python admin_token_generator.py list")
        print("")
        print("Examples:")
        print("  python admin_token_generator.py generate \"Office Edge Device\" \"Main Office\"")
        print("  python admin_token_generator.py generate")
        print("  python admin_token_generator.py list")
        return
    
    command = sys.argv[1].lower()
    
    if command == "generate":
        device_name = sys.argv[2] if len(sys.argv) > 2 else "Edge Device"
        location = sys.argv[3] if len(sys.argv) > 3 else ""
        await generate_device_token(device_name, location)
    
    elif command == "list":
        await list_tokens()
    
    else:
        print(f"❌ Unknown command: {command}")
        print("Available commands: generate, list")

if __name__ == "__main__":
    asyncio.run(main())