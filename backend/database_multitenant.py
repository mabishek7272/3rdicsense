"""
Multi-tenant Database Layer
- Organization-level data isolation
- RTSP URL decryption utilities
- Secure password handling
"""
import os
from typing import Optional, List
from pymongo import MongoClient
from bson import ObjectId
from cryptography.fernet import Fernet
from datetime import datetime

# Configuration
MONGO_URL = "mongodb://csense_admin:CsenseSecure2024!@103.118.158.92:27017/csense_production_db?authSource=csense_production_db"
DB_NAME = "csense_production_db"
MASTER_KEY = "4XuuG2NevA6zbcL1t3_fUSjXIGtZItZSonosxekpjCE="

class MultiTenantDatabase:
    def __init__(self):
        self.client = MongoClient(MONGO_URL)
        self.db = self.client[DB_NAME]
        self.fernet = Fernet(MASTER_KEY)
    
    def decrypt_rtsp_url(self, encrypted_url: str) -> str:
        """Decrypt RTSP URL - USE ONLY ON-PREMISES"""
        try:
            return self.fernet.decrypt(encrypted_url.encode()).decode()
        except Exception as e:
            raise ValueError(f"Failed to decrypt RTSP URL: {e}")
    
    # User operations with organization filtering
    async def get_user_by_email(self, email: str, org_id: str = None):
        """Get user by email with optional org filtering"""
        query = {"email": email}
        if org_id:
            query["organization_id"] = ObjectId(org_id)
        return self.db.users.find_one(query)
    
    async def get_organization_users(self, org_id: str):
        """Get all users in organization"""
        return list(self.db.users.find({"organization_id": ObjectId(org_id)}))
    
    # Camera operations with organization filtering
    async def get_organization_cameras(self, org_id: str):
        """Get all cameras in organization"""
        return list(self.db.cameras.find({"organization_id": ObjectId(org_id)}))
    
    async def get_user_cameras(self, user_id: str, org_id: str):
        """Get cameras for specific user in organization"""
        return list(self.db.cameras.find({
            "user_id": ObjectId(user_id),
            "organization_id": ObjectId(org_id)
        }))
    
    async def get_camera_by_id(self, camera_id: str, org_id: str):
        """Get camera by ID with org verification"""
        return self.db.cameras.find_one({
            "_id": ObjectId(camera_id),
            "organization_id": ObjectId(org_id)
        })
    
    # Alert operations with organization filtering
    async def get_organization_alerts(self, org_id: str, limit: int = 50):
        """Get alerts for organization"""
        return list(self.db.user_alerts.find(
            {"organization_id": ObjectId(org_id)}
        ).sort("timestamp", -1).limit(limit))
    
    async def create_alert(self, alert_data: dict, org_id: str):
        """Create alert with organization context"""
        alert_data["organization_id"] = ObjectId(org_id)
        alert_data["created_at"] = datetime.utcnow()
        return self.db.user_alerts.insert_one(alert_data)
    
    # Permission operations
    async def get_user_permissions(self, user_id: str, org_id: str):
        """Get user permissions in organization"""
        return self.db.user_permissions.find_one({
            "user_id": user_id,
            "organization_id": ObjectId(org_id)
        })
    
    async def create_subuser(self, subuser_data: dict, org_id: str):
        """Create subuser in organization"""
        subuser_data["organization_id"] = ObjectId(org_id)
        subuser_data["account_type"] = "child"
        subuser_data["created_at"] = datetime.utcnow()
        return self.db.users.insert_one(subuser_data)
    
    # Organization operations
    async def get_organization(self, org_id: str):
        """Get organization by ID"""
        return self.db.organizations.find_one({"_id": ObjectId(org_id)})
    
    async def create_organization(self, org_data: dict):
        """Create new organization"""
        org_data["created_at"] = datetime.utcnow()
        return self.db.organizations.insert_one(org_data)

# Global instance
multitenant_db = MultiTenantDatabase()