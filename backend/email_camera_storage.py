"""
Email-based camera storage system for agent consistency
Replaces agent-based storage with user email-based storage
"""
import re
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass

@dataclass
class CameraInfo:
    camera_id: str
    ip_address: str
    rtsp_url: str
    port: int
    brand: str
    model: str
    resolution: Optional[str]
    status: str
    last_seen: str

# Global storage: user_email -> {camera_id -> CameraInfo}
user_cameras: Dict[str, Dict[str, CameraInfo]] = {}

def extract_camera_info(camera_id: str) -> tuple:
    """
    Extract IP address and RTSP URL from camera_id format:
    cam_192_168_0_139_8080__h264_ulaw.sdp -> 192.168.0.139, rtsp://192.168.0.139:8080/h264_ulaw.sdp
    """
    try:
        print(f"Extracting camera info from: {camera_id}")
        
        # Handle different camera ID formats
        if camera_id.startswith('cam_'):
            # Remove 'cam_' prefix
            clean_id = camera_id.replace('cam_', '')
            
            # Split by double underscore to separate IP/port from path
            parts = clean_id.split('__')
            if len(parts) == 2:
                ip_port_part, path_part = parts
                
                # Extract IP and port
                ip_parts = ip_port_part.split('_')
                if len(ip_parts) >= 4:
                    # Reconstruct IP address
                    ip_address = '.'.join(ip_parts[:4])
                    
                    # Extract port if present
                    port = 554  # default RTSP port
                    if len(ip_parts) > 4:
                        try:
                            port = int(ip_parts[4])
                        except ValueError:
                            port = 554
                    
                    # Construct RTSP URL
                    rtsp_url = f"rtsp://{ip_address}:{port}/{path_part}"
                    
                    print(f"Extracted: IP={ip_address}, Port={port}, RTSP={rtsp_url}")
                    return ip_address, rtsp_url, port
        
        # Fallback: try to extract IP from any format
        ip_pattern = r'(\d{1,3}_\d{1,3}_\d{1,3}_\d{1,3})'
        match = re.search(ip_pattern, camera_id)
        if match:
            ip_address = match.group(1).replace('_', '.')
            port = 554
            
            # Try to extract port
            port_pattern = r'_(\d{4,5})_'
            port_match = re.search(port_pattern, camera_id)
            if port_match:
                try:
                    port = int(port_match.group(1))
                except ValueError:
                    port = 554
            
            # Construct basic RTSP URL
            rtsp_url = f"rtsp://{ip_address}:{port}/stream1"
            
            print(f"Fallback extracted: IP={ip_address}, Port={port}, RTSP={rtsp_url}")
            return ip_address, rtsp_url, port
        
        print(f"Could not extract camera info from {camera_id}")
        return None, None, None
        
    except Exception as e:
        print(f"Error extracting camera info from {camera_id}: {e}")
        return None, None, None

def store_user_camera(user_email: str, camera_id: str, brand: str = "RTSP Camera", 
                     model: str = "RTSP Camera Main", resolution: str = None, 
                     ip_address: str = None, rtsp_url: str = None) -> bool:
    """Store camera information for a user with support for DDNS RTSP URLs"""
    try:
        # If rtsp_url is provided directly (for DDNS URLs), use it
        if rtsp_url and ip_address:
            print(f"💾 Storing camera with provided DDNS RTSP URL: {rtsp_url}")
            extracted_ip = ip_address
            extracted_rtsp = rtsp_url
            extracted_port = 554
            
            # Extract port from RTSP URL if present
            if ':554/' in rtsp_url:
                extracted_port = 554
            elif ':8554/' in rtsp_url:
                extracted_port = 8554
        else:
            # Fallback to extraction from camera_id
            extracted_ip, extracted_rtsp, extracted_port = extract_camera_info(camera_id)
        
        if not extracted_ip or not extracted_rtsp:
            print(f"❌ Failed to get camera info for {camera_id}")
            return False
        
        camera_info = CameraInfo(
            camera_id=camera_id,
            ip_address=extracted_ip,
            rtsp_url=extracted_rtsp,
            port=extracted_port,
            brand=brand,
            model=model,
            resolution=resolution,
            status="active",
            last_seen=datetime.now().isoformat()
        )
        
        if user_email not in user_cameras:
            user_cameras[user_email] = {}
        
        user_cameras[user_email][camera_id] = camera_info
        print(f"✅ Stored camera {camera_id} for user {user_email}: {extracted_ip} -> {extracted_rtsp}")
        return True
        
    except Exception as e:
        print(f"Error storing camera {camera_id} for user {user_email}: {e}")
        return False

