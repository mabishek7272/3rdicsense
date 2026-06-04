#!/usr/bin/env python3
"""
Fix user roles and clean up admin account
"""
import pymongo
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv('.env.production')
MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://csense_app:AnotherSecurePassword456%21%40%23@localhost:27017/csense_production_db?authSource=csense_production_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

def fix_user_roles():
    try:
        # Connect to MongoDB
        client = pymongo.MongoClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        
        print("🔧 Fixing user roles...")
        
        # 1. Set customer role for regular users
        result1 = db.users.update_one(
            {"email": "ak@airivu.ai"}, 
            {"$set": {"role": "customer"}}
        )
        print(f"✅ Updated ak@airivu.ai role: {result1.modified_count} document(s)")
        
        result2 = db.users.update_one(
            {"email": "abelamm57@bigpond.com"}, 
            {"$set": {"role": "customer"}}
        )
        print(f"✅ Updated abelamm57@bigpond.com role: {result2.modified_count} document(s)")
        
        # 2. Clean up admin account - remove subscription fields
        result3 = db.users.update_one(
            {"email": "admin@csense.ai"}, 
            {"$unset": {
                "reseller_id": "",
                "subscription_plan": "",
                "subscription_status": "",
                "trial_end_date": "",
                "plan_limits": ""
            }}
        )
        print(f"✅ Cleaned admin account: {result3.modified_count} document(s)")
        
        # 3. Verify changes
        print("\n📋 Current user roles:")
        users = db.users.find({}, {"email": 1, "role": 1, "subscription_status": 1})
        for user in users:
            role = user.get('role', 'NO ROLE')
            status = user.get('subscription_status', 'NO STATUS')
            print(f"  {user['email']} → role: {role}, status: {status}")
        
        client.close()
        print("\n🎉 User roles fixed successfully!")
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    fix_user_roles()