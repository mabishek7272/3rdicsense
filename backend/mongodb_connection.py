from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv
import asyncio

load_dotenv('.env.production')

# MongoDB Configuration - Use environment variables
MONGO_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_db')
DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')

# Sync MongoDB client
mongo_client = MongoClient(MONGO_URL)
db = mongo_client[DATABASE_NAME]

# Async MongoDB client for FastAPI - will be initialized in startup event
async_client = None
async_db = None

# Collections
users_collection = db.users
cameras_collection = db.cameras
alerts_collection = db.alerts
agents_collection = db.agents
pair_codes_collection = db.pair_codes
streams_collection = db.detection_streams
agent_cameras_collection = db.agent_cameras  # NEW: For agent camera storage
devices_collection = db.devices  # NEW: For DVR/NVR devices
device_cameras_collection = db.device_cameras  # NEW: For device cameras
notifications_collection = db.notifications  # NEW: For notifications/histories
user_alerts_collection = db.user_alerts  # NEW: For user-grouped alerts
user_login_logs_collection = db.user_login_logs  # NEW: For user login logging

# Async collections - will be initialized in startup event
async_users = None
async_cameras = None
async_alerts = None
async_agents = None
async_pair_codes = None
async_streams = None
async_agent_cameras = None
async_devices = None
async_device_cameras = None
async_notifications = None
async_user_alerts = None
async_user_login_logs = None

# Connection status flag
_connection_initialized = False

def get_async_collections():
    """Get async collections with proper connection check"""
    # Check if collections are properly initialized
    if async_db is None:
        print("⚠️ Database not initialized - async_db is None")
        return {
            'async_db': None,
            'async_users': None,
            'async_cameras': None,
            'async_alerts': None,
            'async_agents': None,
            'async_pair_codes': None,
            'async_streams': None,
            'async_agent_cameras': None,
            'async_devices': None,
            'async_device_cameras': None,
            'async_notifications': None,
            'async_user_alerts': None,
            'async_user_login_logs': None
        }
    
    return {
        'async_db': async_db,
        'async_users': async_users,
        'async_cameras': async_cameras,
        'async_alerts': async_alerts,
        'async_agents': async_agents,
        'async_pair_codes': async_pair_codes,
        'async_streams': async_streams,
        'async_agent_cameras': async_agent_cameras,
        'async_devices': async_devices,
        'async_device_cameras': async_device_cameras,
        'async_notifications': async_notifications,
        'async_user_alerts': async_user_alerts,
        'async_user_login_logs': async_user_login_logs
    }

def initialize_async_client():
    """Initialize async MongoDB client and collections"""
    global async_client, async_db, async_users, async_cameras, async_alerts, async_agents
    global async_pair_codes, async_streams, async_agent_cameras, async_devices
    global async_device_cameras, async_notifications, async_user_alerts, async_user_login_logs
    
    try:
        async_client = AsyncIOMotorClient(MONGO_URL)
        async_db = async_client[DATABASE_NAME]
        
        # Initialize collections
        async_users = async_db.users
        async_cameras = async_db.cameras
        async_alerts = async_db.alerts
        async_agents = async_db.agents
        async_pair_codes = async_db.pair_codes
        async_streams = async_db.detection_streams
        async_agent_cameras = async_db.agent_cameras
        async_devices = async_db.devices
        async_device_cameras = async_db.device_cameras
        async_notifications = async_db.notifications
        async_user_alerts = async_db.user_alerts
        async_user_login_logs = async_db.user_login_logs
        
        print(f"✅ Async MongoDB client initialized successfully")
        print(f"✅ Database: {DATABASE_NAME}")
        print(f"✅ Collections initialized: users, cameras, alerts, etc.")
        
    except Exception as e:
        print(f"❌ Failed to initialize async MongoDB client: {e}")
        raise e

async def test_async_connection():
    """Test async MongoDB connection - should be called from async context"""
    try:
        if async_users is None:
            print("❌ MongoDB collections not initialized")
            return False
        
        count = await async_users.count_documents({})
        print(f"✅ MongoDB connection test successful: {count} users found")
        return True
    except Exception as test_error:
        print(f"❌ MongoDB connection test failed: {test_error}")
        return False