def get_user_cameras(user_email: str) -> List[CameraInfo]:
    """Get all cameras for a user"""
    return list(user_cameras.get(user_email, {}).values())

def get_user_camera(user_email: str, camera_id: str) -> Optional[CameraInfo]:
    """Get specific camera for a user"""
    return user_cameras.get(user_email, {}).get(camera_id)

def update_camera_status(user_email: str, camera_id: str, status: str) -> bool:
    """Update camera status"""
    try:
        if user_email in user_cameras and camera_id in user_cameras[user_email]:
            user_cameras[user_email][camera_id].status = status
            user_cameras[user_email][camera_id].last_seen = datetime.now().isoformat()
            return True
        return False
    except Exception as e:
        print(f"Error updating camera status: {e}")
        return False

def remove_user_camera(user_email: str, camera_id: str) -> bool:
    """Remove camera for a user"""
    try:
        if user_email in user_cameras and camera_id in user_cameras[user_email]:
            del user_cameras[user_email][camera_id]
            print(f"Removed camera {camera_id} for user {user_email}")
            return True
        return False
    except Exception as e:
        print(f"Error removing camera: {e}")
        return False

def get_camera_stats(user_email: str) -> dict:
    """Get camera statistics for a user"""
    cameras = get_user_cameras(user_email)
    return {
        "total_cameras": len(cameras),
        "active_cameras": len([c for c in cameras if c.status == "active"]),
        "unique_ips": len(set(c.ip_address for c in cameras)),
        "brands": list(set(c.brand for c in cameras))
    }

def find_user_by_camera(camera_id: str) -> Optional[str]:
    """Find which user owns a specific camera"""
    for user_email, cameras in user_cameras.items():
        if camera_id in cameras:
            return user_email
    return None

def delete_user_camera(user_email: str, camera_id: str) -> bool:
    """
    Delete a specific camera for a user
    Returns True if successful, False if camera not found
    """
    try:
        if user_email not in user_cameras:
            print(f"User {user_email} not found in camera storage")
            return False
        
        if camera_id not in user_cameras[user_email]:
            print(f"Camera {camera_id} not found for user {user_email}")
            return False
        
        # Remove the camera
        del user_cameras[user_email][camera_id]
        print(f"✅ Deleted camera {camera_id} for user {user_email}")
        
        # Clean up empty user entries
        if not user_cameras[user_email]:
            del user_cameras[user_email]
            print(f"Cleaned up empty camera list for user {user_email}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error deleting camera {camera_id} for user {user_email}: {e}")
        return False

def delete_all_user_cameras(user_email: str) -> int:
    """
    Delete all cameras for a specific user
    Returns number of cameras deleted
    """
    try:
        if user_email not in user_cameras:
            return 0
        
        count = len(user_cameras[user_email])
        del user_cameras[user_email]
        print(f"✅ Deleted all {count} cameras for user {user_email}")
        return count
        
    except Exception as e:
        print(f"❌ Error deleting all cameras for user {user_email}: {e}")
        return 0

def cleanup_inactive_cameras(hours: int = 24) -> int:
    """Remove cameras not seen for specified hours"""
    from datetime import timedelta
    
    cutoff_time = datetime.now() - timedelta(hours=hours)
    removed_count = 0
    
    for user_email in list(user_cameras.keys()):
        for camera_id in list(user_cameras[user_email].keys()):
            camera = user_cameras[user_email][camera_id]
            try:
                last_seen = datetime.fromisoformat(camera.last_seen)
                if last_seen < cutoff_time:
                    del user_cameras[user_email][camera_id]
                    removed_count += 1
                    print(f"Cleaned up inactive camera {camera_id} for {user_email}")
            except Exception as e:
                print(f"Error parsing last_seen time for {camera_id}: {e}")
    
    return removed_count