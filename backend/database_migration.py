#!/usr/bin/env python3
"""
Database Migration Script for Enhanced Subuser Management and Use Case Registry
Run this script to update existing collections and create new ones
"""

import pymongo
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('.env.production')

MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://csense_app:AnotherSecurePassword456%21%40%23@localhost:27017/csense_production_db?authSource=csense_production_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

def migrate_database():
    """Main migration function"""
    try:
        client = pymongo.MongoClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        
        print("🚀 Starting database migration...")
        
        # Step 1: Create new collections
        create_new_collections(db)
        
        # Step 2: Initialize default use cases
        initialize_default_usecases(db)
        
        # Step 3: Update existing collections
        update_existing_collections(db)
        
        # Step 4: Migrate existing camera assignments
        migrate_camera_assignments(db)
        
        print("✅ Database migration completed successfully!")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
    finally:
        client.close()

def create_new_collections(db):
    """Create new collections for enhanced functionality"""
    print("📦 Creating new collections...")
    
    # Create subuser_management collection
    if 'subuser_management' not in db.list_collection_names():
        db.create_collection('subuser_management')
        db.subuser_management.create_index([("parent_user_id", 1), ("subuser_email", 1)], unique=True)
        print("✅ Created subuser_management collection")
    
    # Create usecase_registry collection
    if 'usecase_registry' not in db.list_collection_names():
        db.create_collection('usecase_registry')
        db.usecase_registry.create_index("usecase_id", unique=True)
        print("✅ Created usecase_registry collection")
    
    # Create customer_usecase_assignments collection
    if 'customer_usecase_assignments' not in db.list_collection_names():
        db.create_collection('customer_usecase_assignments')
        db.customer_usecase_assignments.create_index([("user_id", 1), ("usecase_id", 1)], unique=True)
        print("✅ Created customer_usecase_assignments collection")

def initialize_default_usecases(db):
    """Initialize default use cases in the registry"""
    print("🎯 Initializing default use cases...")
    
    default_usecases = [
        {
            "usecase_id": "fire-detection",
            "name": "Fire & Smoke Detection",
            "description": "Detects fire and smoke in real-time",
            "is_default": True,
            "model_class": "FireDetectionModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "intrusion-detection",
            "name": "Intrusion Detection",
            "description": "Detects unauthorized persons during off-hours",
            "is_default": True,
            "model_class": "IntrusionModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "enhanced-loitering",
            "name": "Enhanced Loitering Detection",
            "description": "Advanced loitering detection with time-based rules",
            "is_default": True,
            "model_class": "EnhancedLoiteringModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "anpr",
            "name": "Automatic Number Plate Recognition",
            "description": "License plate detection and recognition",
            "is_default": True,
            "model_class": "ANPRModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "fall-detection",
            "name": "Fall Detection",
            "description": "Detects when a person falls down",
            "is_default": True,
            "model_class": "FallDetectionModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "restricted-area-ph",
            "name": "Restricted Area - Personal Hygiene",
            "description": "Monitors restricted areas for unauthorized access",
            "is_default": True,
            "model_class": "RestrictedAreaPHModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "parking-analysis",
            "name": "Parking Analysis",
            "description": "Monitors parking zones and violations",
            "is_default": True,
            "model_class": "ParkingAnalysisModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        },
        {
            "usecase_id": "crowd-detection",
            "name": "Crowd Detection",
            "description": "Detects crowd formation and density",
            "is_default": True,
            "model_class": "CrowdDetectionModel",
            "created_at": datetime.now(),
            "updated_at": datetime.now()
        }
    ]
    
    for usecase in default_usecases:
        db.usecase_registry.update_one(
            {"usecase_id": usecase["usecase_id"]},
            {"$set": usecase},
            upsert=True
        )
    
    print(f"✅ Initialized {len(default_usecases)} default use cases")

def update_existing_collections(db):
    """Update existing collections with new fields"""
    print("🔄 Updating existing collections...")
    
    # Update users collection - add new fields
    users_updated = db.users.update_many(
        {"subusers": {"$exists": False}},
        {"$set": {
            "subusers": [],
            "assigned_usecases": []
        }}
    )
    print(f"✅ Updated {users_updated.modified_count} user documents")
    
    # Update cameras collection - add new fields
    cameras_updated = db.cameras.update_many(
        {"subuser_access": {"$exists": False}},
        {"$set": {
            "subuser_access": []
        }}
    )
    print(f"✅ Updated {cameras_updated.modified_count} camera documents")

def migrate_camera_assignments(db):
    """Migrate existing camera use case assignments to new format"""
    print("📹 Migrating camera assignments...")
    
    # Get all cameras with assigned_usecase
    cameras = db.cameras.find({"assigned_usecase": {"$exists": True, "$ne": []}})
    
    migrated_count = 0
    for camera in cameras:
        user_id = camera.get('user_id')
        assigned_usecases = camera.get('assigned_usecase', [])
        
        if user_id and assigned_usecases:
            # Create customer_usecase_assignments for each assigned use case
            for usecase in assigned_usecases:
                db.customer_usecase_assignments.update_one(
                    {"user_id": user_id, "usecase_id": usecase},
                    {"$set": {
                        "user_id": user_id,
                        "usecase_id": usecase,
                        "assigned_by_crm": False,
                        "assigned_at": datetime.now(),
                        "is_active": True
                    }},
                    upsert=True
                )
            migrated_count += 1
    
    print(f"✅ Migrated {migrated_count} camera assignments")

def create_indexes(db):
    """Create necessary indexes for performance"""
    print("📊 Creating database indexes...")
    
    # Subuser management indexes
    db.subuser_management.create_index("parent_user_id")
    db.subuser_management.create_index("subuser_email")
    db.subuser_management.create_index("is_active")
    
    # Use case registry indexes
    db.usecase_registry.create_index("is_default")
    
    # Customer use case assignments indexes
    db.customer_usecase_assignments.create_index("user_id")
    db.customer_usecase_assignments.create_index("usecase_id")
    db.customer_usecase_assignments.create_index("is_active")
    
    print("✅ Created database indexes")

if __name__ == "__main__":
    migrate_database()