#!/usr/bin/env python3
"""
Check available cameras in the database
"""

import asyncio
import sys
import os

# Add the backend directory to the path
sys.path.append(os.path.dirname(__file__))

async def check_cameras():
    """Check what cameras are available"""
    try:
        # Import database module
        from database import mongo_db
        
        print("🔍 Checking available cameras...")
        
        # Get all cameras
        cameras = await mongo_db.get_all_cameras()
        
        if not cameras:
            print("❌ No cameras found in database")
            return
        
        print(f"✅ Found {len(cameras)} cameras:")
        print("-" * 50)
        
        for camera in cameras:
            camera_id = camera.get('_id', 'Unknown')
            name = camera.get('name', 'Unnamed')
            source = camera.get('source', 'Unknown')
            status = camera.get('status', 'Unknown')
            rtsp_url = camera.get('rtsp_url', 'None')
            device_id = camera.get('device_id', 'None')
            
            print(f"📹 Camera ID: {camera_id}")
            print(f"   Name: {name}")
            print(f"   Source: {source}")
            print(f"   Status: {status}")
            print(f"   Device ID: {device_id}")
            print(f"   RTSP: {'Yes' if rtsp_url and rtsp_url != 'None' else 'No'}")
            print()
        
        # Check for camera 2801 specifically
        camera_2801 = await mongo_db.get_camera_by_id("2801")
        if camera_2801:
            print("🎯 Camera 2801 details:")
            print(f"   Source: {camera_2801.get('source')}")
            print(f"   Device ID: {camera_2801.get('device_id')}")
            print(f"   RTSP URL: {camera_2801.get('rtsp_url')}")
            print(f"   Status: {camera_2801.get('status')}")
        else:
            print("❌ Camera 2801 not found in database!")
            
    except Exception as e:
        print(f"❌ Error checking cameras: {e}")

if __name__ == "__main__":
    asyncio.run(check_cameras())