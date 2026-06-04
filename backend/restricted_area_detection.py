import cv2
import json
import os
import numpy as np
from ultralytics import YOLO
from datetime import datetime, timedelta
import base64

class RestrictedAreaDetector:
    def __init__(self):
        self.model = YOLO("yolov8n.pt")
        self.zones = {}
        self.last_alert_times = {}
        self.cooldown = 10  # seconds
        
    def set_zone(self, camera_id: str, polygon_points: list):
        """Set restricted zone for a camera"""
        self.zones[camera_id] = polygon_points
        
    def is_inside_polygon(self, point, polygon):
        """Check if point is inside polygon"""
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0
    
    def detect_violations(self, frame, camera_id: str):
        """Detect person violations in restricted area"""
        if camera_id not in self.zones:
            return None
            
        h, w = frame.shape[:2]
        zone_polygon = [(int(x * w), int(y * h)) for x, y in self.zones[camera_id]]
        
        # Run YOLO detection for persons only
        results = self.model(frame, classes=[0])
        violations = []
        
        for r in results:
            for box in r.boxes.xyxy:
                x1, y1, x2, y2 = map(int, box[:4])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                
                if self.is_inside_polygon((cx, cy), zone_polygon):
                    # Check cooldown
                    now = datetime.now()
                    last_alert = self.last_alert_times.get(camera_id, datetime.min)
                    
                    if now - last_alert >= timedelta(seconds=self.cooldown):
                        # Draw violation on frame
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                        cv2.putText(frame, "VIOLATION!", (x1, y1 - 10),
                                  cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 255), 2)
                        
                        # Encode frame
                        _, buffer = cv2.imencode('.jpg', frame)
                        image_b64 = base64.b64encode(buffer).decode('utf-8')
                        
                        violation = {
                            "type": "restricted_area_violation",
                            "message": "Person detected in restricted area",
                            "confidence": 0.95,
                            "bbox": [x1, y1, x2, y2],
                            "center": [cx, cy],
                            "image_base64": image_b64,
                            "timestamp": now.isoformat()
                        }
                        violations.append(violation)
                        self.last_alert_times[camera_id] = now
        
        # Draw zone on frame
        cv2.polylines(frame, [np.array(zone_polygon, np.int32)], True, (255, 0, 0), 2)
        
        return violations[0] if violations else None

# Global detector instance
restricted_detector = RestrictedAreaDetector()