"""
Enhanced API endpoints for improved user flow and agent automation
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from typing import List, Optional
import asyncio
from datetime import datetime, timedelta
import json

from mongodb_auth import get_current_active_user
from email_camera_storage import get_user_cameras, save_user_camera, get_camera_stats

router = APIRouter()

@router.get("/api/agents/discovery")
async def discover_cameras_endpoint(
    network_range: str = "192.168.1.0/24",
    current_user: dict = Depends(get_current_active_user)
):
    """Enhanced camera discovery endpoint with automatic detection"""
    try:
        from enhanced_camera_discovery import EnhancedCameraDiscovery
        
        discovery = EnhancedCameraDiscovery()
        discovered_cameras = await discovery.discover_network_cameras(network_range)
        
        # Auto-test discovered cameras
        tested_cameras = []
        for camera in discovered_cameras:
            test_result = await discovery.test_camera_connection(camera)
            camera['connection_status'] = 'online' if test_result else 'offline'
            camera['requires_auth'] = await discovery.detect_auth_requirement(camera)
            tested_cameras.append(camera)
        
        return {
            "discovered_cameras": tested_cameras,
            "total_found": len(tested_cameras),
            "network_range": network_range,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Discovery failed: {str(e)}")

@router.post("/api/agents/auto-setup")
async def auto_setup_cameras(
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_active_user)
):
    """Automatic camera setup after discovery - only asks for credentials"""
    try:
        # Get discovered cameras for user
        user_email = current_user["email"]
        
        # Run discovery
        from enhanced_camera_discovery import EnhancedCameraDiscovery
        discovery = EnhancedCameraDiscovery()
        
        # Discover on common networks
        networks = ["192.168.1.0/24", "192.168.0.0/24", "10.0.0.0/24"]
        all_cameras = []
        
        for network in networks:
            try:
                cameras = await discovery.discover_network_cameras(network)
                all_cameras.extend(cameras)
            except:
                continue
        
        # Auto-configure cameras that don't need auth
        auto_configured = []
        needs_auth = []
        
        for camera in all_cameras:
            if not camera.get('requires_auth', True):
                # Auto-configure camera
                camera_data = {
                    "camera_id": f"auto_{camera['ip']}_{camera['port']}",
                    "ip_address": camera['ip'],
                    "port": camera['port'],
                    "brand": camera.get('brand', 'Auto-detected'),
                    "model": camera.get('model', 'IP Camera'),
                    "rtsp_url": camera.get('rtsp_url', f"rtsp://{camera['ip']}:{camera['port']}/stream1"),
                    "username": "",
                    "password": "",
                    "status": "active"
                }
                
                save_user_camera(user_email, camera_data)
                auto_configured.append(camera_data)
            else:
                needs_auth.append(camera)
        
        return {
            "auto_configured": auto_configured,
            "needs_credentials": needs_auth,
            "total_discovered": len(all_cameras),
            "message": f"Auto-configured {len(auto_configured)} cameras. {len(needs_auth)} cameras need credentials."
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Auto-setup failed: {str(e)}")

@router.post("/api/agents/configure-camera")
async def configure_camera_with_credentials(
    camera_data: dict,
    current_user: dict = Depends(get_current_active_user)
):
    """Configure camera with user-provided credentials"""
    try:
        user_email = current_user["email"]
        
        # Test camera with provided credentials
        from enhanced_camera_discovery import EnhancedCameraDiscovery
        discovery = EnhancedCameraDiscovery()
        
        test_camera = {
            "ip": camera_data["ip_address"],
            "port": camera_data["port"],
            "username": camera_data.get("username", ""),
            "password": camera_data.get("password", ""),
            "rtsp_pattern": camera_data.get("rtsp_pattern", "/stream1")
        }
        
        connection_test = await discovery.test_camera_connection(test_camera)
        
        if connection_test:
            # Save camera configuration
            camera_config = {
                "camera_id": camera_data["camera_id"],
                "ip_address": camera_data["ip_address"],
                "port": camera_data["port"],
                "brand": camera_data.get("brand", "IP Camera"),
                "model": camera_data.get("model", "Network Camera"),
                "rtsp_url": f"rtsp://{camera_data['username']}:{camera_data['password']}@{camera_data['ip_address']}:{camera_data['port']}{camera_data.get('rtsp_pattern', '/stream1')}",
                "username": camera_data.get("username", ""),
                "password": camera_data.get("password", ""),
                "status": "active"
            }
            
            save_user_camera(user_email, camera_config)
            
            return {
                "success": True,
                "message": "Camera configured successfully",
                "camera": camera_config
            }
        else:
            return {
                "success": False,
                "message": "Failed to connect with provided credentials",
                "error": "connection_failed"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Configuration failed: {str(e)}")

@router.post("/api/agents/test-camera")
async def test_camera_connection(
    camera_data: dict,
    current_user: dict = Depends(get_current_active_user)
):
    """Test camera connection without saving"""
    try:
        from enhanced_camera_discovery import EnhancedCameraDiscovery
        discovery = EnhancedCameraDiscovery()
        
        test_result = await discovery.test_camera_connection(camera_data)
        
        return {
            "success": test_result,
            "message": "Connection successful" if test_result else "Connection failed",
            "camera_ip": camera_data.get("ip"),
            "camera_port": camera_data.get("port")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Test failed: {str(e)}")

@router.get("/api/agents/streaming-status")
async def get_streaming_status(current_user: dict = Depends(get_current_active_user)):
    """Get current streaming status for user's cameras"""
    try:
        user_email = current_user["email"]
        cameras = get_user_cameras(user_email)
        
        streaming_cameras = []
        for camera in cameras:
            # Check if camera is actively streaming
            streaming_status = {
                "camera_id": camera.camera_id,
                "name": f"{camera.brand} {camera.model}",
                "ip_address": camera.ip_address,
                "status": camera.status,
                "streaming": camera.status == "active",
                "last_frame": camera.last_seen
            }
            streaming_cameras.append(streaming_status)
        
        return {
            "cameras": streaming_cameras,
            "total_cameras": len(streaming_cameras),
            "active_streams": len([c for c in streaming_cameras if c["streaming"]]),
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get streaming status: {str(e)}")

@router.post("/api/agents/activate-streaming")
async def activate_streaming(
    camera_ids: List[str],
    current_user: dict = Depends(get_current_active_user)
):
    """Activate streaming for specific cameras"""
    try:
        user_email = current_user["email"]
        
        activated_cameras = []
        failed_cameras = []
        
        for camera_id in camera_ids:
            try:
                # Activate streaming for camera
                # This would integrate with your streaming service
                activated_cameras.append(camera_id)
            except Exception as e:
                failed_cameras.append({"camera_id": camera_id, "error": str(e)})
        
        return {
            "activated": activated_cameras,
            "failed": failed_cameras,
            "total_requested": len(camera_ids),
            "success_count": len(activated_cameras)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Streaming activation failed: {str(e)}")

@router.get("/api/alerts/cached")
async def get_cached_alerts(
    limit: int = 50,
    current_user: dict = Depends(get_current_active_user)
):
    """Get cached alerts for improved loading performance"""
    try:
        # This would integrate with your alert storage system
        # For now, return a placeholder response
        return {
            "alerts": [],
            "cached": True,
            "limit": limit,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get cached alerts: {str(e)}")

@router.post("/api/alerts/mark-notified")
async def mark_alert_notified(
    alert_id: str,
    current_user: dict = Depends(get_current_active_user)
):
    """Mark alert as notified and add to alerts page dynamically"""
    try:
        # Update alert status
        # This would integrate with your alert system
        
        return {
            "success": True,
            "alert_id": alert_id,
            "status": "notified",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to mark alert: {str(e)}")