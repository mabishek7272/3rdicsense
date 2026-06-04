"""
Restricted Area - PH Detection Model
Based on the provided restricted area detection code
"""
import cv2
import json
import os
import numpy as np
import base64
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional
try:
    from ultralytics import YOLO
except ImportError:
    print("⚠️ ultralytics not available, restricted area detection disabled")
    YOLO = None

class RestrictedAreaPHModel:
    def __init__(self):
        try:
            # Load YOLO model for person detection
            self.model = YOLO("yolov8n.pt")
            self.enabled = True
            
            # Zone storage for each camera
            self.camera_zones = {}  # camera_id -> normalized polygon points
            self.last_alert_times = {}  # camera_id -> datetime
            self.detection_buffer = {}  # camera_id -> list of recent detections
            self.cooldown_seconds = 30  # Increased cooldown to reduce false alerts
            self.buffer_size = 1  # Immediate alert on first detection
            
            # Load existing zones from database
            self._load_all_zones()
            
            print("✅ Restricted Area - PH Model loaded")
        except Exception as e:
            print(f"⚠️ Restricted Area - PH model error: {e}")
            self.enabled = False
    
    def set_zone(self, camera_id: str, polygon_points: List[List[float]]):
        """Set restricted zone for a camera with normalized coordinates"""
        if len(polygon_points) < 3:
            raise ValueError("Restricted zone polygon needs at least 3 points")
        
        self.camera_zones[camera_id] = polygon_points
        self._save_zone_to_db(camera_id, polygon_points)
        print(f"✅ Restricted zone set for camera {camera_id}: {len(polygon_points)} points")
    
    def is_inside_polygon(self, point, polygon):
        """Check if a point is inside the polygon"""
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0
    
    def detect(self, frame_data: str, camera_id: str = "default") -> Optional[Dict]:
        if not self.enabled:
            return None
        
        # Extract base camera ID (remove detection type suffix like '_restricted-area-ph')
        base_camera_id = camera_id.split('_')[0] if '_' in camera_id else camera_id
        
        # Check if zone is set for this camera using base camera ID
        if base_camera_id not in self.camera_zones:
            return None
        # Use base_camera_id for zone lookup from now on
        actual_camera_id = base_camera_id
        
        try:
            # Decode base64 frame
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return None
            
            h, w = frame.shape[:2]
            
            # Convert normalized polygon to pixel coordinates
            zone_polygon = [(int(x * w), int(y * h)) for x, y in self.camera_zones[actual_camera_id]]
            
            # Run YOLO detection (detect only persons, class=0) with higher confidence
            results = self.model(frame, classes=[0], conf=0.7)
            
            alert_triggered = False
            detected_persons = []
            output_frame = frame.copy()
            
            # Initialize detection buffer for this camera (use original camera_id for buffer)
            if camera_id not in self.detection_buffer:
                self.detection_buffer[camera_id] = []
            
            # Draw restricted zone on frame
            cv2.polylines(output_frame, [np.array(zone_polygon, np.int32)], True, (255, 0, 0), 3)
            cv2.putText(output_frame, "RESTRICTED AREA - PH", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
            
            for i, r in enumerate(results):
                if r.boxes is not None:
                    for j, box in enumerate(r.boxes):
                        # Get bounding box coordinates
                        x1, y1, x2, y2 = map(int, box.xyxy[0][:4])
                        confidence = float(box.conf[0])
                        
                        # Calculate center point (bottom center for better accuracy)
                        cx = (x1 + x2) // 2
                        cy = y2  # Bottom of bounding box
                        
                        bbox_area = (x2 - x1) * (y2 - y1)
                        is_in_zone = self.is_inside_polygon((cx, cy), zone_polygon)
                        

                        
                        # Draw detection
                        cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                        cv2.circle(output_frame, (cx, cy), 5, (0, 0, 255), -1)
                        cv2.putText(output_frame, f"Person {confidence:.2f}", (x1, y1 - 10),
                                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                        
                        detected_persons.append({
                            "bbox": [x1, y1, x2, y2],
                            "center": [cx, cy],
                            "confidence": confidence
                        })
                        
                        # Check if person is inside restricted zone with additional validation
                        if (self.is_inside_polygon((cx, cy), zone_polygon) and 
                            confidence > 0.7 and  # Higher confidence threshold
                            (x2 - x1) * (y2 - y1) > 1000):  # Minimum bounding box area to filter noise
                            alert_triggered = True

                            # Highlight violation
                            cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                            cv2.putText(output_frame, "VIOLATION!", (x1, y1 - 30),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

            

            
            # Add current detection to buffer
            self.detection_buffer[camera_id].append(alert_triggered)
            if len(self.detection_buffer[camera_id]) > self.buffer_size:
                self.detection_buffer[camera_id].pop(0)
            
            # Only trigger alert if detected in multiple consecutive frames
            consecutive_detections = sum(self.detection_buffer[camera_id])

            
            # Check cooldown for alerts - immediate alert on first detection
            now = datetime.now()
            if alert_triggered:
                last_alert = self.last_alert_times.get(camera_id, datetime.min)
                if now - last_alert >= timedelta(seconds=self.cooldown_seconds):
                    self.last_alert_times[camera_id] = now
                    
                    # Save image with proper filename
                    timestamp = now.strftime("%Y%m%d_%H%M%S")
                    filename = f"restricted_area_ph_{timestamp}_{camera_id}.jpg"
                    image_path = os.path.join("snapshots", filename)
                    cv2.imwrite(image_path, output_frame)
                    
                    # Encode frame to base64
                    _, buffer = cv2.imencode('.jpg', output_frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    return {
                        "type": "restricted_area_violation",
                        "message": f"Person entered restricted area - PH zone",
                        "confidence": 0.95,
                        "metadata": {
                            "camera_id": camera_id,
                            "violation_type": "restricted_area_ph",
                            "persons_detected": len(detected_persons),
                            "persons_in_zone": sum(1 for p in detected_persons 
                                                 if self.is_inside_polygon(p["center"], zone_polygon)),
                            "detection_time": now.isoformat(),
                            "image_base64": frame_b64,
                            "image_url": f"/snapshots/{filename}",
                            "zone_points": len(self.camera_zones[actual_camera_id])
                        }
                    }
            

            return None
            
        except Exception as e:
            print(f"❌ Restricted Area PH detection error: {e}")
            return None

    def _save_zone_to_db(self, camera_id: str, polygon_points: List[List[float]]):
        """Save zone to database"""
        try:
            import pymongo
            import os
            from dotenv import load_dotenv
            load_dotenv('.env.production')
            MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
            client = pymongo.MongoClient(MONGODB_URL)
            db = client[DATABASE_NAME]
            
            db.restricted_area_zones.update_one(
                {"camera_id": camera_id},
                {"$set": {
                    "camera_id": camera_id,
                    "polygon_points": polygon_points,
                    "updated_at": datetime.now()
                }},
                upsert=True
            )
            client.close()
            print(f"✅ Zone saved for camera {camera_id}")
        except Exception as e:
            print(f"❌ Failed to save zone: {e}")
    
    def _load_all_zones(self):
        """Load all zones from database on startup"""
        try:
            import pymongo
            import os
            from dotenv import load_dotenv
            load_dotenv('.env.production')
            MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
            client = pymongo.MongoClient(MONGODB_URL)
            db = client[DATABASE_NAME]
            
            zones = db.restricted_area_zones.find({})
            for zone in zones:
                camera_id = zone["camera_id"]
                polygon_points = zone["polygon_points"]
                self.camera_zones[camera_id] = polygon_points
                print(f"📍 Loaded restricted area zone for camera {camera_id}: {len(polygon_points)} points")
            
            client.close()
        except Exception as e:
            print(f"❌ Failed to load zones: {e}")
    
    def get_zone(self, camera_id: str) -> Optional[List[List[float]]]:
        """Get zone for a camera"""
        return self.camera_zones.get(camera_id)
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        """Batch detection method for detection service compatibility"""
        results = []
        for frame_data in frame_batch:
            result = self.detect(frame_data, camera_id)
            results.append(result)
        return results

# Create global instance
restricted_area_ph_detector = RestrictedAreaPHModel()