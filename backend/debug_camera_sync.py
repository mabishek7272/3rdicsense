#!/usr/bin/env python3
"""
Debug script to check camera sync issue
"""
import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from mongodb_connection import async_db
from bson import ObjectId

async def debug_camera_sync():
    print("🔍 Debugging camera sync issue...")
    
    # Check users
    print("\n👥 Users:")
    users_cursor = async_db.users.find({}).limit(3)
    async for user in users_cursor:
        print(f"  Email: {user.get('email', 'unknown')}")
        print(f"  _id: {user.get('_id')}")
        print(f"  organization_id: {user.get('organization_id')}")
        print(f"  org_id: {user.get('org_id')}")
        print(f"  organizationId: {user.get('organizationId')}")
        print("  ---")
    
    # Check approved devices
    print("\n📱 Approved Devices:")
    devices_cursor = async_db.approved_devices.find({}).limit(3)
    async for device in devices_cursor:
        print(f"  Device ID: {device.get('device_id')}")
        print(f"  org_id: {device.get('org_id')}")
        print(f"  status: {device.get('status')}")
        print("  ---")
    
    # Check cameras
    print("\n📹 Cameras:")
    cameras_cursor = async_db.cameras.find({}).limit(5)
    async for camera in cameras_cursor:
        print(f"  Name: {camera.get('name', 'unknown')}")
        print(f"  _id: {camera.get('_id')}")
        print(f"  user_id: {camera.get('user_id')}")
        print(f"  device_id: {camera.get('device_id')}")
        print(f"  edge_camera_id: {camera.get('edge_camera_id')}")
        print(f"  source: {camera.get('source')}")
        print("  ---")
    
    # Check for edge cameras specifically
    print("\n🔍 Edge Cameras:")
    edge_cameras_cursor = async_db.cameras.find({"source": "edge_device"})
    edge_camera_count = 0
    async for camera in edge_cameras_cursor:
        edge_camera_count += 1
        print(f"  Edge Camera {edge_camera_count}:")
        print(f"    Name: {camera.get('name', 'unknown')}")
        print(f"    _id: {camera.get('_id')}")
        print(f"    user_id: {camera.get('user_id')}")
        print(f"    device_id: {camera.get('device_id')}")
        print(f"    edge_camera_id: {camera.get('edge_camera_id')}")
        print(f"    is_active: {camera.get('is_active')}")
        print("    ---")
    
    if edge_camera_count == 0:
        print("  No edge cameras found!")
    
    print(f"\n📊 Total edge cameras: {edge_camera_count}")

if __name__ == "__main__":
    asyncio.run(debug_camera_sync())