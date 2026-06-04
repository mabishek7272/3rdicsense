#!/usr/bin/env python3
"""
Populate Default Use Cases Script
Run this to fix the missing use cases in usecase_registry collection
"""

import pymongo
import os
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv('.env.production')

MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://csense_app:AnotherSecurePassword456%21%40%23@localhost:27017/csense_production_db?authSource=csense_production_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

def populate_custom_usecases():
    """Populate custom (non-default) use cases that are implemented"""
    try:
        client = pymongo.MongoClient(MONGODB_URL)
        db = client[DATABASE_NAME]
        
        print("🎯 Populating custom use cases...")
        
        # Custom use cases that are implemented but not default
        custom_usecases = [
            {
                "usecase_id": "worker_time_tracking",
                "name": "Worker Time Tracking",
                "description": "Track worker entry/exit times using license plate recognition",
                "is_default": False,
                "model_class": "WorkerTimeModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "crowd_detection",
                "name": "Crowd Detection",
                "description": "Monitors crowd density and detects overcrowding situations",
                "is_default": False,
                "model_class": "CrowdDetectionModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "restricted_area_ph",
                "name": "Restricted Area - PH",
                "description": "Advanced restricted area detection with polygon zones",
                "is_default": False,
                "model_class": "RestrictedAreaPHModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "parking_analysis",
                "name": "Parking Management",
                "description": "Monitor parking zones and detect violations with zone-based analysis",
                "is_default": False,
                "model_class": "ParkingAnalysisModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "theft_detection",
                "name": "Theft Detection",
                "description": "Behavior analysis for suspicious activities in store rooms",
                "is_default": False,
                "model_class": "TheftDetectionModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "enhanced_loitering",
                "name": "Enhanced Loitering Detection",
                "description": "Improved person idle detection with advanced tracking",
                "is_default": False,
                "model_class": "EnhancedLoiteringDetectionModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "zone_intrusion_detection",
                "name": "Zone-Based Intrusion Detection",
                "description": "Detect people entering specific protected zones during after-hours",
                "is_default": False,
                "model_class": "IntrusionDetectionModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "barista_analytics",
                "name": "Barista Analytics",
                "description": "Headcount and time-spent tracking for retail/F&B environments using advanced tracking",
                "is_default": False,
                "model_class": "AdvancedAnalyticsModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "atm_face_cover",
                "name": "ATM Face Cover Detection",
                "description": "Detect individuals wearing face covers (masks, helmets, etc.) near ATM kiosks",
                "is_default": False,
                "model_class": "AdvancedAnalyticsModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "ppe_hairnet_gloves",
                "name": "PPE Detection (Hairnet/Gloves)",
                "description": "Ensure workplace safety by detecting required personal protective equipment",
                "is_default": False,
                "model_class": "AdvancedAnalyticsModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "advanced_face_recognition",
                "name": "Advanced Face Recognition",
                "description": "InsightFace powered high-accuracy facial recognition and tracking",
                "is_default": False,
                "model_class": "AdvancedAnalyticsModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            },
            {
                "usecase_id": "harassment_detection",
                "name": "Women Harassment Detection",
                "description": "Keras CNN-LSTM spatio-temporal detection of harassment behaviors",
                "is_default": False,
                "model_class": "AdvancedAnalyticsModel",
                "created_at": datetime.now(),
                "updated_at": datetime.now()
            }
        ]
        
        inserted_count = 0
        updated_count = 0
        
        for usecase in custom_usecases:
            result = db.usecase_registry.update_one(
                {"usecase_id": usecase["usecase_id"]},
                {"$set": usecase},
                upsert=True
            )
            
            if result.upserted_id:
                inserted_count += 1
                print(f"✅ Inserted: {usecase['name']}")
            elif result.modified_count > 0:
                updated_count += 1
                print(f"🔄 Updated: {usecase['name']}")
            else:
                print(f"⏭️ Exists: {usecase['name']}")
        
        print(f"\n📊 Summary:")
        print(f"   • Inserted: {inserted_count} new use cases")
        print(f"   • Updated: {updated_count} existing use cases")
        print(f"   • Total: {len(custom_usecases)} use cases processed")
        
        # Verify the data
        total_usecases = db.usecase_registry.count_documents({})
        default_usecases_count = db.usecase_registry.count_documents({"is_default": True})
        
        print(f"\n🔍 Verification:")
        print(f"   • Total use cases in registry: {total_usecases}")
        print(f"   • Default use cases: {default_usecases_count}")
        
        print("✅ Custom use cases populated successfully!")
        
    except Exception as e:
        print(f"❌ Failed to populate use cases: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    populate_custom_usecases()