"""
Subuser Management Service
Handles all subuser-related operations with granular access control
Frontend: Subuser management components reference this file
"""

import pymongo
import os
from datetime import datetime
from typing import List, Dict, Optional
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv('.env.production')

class SubuserService:
    def __init__(self):
        self.mongo_url = os.getenv('MONGO_URL')
        self.db_name = os.getenv('DATABASE_NAME', 'csense_production_db')
    
    def get_db(self):
        client = pymongo.MongoClient(self.mongo_url)
        return client[self.db_name]
    
    def create_subuser(self, parent_user_id: str, subuser_data: Dict) -> Dict:
        """Create a new subuser with specified access type"""
        db = self.get_db()
        
        subuser_doc = {
            "parent_user_id": ObjectId(parent_user_id),
            "subuser_email": subuser_data["email"],
            "subuser_name": subuser_data["name"],
            "access_type": subuser_data["access_type"],  # camera_based, location_based, usecase_based
            "permissions": {
                "camera_ids": [ObjectId(cid) for cid in subuser_data.get("camera_ids", [])],
                "locations": subuser_data.get("locations", []),
                "usecase_ids": subuser_data.get("usecase_ids", [])
            },
            "is_active": True,
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        result = db.subuser_management.insert_one(subuser_doc)
        
        # Update parent user's subusers list
        db.users.update_one(
            {"_id": ObjectId(parent_user_id)},
            {"$push": {"subusers": result.inserted_id}}
        )
        
        return {"subuser_id": str(result.inserted_id), "success": True}
    
    def get_subuser_permissions(self, subuser_email: str) -> Optional[Dict]:
        """Get permissions for a specific subuser"""
        db = self.get_db()
        
        subuser = db.subuser_management.find_one(
            {"subuser_email": subuser_email, "is_active": True}
        )
        
        if not subuser:
            return None
        
        return {
            "access_type": subuser["access_type"],
            "permissions": subuser["permissions"],
            "parent_user_id": str(subuser["parent_user_id"])
        }
    
    def validate_camera_access(self, subuser_email: str, camera_id: str) -> bool:
        """Check if subuser has access to specific camera"""
        permissions = self.get_subuser_permissions(subuser_email)
        if not permissions:
            return False
        
        access_type = permissions["access_type"]
        
        if access_type == "camera_based":
            return ObjectId(camera_id) in permissions["permissions"]["camera_ids"]
        elif access_type == "location_based":
            # Check if camera location matches subuser's allowed locations
            db = self.get_db()
            camera = db.cameras.find_one({"_id": ObjectId(camera_id)})
            if camera:
                return camera.get("location") in permissions["permissions"]["locations"]
        elif access_type == "usecase_based":
            # Check if camera's use cases match subuser's allowed use cases
            db = self.get_db()
            camera = db.cameras.find_one({"_id": ObjectId(camera_id)})
            if camera:
                camera_usecases = set(camera.get("assigned_usecase", []))
                allowed_usecases = set(permissions["permissions"]["usecase_ids"])
                return bool(camera_usecases.intersection(allowed_usecases))
        
        return False
    
    def get_accessible_cameras(self, subuser_email: str) -> List[Dict]:
        """Get all cameras accessible to a subuser"""
        permissions = self.get_subuser_permissions(subuser_email)
        if not permissions:
            return []
        
        db = self.get_db()
        access_type = permissions["access_type"]
        
        if access_type == "camera_based":
            camera_ids = permissions["permissions"]["camera_ids"]
            cameras = list(db.cameras.find({"_id": {"$in": camera_ids}}))
        elif access_type == "location_based":
            locations = permissions["permissions"]["locations"]
            cameras = list(db.cameras.find({"location": {"$in": locations}}))
        elif access_type == "usecase_based":
            usecase_ids = permissions["permissions"]["usecase_ids"]
            cameras = list(db.cameras.find({"assigned_usecase": {"$in": usecase_ids}}))
        else:
            cameras = []
        
        # Convert ObjectId to string for JSON serialization
        for camera in cameras:
            camera["_id"] = str(camera["_id"])
            camera["user_id"] = str(camera["user_id"])
        
        return cameras
    
    def update_subuser_permissions(self, subuser_id: str, permissions: Dict) -> bool:
        """Update subuser permissions"""
        db = self.get_db()
        
        update_data = {
            "permissions": permissions,
            "updated_at": datetime.now()
        }
        
        result = db.subuser_management.update_one(
            {"_id": ObjectId(subuser_id)},
            {"$set": update_data}
        )
        
        return result.modified_count > 0
    
    def get_parent_subusers(self, parent_user_id: str) -> List[Dict]:
        """Get all subusers for a parent user"""
        db = self.get_db()
        
        subusers = list(db.subuser_management.find(
            {"parent_user_id": ObjectId(parent_user_id)}
        ))
        
        # Convert ObjectId to string
        for subuser in subusers:
            subuser["_id"] = str(subuser["_id"])
            subuser["parent_user_id"] = str(subuser["parent_user_id"])
            # Convert camera_ids in permissions
            if "camera_ids" in subuser["permissions"]:
                subuser["permissions"]["camera_ids"] = [
                    str(cid) for cid in subuser["permissions"]["camera_ids"]
                ]
        
        return subusers
    
    def deactivate_subuser(self, subuser_id: str) -> bool:
        """Deactivate a subuser"""
        db = self.get_db()
        
        result = db.subuser_management.update_one(
            {"_id": ObjectId(subuser_id)},
            {"$set": {"is_active": False, "updated_at": datetime.now()}}
        )
        
        return result.modified_count > 0

# Global instance
subuser_service = SubuserService()