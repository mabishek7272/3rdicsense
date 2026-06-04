"""
Standalone Restricted Area Detection - EXACT copy of original app.py
"""
import cv2
import json
import os
import numpy as np
from ultralytics import YOLO
from datetime import datetime, timedelta
import requests
import base64
import asyncio
import threading

# Load YOLO model
try:
    model_path = os.path.join("restricted_area", "yolov8n.pt")
    if os.path.exists(model_path):
        model = YOLO(model_path)
        print(f"✅ Model loaded from: {model_path}")
    else:
        model = YOLO("yolov8n.pt")  # Auto-download
        print("✅ Model auto-downloaded")
except Exception as e:
    print(f"❌ Model loading error: {e}")
    model = None

# Global zone storage for each camera
camera_zones = {}

# Load default zone from zones.json
try:
    with open("zones.json", "r", encoding="utf-8") as f:
        default_zone = json.load(f)["polygon_norm"]
    print(f"✅ Default zone loaded: {len(default_zone)} points")
except Exception as e:
    print(f"❌ Zone loading error: {e}")
    # Default zone if file not found
    default_zone = [
        [0.49166666666666664, 0.004595588235294118],
        [0.4947916666666667, 0.375],
        [0.6125, 0.4724264705882353],
        [0.6385416666666667, 0.007352941176470588]
    ]

def set_camera_zone(camera_id: str, polygon_points):
    """Set zone for specific camera"""
    global camera_zones
    camera_zones[camera_id] = polygon_points
    print(f"✅ Zone updated for camera {camera_id}: {len(polygon_points)} points")
    print(f"📍 New zone points: {polygon_points}")

def get_camera_zone(camera_id: str):
    """Get zone for specific camera"""
    return camera_zones.get(camera_id, default_zone)

# Global variables
zone_polygon = None
last_alert_time = datetime.min
COOLDOWN = 5  # 5 seconds cooldown between alerts
active_cameras = {}  # camera_id -> camera_url

# Create output folder
os.makedirs("output", exist_ok=True)
os.makedirs("snapshots", exist_ok=True)

def is_inside_polygon(point, polygon):
    """Check if a point is inside the polygon - simplified version without NumPy issues"""
    try:
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0
    except Exception as e:
        print(f"⚠️ Polygon test error: {e}")
        # Fallback: simple bounding box check
        x, y = point
        min_x = min(p[0] for p in polygon)
        max_x = max(p[0] for p in polygon)
        min_y = min(p[1] for p in polygon)
        max_y = max(p[1] for p in polygon)
        return min_x <= x <= max_x and min_y <= y <= max_y

async def process_camera_stream(camera_id, camera_url, callback_url):
    """Process camera stream - with dynamic zone updates"""
    global last_alert_time
    zone_polygon = None
    last_zone_check = None
    
    print(f"🎥 Starting restricted area detection for camera: {camera_id}")
    
    cap = cv2.VideoCapture(camera_url)
    if not cap.isOpened():
        print(f"❌ Cannot open camera stream: {camera_url}")
        return
    
    print(f"✅ Camera stream opened: {camera_id}")
    
    while camera_id in active_cameras:
        try:
            ok, frame = cap.read()
            if not ok:
                print(f"⚠️ Frame not received for {camera_id}. Reconnecting...")
                cap.release()
                cap = cv2.VideoCapture(camera_url)
                continue

            h, w = frame.shape[:2]

            # Check for zone updates every frame
            current_zone = get_camera_zone(camera_id)
            if zone_polygon is None or current_zone != last_zone_check:
                zone_polygon = [(int(x * w), int(y * h)) for x, y in current_zone]
                last_zone_check = current_zone
                print(f"🎯 Zone updated for camera {camera_id}: {len(current_zone)} points")
                print(f"🗺️ Zone coordinates: {zone_polygon}")

            # Run YOLO (detect only persons, class=0) - EXACT same as original
            if model:
                results = model(frame, classes=[0])
                alert_triggered = False

                for r in results:
                    if r.boxes is not None:
                        print(f"🔍 Detected {len(r.boxes)} persons in frame")
                        for box in r.boxes.xyxy:  # x1,y1,x2,y2
                            x1, y1, x2, y2 = map(int, box[:4])
                            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                            
                            print(f"👤 Person detected at center: ({cx}, {cy})")

                            # Don't draw detection overlays to avoid interference
                            # cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                            # cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)

                            # Check if person is inside restricted zone
                            inside_zone = is_inside_polygon((cx, cy), zone_polygon)
                            print(f"🎯 Person inside zone: {inside_zone}")
                            
                            if inside_zone:
                                alert_triggered = True
                                # Don't draw alert text to keep frame clean
                                # cv2.putText(frame, "ALERT!", (x1, y1 - 10),
                                #            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                                print(f"🚨 ALERT TRIGGERED for person at ({cx}, {cy})")

                # Trigger alert with cooldown
                print(f"⚡ Alert status: {alert_triggered}")
                if alert_triggered:
                    now = datetime.now()
                    if now - last_alert_time >= timedelta(seconds=COOLDOWN):
                        ts = now.strftime("%Y-%m-%d %H:%M:%S")
                        print(f"🚨 ALERT: Person entered restricted zone at {ts}")

                        # Don't draw zone overlay to keep frame clean
                        # try:
                        #     cv2.polylines(frame, [np.array(zone_polygon, np.int32)], True, (255, 0, 0), 2)
                        # except Exception as e:
                        #     print(f"⚠️ Polylines drawing error: {e}")

                        # Save clean frame without overlays
                        filename = f"output/{camera_id}_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
                        cv2.imwrite(filename, frame)
                        print(f"[INFO] Clean frame snapshot saved: {filename}")
                        
                        # Also save to snapshots for web access
                        web_filename = f"snapshots/restricted_area_ph_{camera_id}_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
                        cv2.imwrite(web_filename, frame)

                        # Send alert to callback URL
                        try:
                            # Encode frame to base64
                            _, buffer = cv2.imencode('.jpg', frame)
                            frame_b64 = base64.b64encode(buffer).decode()
                            
                            alert_data = {
                                "cameraId": camera_id,
                                "type": "restricted_area_violation",
                                "message": f"Person entered restricted zone at {ts}",
                                "confidence": 0.95,
                                "metadata": {
                                    "camera_id": camera_id,
                                    "detection_time": ts,
                                    "image_base64": frame_b64,
                                    "alert_message": "ALERT: Person entered restricted zone"
                                }
                            }
                            
                            response = requests.post(callback_url, json=alert_data, timeout=5)
                            if response.status_code == 200:
                                print(f"✅ Alert sent successfully for {camera_id}")
                            else:
                                print(f"❌ Alert send failed: HTTP {response.status_code}")
                                
                        except Exception as e:
                            print(f"❌ Failed to send alert: {e}")

                        last_alert_time = now
            
            # Small delay for processing
            import time
            time.sleep(0.1)  # Process every 100ms
            
        except Exception as e:
            print(f"❌ Processing error for {camera_id}: {e}")
            import time
            time.sleep(0.5)  # Faster error recovery

    cap.release()
    print(f"🏁 Detection ended for camera: {camera_id}")

