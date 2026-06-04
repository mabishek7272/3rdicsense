"""
Use Case Registry Service
Manages dynamic use case assignments and registry
Frontend: Use case management components reference this file
"""

import pymongo
import os
from datetime import datetime
from typing import List, Dict, Optional
from bson import ObjectId
from dotenv import load_dotenv

load_dotenv('.env.production')

class UseCaseService:
    def __init__(self):
        self.mongo_url = os.getenv('MONGO_URL')
        self.db_name = os.getenv('DATABASE_NAME', 'csense_production_db')
    
    def get_db(self):
        client = pymongo.MongoClient(self.mongo_url)
        return client[self.db_name]
    
    def get_default_usecases(self) -> List[Dict]:
        """Get all default use cases available to everyone"""
        db = self.get_db()
        
        usecases = list(db.usecase_registry.find({"is_default": True}))
        
        # Convert ObjectId to string
        for usecase in usecases:
            usecase["_id"] = str(usecase["_id"])
        
        return usecases
    
    def get_user_available_usecases(self, user_id: str) -> List[Dict]:
        """Get all use cases available to a specific user (default + assigned)"""
        db = self.get_db()
        
        # Get default use cases
        default_usecases = self.get_default_usecases()
        
        # Get custom assigned use cases
        assignments = list(db.customer_usecase_assignments.find({
            "user_id": ObjectId(user_id),
            "is_active": True
        }))
        
        assigned_usecase_ids = [assignment["usecase_id"] for assignment in assignments]
        
        if assigned_usecase_ids:
            custom_usecases = list(db.usecase_registry.find({
                "usecase_id": {"$in": assigned_usecase_ids},
                "is_default": False
            }))
            
            # Convert ObjectId to string
            for usecase in custom_usecases:
                usecase["_id"] = str(usecase["_id"])
        else:
            custom_usecases = []
        
        return default_usecases + custom_usecases
    
    def assign_usecase_to_user(self, user_id: str, usecase_id: str, assigned_by_crm: bool = False) -> bool:
        """Assign a use case to a user"""
        db = self.get_db()
        
        assignment_doc = {
            "user_id": ObjectId(user_id),
            "usecase_id": usecase_id,
            "assigned_by_crm": assigned_by_crm,
            "assigned_at": datetime.now(),
            "is_active": True
        }
        
        result = db.customer_usecase_assignments.update_one(
            {"user_id": ObjectId(user_id), "usecase_id": usecase_id},
            {"$set": assignment_doc},
            upsert=True
        )
        
        # Update user's assigned_usecases list
        db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$addToSet": {"assigned_usecases": usecase_id}}
        )
        
        return True
    
    def create_custom_usecase(self, usecase_data: Dict) -> str:
        """Create a new custom use case"""
        db = self.get_db()
        
        usecase_doc = {
            "usecase_id": usecase_data["usecase_id"],
            "name": usecase_data["name"],
            "description": usecase_data["description"],
            "is_default": False,
            "model_class": usecase_data.get("model_class", "CustomModel"),
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
        
        result = db.usecase_registry.insert_one(usecase_doc)
        return str(result.inserted_id)
    
    def get_usecase_model_class(self, usecase_id: str) -> Optional[str]:
        """Get the model class for a specific use case"""
        db = self.get_db()
        
        usecase = db.usecase_registry.find_one({"usecase_id": usecase_id})
        return usecase.get("model_class") if usecase else None
    
    def validate_user_usecase_access(self, user_id: str, usecase_id: str) -> bool:
        """Check if user has access to a specific use case"""
        db = self.get_db()
        
        # Check if it's a default use case
        default_usecase = db.usecase_registry.find_one({
            "usecase_id": usecase_id,
            "is_default": True
        })
        
        if default_usecase:
            return True
        
        # Check if user has been assigned this use case
        assignment = db.customer_usecase_assignments.find_one({
            "user_id": ObjectId(user_id),
            "usecase_id": usecase_id,
            "is_active": True
        })
        
        return assignment is not None
    
    def get_user_usecase_assignments(self, user_id: str) -> List[Dict]:
        """Get all use case assignments for a user"""
        db = self.get_db()
        
        assignments = list(db.customer_usecase_assignments.find({
            "user_id": ObjectId(user_id),
            "is_active": True
        }))
        
        # Convert ObjectId to string
        for assignment in assignments:
            assignment["_id"] = str(assignment["_id"])
            assignment["user_id"] = str(assignment["user_id"])
        
        return assignments
    
    def revoke_usecase_assignment(self, user_id: str, usecase_id: str) -> bool:
        """Revoke a use case assignment from a user"""
        db = self.get_db()
        
        result = db.customer_usecase_assignments.update_one(
            {"user_id": ObjectId(user_id), "usecase_id": usecase_id},
            {"$set": {"is_active": False, "revoked_at": datetime.now()}}
        )
        
        # Remove from user's assigned_usecases list
        db.users.update_one(
            {"_id": ObjectId(user_id)},
            {"$pull": {"assigned_usecases": usecase_id}}
        )
        
        return result.modified_count > 0
    
    def get_all_usecases(self) -> List[Dict]:
        """Get all use cases in the registry"""
        db = self.get_db()
        
        usecases = list(db.usecase_registry.find({}))
        
        # Convert ObjectId to string
        for usecase in usecases:
            usecase["_id"] = str(usecase["_id"])
        
        return usecases

# Global instance
usecase_service = UseCaseService()