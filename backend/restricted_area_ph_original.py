"""
Restricted Area - PH Detection using EXACT original code
"""
import cv2
import json
import os
import numpy as np
import base64
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from ultralytics import YOLO

class RestrictedAreaPHOriginal:
    def __init__(self):
        try:
            # Load YOLO model from restricted_area folder
            model_path = os.path.join("restricted_area", "yolov8n.pt")
            print(f"🔄 Loading YOLOv8n model from: {model_path}")
            
            if os.path.exists(model_path):
                self.model = YOLO(model_path)
                print("✅ YOLOv8n model loaded from local file")
            else:
                print("⚠️ Local model not found, using auto-download")
                self.model = YOLO("yolov8n.pt")
                print("✅ YOLOv8n model loaded via auto-download")
            
            self.enabled = True
            
            # Zone storage for each camera (camera_id -> zone data)
            self.camera_zones = {}
            self.zone_polygons = {}  # camera_id -> pixel coordinates
            self.last_alert_times = {}  # camera_id -> datetime
            self.cooldown_seconds = 10  # Same as original COOLDOWN
            
            # Create output folder (same as original)
            output_dir = os.path.join(os.getcwd(), "output")
            os.makedirs(output_dir, exist_ok=True)
            print(f"📁 Output directory: {output_dir}")
            
            print("✅ Restricted Area - PH Original Model loaded")
        except Exception as e:
            print(f"⚠️ Restricted Area - PH Original model error: {e}")
            print("💡 Note: YOLOv8n model will auto-download on first use")
            print("📦 Make sure 'ultralytics' package is installed: pip install ultralytics")
            self.enabled = False
    
    def is_inside_polygon(self, point, polygon):
        """Check if a point is inside the polygon - EXACT same as original"""
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0
    
    def set_zone(self, camera_id: str, polygon_points: List[List[float]]):
        """Set restricted zone for a camera with normalized coordinates"""
        if len(polygon_points) < 3:
            raise ValueError("Restricted zone polygon needs at least 3 points")
        
        self.camera_zones[camera_id] = polygon_points
        print(f"✅ Restricted zone set for camera {camera_id}: {len(polygon_points)} points")
    
    def detect(self, frame_data: str, camera_id: str = "default") -> Optional[Dict]:
        if not self.enabled:
            return None
        
        # Check if zone is set for this camera
        if camera_id not in self.camera_zones:
            return None
        
        try:
            # Decode base64 frame
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return None
            
            h, w = frame.shape[:2]
            
            # Convert normalized polygon to pixel coordinates (same as original)
            zone = self.camera_zones[camera_id]
            zone_polygon = [(int(x * w), int(y * h)) for x, y in zone]
            
            # Run YOLO (detect only persons, class=0) - EXACT same as original
            results = self.model(frame, classes=[0])
            alert_triggered = False
            
            output_frame = frame.copy()
            
            # Process detections - EXACT same logic as original
            for r in results:
                if r.boxes is not None:
                    for box in r.boxes.xyxy:  # x1,y1,x2,y2 - same as original
                        x1, y1, x2, y2 = map(int, box[:4])
                        cx, cy = (x1 + x2) // 2, (y1 + y2) // 2  # EXACT same calculation
                        
                        # Draw detection - EXACT same as original
                        cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.circle(output_frame, (cx, cy), 4, (0, 0, 255), -1)
                        
                        # Check if person is inside restricted zone - EXACT same as original
                        if self.is_inside_polygon((cx, cy), zone_polygon):
                            alert_triggered = True
                            cv2.putText(output_frame, "ALERT!", (x1, y1 - 10),
                                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
            
            # Draw restricted zone - EXACT same as original
            cv2.polylines(output_frame, [np.array(zone_polygon, np.int32)], True, (255, 0, 0), 2)
            
            # Trigger alert with cooldown - EXACT same logic as original
            if alert_triggered:
                now = datetime.now()
                last_alert = self.last_alert_times.get(camera_id, datetime.min)
                
                if now - last_alert >= timedelta(seconds=self.cooldown_seconds):
                    self.last_alert_times[camera_id] = now
                    
                    ts = now.strftime("%Y-%m-%d %H:%M:%S")  # Same format as original
                    print(f"🚨 ALERT: Person entered restricted zone at {ts}")
                    
                    # Save FULL FRAME - same as original
                    output_dir = os.path.join(os.getcwd(), "output")
                    filename = os.path.join(output_dir, f"{camera_id}_{now.strftime('%Y%m%d_%H%M%S')}.jpg")
                    cv2.imwrite(filename, output_frame)
                    print(f"[INFO] Full-frame snapshot saved: {filename}")
                    
                    # Also save to snapshots for web access
                    snapshots_dir = os.path.join(os.getcwd(), "snapshots")
                    os.makedirs(snapshots_dir, exist_ok=True)
                    web_filename = os.path.join(snapshots_dir, f"restricted_area_ph_{camera_id}_{now.strftime('%Y%m%d_%H%M%S')}.jpg")
                    cv2.imwrite(web_filename, output_frame)
                    
                    # Encode frame to base64
                    _, buffer = cv2.imencode('.jpg', output_frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    return {
                        "type": "restricted_area_violation",
                        "message": f"Person entered restricted zone at {ts}",
                        "confidence": 0.95,
                        "metadata": {
                            "camera_id": camera_id,
                            "camera_name": camera_id,
                            "violation_type": "restricted_area_ph",
                            "detection_time": ts,
                            "image_base64": frame_b64,
                            "image_url": f"/output/{os.path.basename(filename)}",
                            "alert_message": "ALERT: Person entered restricted zone"
                        }
                    }
            
            return None
            
        except Exception as e:
            print(f"Restricted Area - PH Original detection error: {e}")
            return None

# Global instance
restricted_area_ph_original = RestrictedAreaPHOriginal()