async def start_detection(camera_id: str, camera_url: str, callback_url: str, zone_points=None):
    """Start detection for a camera"""
    if camera_id in active_cameras:
        print(f"⚠️ Detection already active for {camera_id}")
        return False
    
    # Set zone if provided
    if zone_points:
        set_camera_zone(camera_id, zone_points)
    
    active_cameras[camera_id] = camera_url
    
    # Start detection in background thread
    def run_detection():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(process_camera_stream(camera_id, camera_url, callback_url))
    
    thread = threading.Thread(target=run_detection, daemon=True)
    thread.start()
    
    print(f"✅ Detection started for {camera_id}")
    return True

def stop_detection(camera_id: str):
    """Stop detection for a camera"""
    if camera_id in active_cameras:
        del active_cameras[camera_id]
        print(f"🛑 Detection stopped for {camera_id}")
        return True
    return False

def get_active_detections():
    """Get list of active detections"""
    return list(active_cameras.keys())

def detect(frame_data: str):
    """Module-level detect function for compatibility with detection manager"""
    try:
        # Decode base64 frame
        image_data = base64.b64decode(frame_data)
        nparr = np.frombuffer(image_data, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None or model is None:
            return None
            
        h, w = frame.shape[:2]
        
        # Use default zone for batch processing
        current_zone = default_zone
        zone_polygon = [(int(x * w), int(y * h)) for x, y in current_zone]
        
        # Run YOLO detection
        results = model(frame, classes=[0])
        
        for r in results:
            if r.boxes is not None:
                for box in r.boxes.xyxy:
                    x1, y1, x2, y2 = map(int, box[:4])
                    cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                    
                    # Check if person is inside restricted zone
                    if is_inside_polygon((cx, cy), zone_polygon):
                        # Save snapshot
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        filename = f"snapshots/restricted_area_ph_batch_{timestamp}.jpg"
                        cv2.imwrite(filename, frame)
                        
                        # Encode frame to base64
                        _, buffer = cv2.imencode('.jpg', frame)
                        frame_b64 = base64.b64encode(buffer).decode()
                        
                        return {
                            "type": "restricted_area_violation",
                            "message": f"Person entered restricted zone",
                            "confidence": 0.95,
                            "metadata": {
                                "detection_time": datetime.now().isoformat(),
                                "image_base64": frame_b64,
                                "alert_message": "ALERT: Person entered restricted zone"
                            }
                        }
        
        return None
        
    except Exception as e:
        print(f"❌ Batch detection error: {e}")
        return None

# Alias for compatibility with main backend
set_zone = set_camera_zone

if __name__ == "__main__":
    # Test with a sample camera
    test_camera_id = "test_cam"
    test_camera_url = "rtsp://csense-admin:CsenseAdmin@myhvrcam.ddns.net:65511/Streaming/Channels/201/"
    test_callback_url = "https://csense.airivu.in/api/alerts/detection-callback"
    
    print("🚀 Starting Restricted Area Detection Test")
    asyncio.run(start_detection(test_camera_id, test_camera_url, test_callback_url))
    
    try:
        while True:
            asyncio.sleep(1)
    except KeyboardInterrupt:
        print("🛑 Stopping detection...")
        stop_detection(test_camera_id)