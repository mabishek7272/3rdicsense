"""
Fixed Detection Models with Proper Image Storage and Separate ANPR/Worker Time
"""
import os
import cv2
import base64
import numpy as np
import math
import time
import torch
import psutil
from datetime import datetime
from typing import Dict, List, Optional
from collections import defaultdict, deque

# Ensure snapshots directory exists
SNAPSHOTS_DIR = "snapshots"
os.makedirs(SNAPSHOTS_DIR, exist_ok=True)

# ANPR Model - Simple license plate detection and alerts
class ANPRModel:
    def __init__(self):
        try:
            from fast_alpr import ALPR
            self.alpr = ALPR(
                detector_model="yolo-v9-t-384-license-plate-end2end",
                ocr_model="cct-xs-v1-global-model"
            )
            self.seen_plates = {}
            self.duplicate_timeout = 15
            self.enabled = True
            print("✅ ANPR Model loaded with FastALPR")
        except Exception as e:
            print(f"⚠️ FastALPR not available: {e}")
            self.enabled = False
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        if not self.enabled:
            return None
            
        try:
            # Decode base64 frame
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if hasattr(self, 'alpr'):
                results = self.alpr.predict(frame)
                now = time.time()
                
                for res in results:
                    plate = res.ocr.text.strip()
                    conf = float(res.ocr.confidence)
                    
                    if conf < 0.6:
                        continue
                    
                    # Avoid rapid duplicates
                    if plate in self.seen_plates and now - self.seen_plates[plate] < self.duplicate_timeout:
                        continue
                    
                    self.seen_plates[plate] = now
                    
                    # Save image with proper filename
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"plate_{plate}_{timestamp}.jpg"
                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                    cv2.imwrite(image_path, frame)
                    
                    # Encode frame to base64 for alert
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    return {
                        "type": "plate_detected",
                        "message": f"License plate detected: {plate}",
                        "confidence": conf,
                        "metadata": {
                            "plate_number": plate,
                            "detection_time": datetime.now().isoformat(),
                            "image_base64": frame_b64,
                            "image_url": f"/snapshots/{filename}"
                        }
                    }
        except Exception as e:
            print(f"ANPR detection error: {e}")
        
        return None
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        results = []
        for frame_data in frame_batch:
            result = self.detect(frame_data)
            results.append(result)
        return results

# Worker Time Tracking Model - Tracks entry/exit times
class WorkerTimeModel:
    def __init__(self):
        try:
            from fast_alpr import ALPR
            self.alpr = ALPR(
                detector_model="yolo-v9-t-384-license-plate-end2end",
                ocr_model="cct-xs-v1-global-model"
            )
            self.entry_times = {}
            self.last_seen_times = {}
            self.exit_threshold = 150  # 2.5 minutes
            self.duplicate_timeout = 15
            self.enabled = True
            print("✅ Worker Time Model loaded with FastALPR")
        except Exception as e:
            print(f"⚠️ FastALPR not available: {e}")
            self.enabled = False
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        if not self.enabled:
            return None
            
        try:
            # Decode base64 frame
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if hasattr(self, 'alpr'):
                results = self.alpr.predict(frame)
                now = time.time()
                
                for res in results:
                    plate = res.ocr.text.strip()
                    conf = float(res.ocr.confidence)
                    
                    if conf < 0.6:
                        continue
                    
                    # Save image
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"worker_{plate}_{timestamp}.jpg"
                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                    cv2.imwrite(image_path, frame)
                    
                    # Encode frame to base64
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    # Entry detection
                    if plate not in self.entry_times:
                        self.entry_times[plate] = now
                        self.last_seen_times[plate] = now
                        
                        return {
                            "type": "worker_entry",
                            "message": f"Worker entered: {plate}",
                            "confidence": conf,
                            "metadata": {
                                "plate_number": plate,
                                "entry_time": datetime.now().isoformat(),
                                "status": "entered",
                                "image_base64": frame_b64,
                                "image_url": f"/snapshots/{filename}"
                            }
                        }
                    
                    # Check for exit (no detection for exit_threshold seconds)
                    if now - self.last_seen_times[plate] > self.exit_threshold:
                        entry_time = self.entry_times[plate]
                        time_on_premises = now - entry_time
                        
                        # Clean up
                        del self.entry_times[plate]
                        del self.last_seen_times[plate]
                        
                        return {
                            "type": "worker_exit",
                            "message": f"Worker exited: {plate} (Time: {time_on_premises/60:.1f} min)",
                            "confidence": conf,
                            "metadata": {
                                "plate_number": plate,
                                "exit_time": datetime.now().isoformat(),
                                "time_on_premises": time_on_premises,
                                "status": "exited",
                                "image_base64": frame_b64,
                                "image_url": f"/snapshots/{filename}"
                            }
                        }
                    else:
                        # Update last seen time
                        self.last_seen_times[plate] = now
                        
        except Exception as e:
            print(f"Worker time detection error: {e}")
        
        return None
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        results = []
        for frame_data in frame_batch:
            result = self.detect(frame_data)
            results.append(result)
        return results

# Fall Detection Model with proper image storage
class FallDetectionModel:
    def __init__(self):
        try:
            import torch
            from ultralytics import YOLO
            model_path = "Client-Fall-Detection/yolov8m-pose.pt"
            if not os.path.exists(model_path):
                model_path = "yolov8n-pose.pt"
            
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = YOLO(model_path)
            if device == "cuda":
                self.model.to(device)
            self.device = device
            self.enabled = True
            print("✅ Fall Detection Model loaded")
        except Exception as e:
            print(f"⚠️ Fall detection error: {e}")
            self.enabled = False
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        """Detects falls in a single frame for backward compatibility."""
        results = self.detect_batch([frame_data])
        return results[0] if results else None
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        results = []
        for frame_data in frame_batch:
            try:
                # Decode base64 frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                # Run pose detection
                pose_results = self.model(frame, verbose=False)
                
                for result in pose_results:
                    if result.keypoints is not None:
                        keypoints = result.keypoints.data.cpu().numpy()
                        
                        for person_kpts in keypoints:
                            if self._is_fall_detected(person_kpts):
                                # Save image
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                filename = f"fall_{camera_id}_{timestamp}.jpg"
                                image_path = os.path.join(SNAPSHOTS_DIR, filename)
                                cv2.imwrite(image_path, frame)
                                
                                # Encode frame to base64
                                _, buffer = cv2.imencode('.jpg', frame)
                                frame_b64 = base64.b64encode(buffer).decode()
                                
                                results.append({
                                    "type": "fall_detected",
                                    "message": "Fall detected - Person may need assistance",
                                    "confidence": 0.85,
                                    "metadata": {
                                        "detection_time": datetime.now().isoformat(),
                                        "camera_id": camera_id,
                                        "image_base64": frame_b64,
                                        "image_url": f"/snapshots/{filename}"
                                    }
                                })
                                break
                        else:
                            continue
                        break
                else:
                    results.append(None)
            except Exception as e:
                print(f"Fall detection error: {e}")
                results.append(None)
        
        return results
    
    def _is_fall_detected(self, keypoints):
        """Simple fall detection based on pose keypoints."""
        try:
            # Get key body parts (nose, shoulders, hips)
            nose = keypoints[0][:2] if keypoints[0][2] > 0.5 else None
            left_shoulder = keypoints[5][:2] if keypoints[5][2] > 0.5 else None
            right_shoulder = keypoints[6][:2] if keypoints[6][2] > 0.5 else None
            left_hip = keypoints[11][:2] if keypoints[11][2] > 0.5 else None
            right_hip = keypoints[12][:2] if keypoints[12][2] > 0.5 else None
            
            if not all([nose is not None, left_shoulder is not None, right_shoulder is not None]):
                return False
            
            # Calculate body orientation
            shoulder_center = [(left_shoulder[0] + right_shoulder[0]) / 2, 
                             (left_shoulder[1] + right_shoulder[1]) / 2]
            
            if left_hip is not None and right_hip is not None:
                hip_center = [(left_hip[0] + right_hip[0]) / 2, (left_hip[1] + right_hip[1]) / 2]
                body_angle = math.atan2(abs(shoulder_center[0] - hip_center[0]), 
                                      abs(shoulder_center[1] - hip_center[1]))
                # Fall detected if body is more horizontal than vertical
                return body_angle > math.pi / 3  # 60 degrees
            
            return False
        except Exception:
            return False


# Intrusion Detection Model with timezone-aware after-hours detection
class IntrusionDetectionModel:
    def __init__(self):
        try:
            import torch
            from ultralytics import YOLO
            import pytz
            
            # Load YOLO model for person detection
            model_path = "yolov8n.pt"
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model = YOLO(model_path)
            if device == "cuda":
                self.model.to(device)
            
            self.device = device
            self.enabled = True
            
            # Intrusion detection specific settings
            self.configs = {}  # Per-camera configurations
            self.last_alerts = {}  # Alert cooldown per camera
            self.alert_cooldown = 30  # 30 seconds between alerts
            
            print("✅ Intrusion Detection Model loaded")
        except Exception as e:
            print(f"⚠️ Intrusion detection error: {e}")
            self.enabled = False
    
    def load_config(self, camera_id: str, config: Dict):
        """Load configuration for a specific camera with Australian timezone support."""
        try:
            import pytz
            timezone_str = config.get('timezone', 'UTC')
            
            # Enhanced timezone validation with Australian timezone support
            try:
                tz = pytz.timezone(timezone_str)
                if timezone_str.startswith('Australia/'):
                    print(f"🇦🇺 Validated Australian timezone: {timezone_str}")
                    # Test current time in this timezone
                    test_time = datetime.now(tz)
                    print(f"🇦🇺 Current time in {timezone_str}: {test_time.strftime('%Y-%m-%d %H:%M:%S %Z %z')}")
            except pytz.UnknownTimeZoneError:
                print(f"⚠️ Invalid timezone {timezone_str}, using UTC")
                timezone_str = 'UTC'
            
            self.configs[camera_id] = {
                'timezone': timezone_str,
                'office_start_hour': config.get('office_start_hour', 8),
                'office_end_hour': config.get('office_end_hour', 18),
                'weekend_detection': config.get('weekend_detection', True),
                'holiday_detection': config.get('holiday_detection', True),
                'custom_holidays': config.get('custom_holidays', [])
            }
            
            print(f"✅ Loaded intrusion config for camera {camera_id}: {self.configs[camera_id]}")
            
        except Exception as e:
            print(f"❌ Error loading config for camera {camera_id}: {e}")
    
    def is_after_hours(self, camera_id: str) -> tuple[bool, str]:
        """Check if current time is after office hours for the camera with Australian timezone support."""
        if camera_id not in self.configs:
            return False, "No configuration found"
        
        try:
            import pytz
            from datetime import datetime
            
            config = self.configs[camera_id]
            timezone_str = config.get('timezone', 'UTC')
            office_start = config.get('office_start_hour', 8)
            office_end = config.get('office_end_hour', 18)
            weekend_detection = config.get('weekend_detection', True)
            holiday_detection = config.get('holiday_detection', True)
            custom_holidays = config.get('custom_holidays', [])
            
            # Enhanced timezone handling with Australian timezone support
            try:
                tz = pytz.timezone(timezone_str)
                # Special handling for Australian timezones
                if timezone_str.startswith('Australia/'):
                    print(f"🇦🇺 Using Australian timezone: {timezone_str}")
            except pytz.UnknownTimeZoneError:
                print(f"⚠️ Unknown timezone {timezone_str}, falling back to UTC")
                tz = pytz.UTC
                timezone_str = 'UTC'
            
            # Get current time in camera's timezone
            now = datetime.now(tz)
            current_hour = now.hour
            current_date = now.date().isoformat()
            
            # Enhanced logging for Australian timezones
            if timezone_str.startswith('Australia/'):
                print(f"🇦🇺 Australian timezone check for {camera_id}: {now.strftime('%Y-%m-%d %H:%M:%S %Z %z')}")
            else:
                print(f"🕐 Timezone check for {camera_id}: {now.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            
            # Check if it's a custom holiday
            if holiday_detection and current_date in custom_holidays:
                return True, f"Custom holiday ({current_date})"
            
            # Check if it's weekend
            if weekend_detection and now.weekday() >= 5:  # Saturday=5, Sunday=6
                return True, f"Weekend ({now.strftime('%A')})"
            
            # Check office hours (weekday)
            if current_hour < office_start or current_hour >= office_end:
                return True, f"After office hours ({now.strftime('%H:%M')}, office: {office_start:02d}:00-{office_end:02d}:00)"
            
            return False, f"During office hours ({now.strftime('%H:%M')})"
            
        except Exception as e:
            print(f"Error checking after hours: {e}")
            return False, "Error checking time"
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        # Check if it's after hours
        after_hours, reason = self.is_after_hours(camera_id)
        if not after_hours:
            return [None] * len(frame_batch)  # No detection during office hours
        
        # Check alert cooldown
        now = time.time()
        if camera_id in self.last_alerts and now - self.last_alerts[camera_id] < self.alert_cooldown:
            return [None] * len(frame_batch)
        
        results = []
        for frame_data in frame_batch:
            try:
                # Decode base64 frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                # Run person detection
                detections = self.model(frame, verbose=False)
                
                person_detected = False
                for result in detections:
                    if result.boxes is not None:
                        for box in result.boxes:
                            # Class 0 is 'person' in COCO dataset
                            if int(box.cls) == 0 and float(box.conf) > 0.85:
                                person_detected = True
                                break
                    if person_detected:
                        break
                
                if person_detected:
                    # Save image
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"intrusion_{camera_id}_{timestamp}.jpg"
                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                    cv2.imwrite(image_path, frame)
                    
                    # Encode frame to base64
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    # Update alert cooldown
                    self.last_alerts[camera_id] = now
                    
                    # Get timezone info for alert with Australian timezone support
                    config = self.configs.get(camera_id, {})
                    timezone_str = config.get('timezone', 'UTC')
                    
                    try:
                        import pytz
                        tz = pytz.timezone(timezone_str)
                        local_time = datetime.now(tz)
                        timezone_abbr = local_time.strftime('%Z')
                        
                        # Enhanced display for Australian timezones
                        if timezone_str.startswith('Australia/'):
                            city = timezone_str.split('/')[-1]
                            timezone_display = f"🇦🇺 {city} ({timezone_abbr})"
                        else:
                            timezone_display = timezone_abbr
                    except:
                        local_time = datetime.now()
                        timezone_abbr = 'UTC'
                        timezone_display = 'UTC'
                    
                    results.append({
                        "type": "intrusion_detected",
                        "message": f"Intrusion detected: {reason} at {local_time.strftime('%H:%M %Z')}",
                        "confidence": 0.85,
                        "metadata": {
                            "detection_reason": reason,
                            "local_time": local_time.isoformat(),
                            "timezone": timezone_display,
                            "timezone_offset": local_time.strftime('%z'),
                            "camera_id": camera_id,
                            "image_base64": frame_b64,
                            "image_url": f"/snapshots/{filename}"
                        }
                    })
                    break  # Only one alert per batch
                else:
                    results.append(None)
            except Exception as e:
                print(f"Intrusion detection error: {e}")
                results.append(None)
        
        return results
    
    def detect(self, frame_data: str, camera_id: str = "default") -> Optional[Dict]:
        """Single frame detection for backward compatibility."""
        results = self.detect_batch([frame_data], camera_id)
        return results[0] if results else None
    
    def _compute_shoulder_hip_angle(self, keypoints, confidences):
        try:
            # Use left shoulder (5) and left hip (11) - lower confidence threshold
            if len(keypoints) <= 11 or len(confidences) <= 11:
                return None
            if confidences[5] < 0.3 or confidences[11] < 0.3:
                return None
            dx = keypoints[11][0] - keypoints[5][0]
            dy = keypoints[11][1] - keypoints[5][1]
            angle_rad = math.atan2(dy, dx)
            angle_deg = abs(math.degrees(angle_rad))
            return angle_deg
        except Exception as e:
            return None
    
    def _is_lying_down(self, keypoints, confidences):
        """Check if person is in lying down position"""
        try:
            # Check if we have enough keypoints
            if len(keypoints) < 17 or len(confidences) < 17:
                return False
            
            # Get key body parts with lower confidence threshold
            visible_points = []
            for i in [0, 5, 6, 11, 12]:  # nose, shoulders, hips
                if i < len(keypoints) and confidences[i] > 0.25:
                    visible_points.append(keypoints[i])
            
            if len(visible_points) < 3:
                return False
            
            # Calculate bounding box of visible points
            x_coords = [p[0] for p in visible_points]
            y_coords = [p[1] for p in visible_points]
            
            width = max(x_coords) - min(x_coords)
            height = max(y_coords) - min(y_coords)
            
            # If width is significantly larger than height, person is likely lying down
            if width > 0 and height > 0:
                aspect_ratio = width / height
                if aspect_ratio > 1.5:  # More horizontal than vertical
                    return True
            
            return False
        except:
            return False
    
    def _head_below_body(self, keypoints, confidences):
        """Check if head is below body center (fallen)"""
        try:
            if len(keypoints) < 12 or len(confidences) < 12:
                return False
            
            # Get nose (head) and hip positions
            if confidences[0] > 0.25:  # nose
                head_y = keypoints[0][1]
                
                # Get average hip position
                hip_points = []
                if confidences[11] > 0.25:  # left hip
                    hip_points.append(keypoints[11][1])
                if confidences[12] > 0.25:  # right hip
                    hip_points.append(keypoints[12][1])
                
                if hip_points:
                    avg_hip_y = sum(hip_points) / len(hip_points)
                    # If head is below or very close to hip level
                    if head_y >= avg_hip_y - 30:  # 30 pixel tolerance
                        return True
            
            return False
        except:
            return False
    
    def _draw_pose(self, frame, keypoints, confidences):
        """Draw pose keypoints on frame"""
        try:
            # COCO pose connections
            connections = [
                (5, 6), (5, 7), (6, 8), (7, 9), (8, 10),  # Arms
                (5, 11), (6, 12), (11, 12),  # Torso
                (11, 13), (12, 14), (13, 15), (14, 16)  # Legs
            ]
            
            # Draw keypoints
            for i, (kpt, conf) in enumerate(zip(keypoints, confidences)):
                if conf > 0.25:
                    x, y = int(kpt[0]), int(kpt[1])
                    cv2.circle(frame, (x, y), 4, (0, 255, 0), -1)
            
            # Draw connections
            for start_idx, end_idx in connections:
                if (start_idx < len(keypoints) and end_idx < len(keypoints) and 
                    confidences[start_idx] > 0.25 and confidences[end_idx] > 0.25):
                    
                    start_point = (int(keypoints[start_idx][0]), int(keypoints[start_idx][1]))
                    end_point = (int(keypoints[end_idx][0]), int(keypoints[end_idx][1]))
                    cv2.line(frame, start_point, end_point, (255, 0, 0), 2)
            
        except Exception as e:
            pass

# Fire Detection Model with Roboflow integration
class FireDetectionModel:
    def __init__(self):
        self.local_model = None
        self.roboflow_client = None
        self.enabled = False
        
        # Try to load local YOLO model
        try:
            import torch
            from ultralytics import YOLO
            model_path = "Client-fire-and-smoke/optimized150.pt"
            if os.path.exists(model_path):
                device = "cuda" if torch.cuda.is_available() else "cpu"
                self.local_model = YOLO(model_path)
                if device == "cuda":
                    self.local_model.to(device)
                self.device = device
                print("✅ Local Fire Detection Model loaded")
        except Exception as e:
            print(f"⚠️ Local fire model error: {e}")
        
        # Roboflow disabled for NumPy compatibility
        self.roboflow_client = None
        print("⚠️ Roboflow API disabled for NumPy compatibility")
        
        # Enable if at least one method works
        self.enabled = self.local_model is not None or self.roboflow_client is not None
        if self.enabled:
            print("✅ Fire Detection Model loaded (Local + Roboflow)")
        else:
            print("❌ Fire Detection disabled - no models available")
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        """Detects fire in a single frame for backward compatibility."""
        results = self.detect_batch([frame_data])
        return results[0] if results else None

    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        """Optimized fire detection with batch processing."""
        if not self.enabled or not self.local_model:
            return [None] * len(frame_batch)

        try:
            # Efficient batch frame decoding
            frames = []
            for fd in frame_batch:
                try:
                    image_data = base64.b64decode(fd)
                    nparr = np.frombuffer(image_data, np.uint8)
                    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    if frame is not None:
                        frames.append(frame)
                except:
                    continue
            
            if not frames:
                return [None] * len(frame_batch)
            
            # Optimized batch prediction with proper inference settings
            batch_results = self.local_model.predict(
                frames, 
                conf=0.85, 
                save=False, 
                imgsz=640, 
                device=self.device,
                half=False,
                verbose=False,
                stream=True,
                workers=min(4, psutil.cpu_count())
            )

            detections = []
            for i, results in enumerate(batch_results):
                frame = frames[i]
                best_detection = None
                best_confidence = 0.0

                if hasattr(results, 'boxes') and len(results.boxes) > 0:
                    for box in results.boxes:
                        cls_id = int(box.cls.item())
                        confidence = float(box.conf.item())
                        label = self.local_model.names[cls_id]

                        if confidence > best_confidence:
                            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                            best_confidence = confidence
                            best_detection = {
                                "label": label,
                                "confidence": confidence,
                                "bbox": [x1, y1, x2, y2],
                                "method": "local_yolo"
                            }

                if best_detection and best_confidence > 0.85:
                    output_frame = frame.copy()
                    x1, y1, x2, y2 = best_detection["bbox"]
                    cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(output_frame, f"{best_detection['label']} {best_confidence:.2f}", 
                              (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = f"fire_{timestamp}.jpg"
                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                    cv2.imwrite(image_path, output_frame)

                    _, buffer = cv2.imencode('.jpg', output_frame)
                    frame_b64 = base64.b64encode(buffer).decode()

                    detections.append({
                        "type": "fire_detected",
                        "message": f"🔥 Fire detected with {best_confidence:.2f} confidence using {best_detection['method']}",
                        "confidence": best_confidence,
                        "metadata": {
                            "label": best_detection["label"],
                            "bbox": best_detection["bbox"],
                            "detection_method": best_detection["method"],
                            "timestamp": datetime.now().isoformat(),
                            "image_base64": frame_b64,
                            "image_url": f"/snapshots/{filename}"
                        }
                    })
                else:
                    detections.append(None)

            return detections

        except Exception as e:
            print(f"Fire detection batch error: {e}")
            return [None] * len(frame_batch)

# Crowd Detection Model
class CrowdDetectionModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            self.model = YOLO("yolov8n.pt")
            self.crowd_limit = 3
            self.enabled = True
        except Exception as e:
            print(f"⚠️ YOLOv8 init error: {e}")
            self.enabled = False
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        """Detects crowds in a single frame for backward compatibility."""
        results = self.detect_batch([frame_data])
        return results[0] if results else None

    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        """Optimized crowd detection - single frame processing to prevent crashes"""
        if not self.enabled or not frame_batch:
            return [None] * len(frame_batch)

        # Process only the first frame to prevent memory issues and multiple alerts
        try:
            fd = frame_batch[0]  # Take only first frame
            image_data = base64.b64decode(fd)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return [None]
            
            # Keep original frame for saving
            original_frame = frame.copy()
            # Resize frame to reduce memory usage for detection
            frame = cv2.resize(frame, (320, 240))
            
            # Single frame prediction with memory safety
            people_count = 0
            try:
                results = self.model.predict(
                    frame, 
                    classes=[0],  # Person class only
                    conf=0.3,
                    device='cpu',
                    half=False,
                    verbose=False,
                    imgsz=320  # Small size for memory
                )
                
                for result in results:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            if float(box.conf[0]) > 0.3:
                                people_count += 1
                
                print(f"👥 Frame processed: {people_count} people detected")
                
                # Immediate cleanup to prevent memory leaks
                del results
                
            except Exception as pred_error:
                print(f"YOLO prediction error: {pred_error}")
                people_count = 0
            
            # Only alert when crowd detected (3+ people)
            if people_count >= self.crowd_limit:
                # Save image with crowd detection
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"crowd_{people_count}people_{timestamp}.jpg"
                image_path = os.path.join(SNAPSHOTS_DIR, filename)
                cv2.imwrite(image_path, original_frame)
                
                # Encode frame for alert
                _, buffer = cv2.imencode('.jpg', original_frame)
                frame_b64 = base64.b64encode(buffer).decode()
                
                result = {
                    "type": "crowd_detected",
                    "message": f"Crowd detected: {people_count} people",
                    "confidence": 0.9,
                    "metadata": {
                        "people_count": people_count,
                        "detection_method": "yolo_person_detection",
                        "timestamp": datetime.now().isoformat(),
                        "image_base64": frame_b64,
                        "image_url": f"/snapshots/{filename}"
                    }
                }
                
                # Force cleanup
                import gc
                import torch
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                
                return [result]  # Return single result
            else:
                # No crowd detected, return None (no alert)
                import gc
                gc.collect()
                return [None]
                
        except Exception as e:
            print(f"Crowd detection error: {e}")
            import gc
            gc.collect()
            return [None]

# Parking Analysis Model with Zone Detection
class ParkingAnalysisModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            
            # Use standard YOLOv8 model for vehicle detection
            self.model = YOLO("yolov8n.pt")
            self.parking_zones = {}  # camera_id -> zones
            self.vehicle_classes = [2, 3, 5, 7]  # car, motorcycle, bus, truck
            self.class_names = {2: 'car', 3: 'motorcycle', 5: 'bus', 7: 'truck'}
            self.enabled = True
            print("✅ Parking Analysis Model loaded with YOLOv8")
        except Exception as e:
            print(f"⚠️ Parking Analysis init error: {e}")
            self.enabled = False
    
    def detect(self, frame_data: str, camera_id: str = "default") -> Optional[Dict]:
        results = self.detect_batch([frame_data], camera_id)
        return results[0] if results else None

    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled or not frame_batch:
            return [None] * len(frame_batch)

        try:
            # Process only first frame to prevent memory issues
            frame_data = frame_batch[0]
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return [None]

            # Detect vehicles using YOLOv8
            results = self.model.predict(
                frame,
                classes=self.vehicle_classes,
                conf=0.4,
                device='cpu',
                verbose=False,
                imgsz=640
            )

            # Add debug logging after YOLOv8 prediction
            print(f"🔍 YOLO Results: {len(results)} result objects")
            for i, result in enumerate(results):
                if hasattr(result, 'boxes') and result.boxes is not None:
                    print(f"🔍 Result {i}: {len(result.boxes)} boxes detected")
                    for j, box in enumerate(result.boxes):
                        conf = float(box.conf[0])
                        cls_id = int(box.cls[0])
                        print(f"   Box {j}: class={cls_id}, conf={conf:.3f}")
                else:
                    print(f"🔍 Result {i}: No boxes detected")

            detected_vehicles = []
            
            for result in results:
                if hasattr(result, 'boxes') and result.boxes is not None:
                    for box in result.boxes:
                        if float(box.conf[0]) > 0.4:
                            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                            center_x = (x1 + x2) // 2
                            center_y = (y1 + y2) // 2
                            cls_id = int(box.cls[0])
                            vehicle_type = self.class_names.get(cls_id, 'vehicle')
                            
                            detected_vehicles.append({
                                'type': vehicle_type,
                                'bbox': [x1, y1, x2, y2],
                                'center': [center_x, center_y],
                                'confidence': float(box.conf[0])
                            })

            print(f"🚗 Detected vehicles: {len(detected_vehicles)} (threshold: 0.4)")
            
            if not detected_vehicles:
                return [None]

            # Load zones from database if not in memory
            if camera_id not in self.parking_zones:
                print(f"🔍 ZONE LOADING: Camera {camera_id} not in memory, loading from database...")
                self._load_zones_from_database(camera_id)
            else:
                print(f"🔍 ZONE CACHE: Camera {camera_id} has {len(self.parking_zones[camera_id])} zones in memory")
            
            # Get authorized zones for this camera
            authorized_zones = self.parking_zones.get(camera_id, [])
            print(f"🅿️ Camera {camera_id} has {len(authorized_zones)} authorized zones")
            print(f"🅿️ All parking zones: {list(self.parking_zones.keys())}")
            
            # Classify vehicles by authorized zones
            vehicles_in_authorized_zones = []
            vehicles_outside_authorized_zones = []
            
            for vehicle in detected_vehicles:
                center_x, center_y = vehicle['center']
                in_authorized_zone = False
                print(f"🚗 Vehicle detected at pixel coordinates: ({center_x}, {center_y}) in frame {frame.shape[1]}x{frame.shape[0]}")
                
                # Check if vehicle is in any authorized zone
                for i, zone in enumerate(authorized_zones):
                    zone_points = zone.get('points', zone.get('coordinates', []))
                    zone_type = zone.get('zone_type', 'unknown')
                    print(f"🔍 Zone {i} ({zone_type}): {len(zone_points)} points")
                    
                    # Log first few points for debugging
                    if zone_points:
                        print(f"   First 3 points: {zone_points[:3]}")
                    
                    if self._point_in_polygon_normalized(center_x, center_y, zone_points, frame.shape[1], frame.shape[0]):
                        vehicles_in_authorized_zones.append(vehicle)
                        in_authorized_zone = True
                        print(f"✅ Vehicle is INSIDE authorized zone {i}")
                        break
                    else:
                        print(f"❌ Vehicle is OUTSIDE zone {i}")
                
                if not in_authorized_zone:
                    vehicles_outside_authorized_zones.append(vehicle)
                    print(f"🚨 VIOLATION: Vehicle at ({center_x}, {center_y}) is outside ALL authorized zones")
                else:
                    print(f"✅ AUTHORIZED: Vehicle at ({center_x}, {center_y}) is in authorized zone")
            
            print(f"📊 FINAL Results: {len(vehicles_in_authorized_zones)} authorized, {len(vehicles_outside_authorized_zones)} violations")

            # Create annotated frame with color-coded bounding boxes
            annotated_frame = frame.copy()
            
            # Draw green boxes for vehicles in authorized zones
            for vehicle in vehicles_in_authorized_zones:
                x1, y1, x2, y2 = vehicle['bbox']
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 3)  # Green
                cv2.putText(annotated_frame, f"AUTHORIZED {vehicle['type']}", 
                           (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
            
            # Draw red boxes for vehicles outside authorized zones
            for vehicle in vehicles_outside_authorized_zones:
                x1, y1, x2, y2 = vehicle['bbox']
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 0, 255), 3)  # Red
                cv2.putText(annotated_frame, f"VIOLATION {vehicle['type']}", 
                           (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

            # Generate alerts and data
            alerts = []
            
            # Alert for vehicles outside authorized zones (violations)
            if vehicles_outside_authorized_zones:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"parking_violation_{len(vehicles_outside_authorized_zones)}vehicles_{timestamp}.jpg"
                image_path = os.path.join(SNAPSHOTS_DIR, filename)
                cv2.imwrite(image_path, annotated_frame)  # Save annotated frame
                
                _, buffer = cv2.imencode('.jpg', annotated_frame)
                frame_b64 = base64.b64encode(buffer).decode()
                
                # Record parking violation in database (sync)
                self._record_parking_violation_sync(camera_id, len(vehicles_outside_authorized_zones), filename)
                
                # Save parking events for each vehicle (sync)
                for vehicle in vehicles_outside_authorized_zones:
                    self._save_parking_event_sync({
                        "camera_id": camera_id,
                        "vehicle_id": f"vehicle_{vehicle['center'][0]}_{vehicle['center'][1]}",
                        "event_type": "violation",
                        "vehicle_type": vehicle['type'],
                        "confidence": vehicle['confidence'],
                        "image_url": f"/snapshots/{filename}"
                    })
                
                # Save authorized parking events (sync)
                for i, vehicle in enumerate(vehicles_in_authorized_zones):
                    # Find which zone this vehicle is in
                    vehicle_zone_id = None
                    center_x, center_y = vehicle['center']
                    for j, zone in enumerate(authorized_zones):
                        zone_points = zone.get('points', zone.get('coordinates', []))
                        if len(zone_points) >= 3 and self._point_in_polygon_normalized(center_x, center_y, zone_points, frame.shape[1], frame.shape[0]):
                            vehicle_zone_id = zone.get('zone_id', f'zone_{j}')
                            break
                    
                    self._save_parking_event_sync({
                        "camera_id": camera_id,
                        "vehicle_id": f"vehicle_{vehicle['center'][0]}_{vehicle['center'][1]}",
                        "event_type": "parked",
                        "vehicle_type": vehicle['type'],
                        "confidence": vehicle['confidence'],
                        "zone_id": vehicle_zone_id or "authorized_zone"
                    })
                
                alerts.append({
                    "type": "parking_violation",
                    "message": f"Parking violation: {len(vehicles_outside_authorized_zones)} vehicle(s) parked outside authorized zones",
                    "confidence": 0.9,
                    "metadata": {
                        "vehicle_count": len(vehicles_outside_authorized_zones),
                        "violation_type": "unauthorized_parking",
                        "camera_id": camera_id,
                        "timestamp": datetime.now().isoformat(),
                        "image_base64": frame_b64,
                        "image_url": f"/snapshots/{filename}"
                    }
                })

            # Analytics are now updated automatically via parking events

            return alerts if alerts else [None]
            
        except Exception as e:
            print(f"Parking analysis error: {e}")
            return [None]
    
    def _point_in_polygon(self, x: int, y: int, polygon: List[List[int]]) -> bool:
        """Check if point is inside polygon using ray casting algorithm"""
        if len(polygon) < 3:
            return False
        
        n = len(polygon)
        inside = False
        
        p1x, p1y = polygon[0]
        for i in range(1, n + 1):
            p2x, p2y = polygon[i % n]
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
        
        return inside
    
    def _point_in_polygon_normalized(self, x: int, y: int, polygon: List[List[float]], frame_width: int, frame_height: int) -> bool:
        """Check if point is inside normalized polygon (coordinates 0-1) with edge tolerance"""
        if len(polygon) < 3:
            print(f"   ⚠️ Polygon has less than 3 points: {len(polygon)}")
            return False
        
        # Convert normalized coordinates to pixel coordinates with edge expansion
        pixel_polygon = []
        for i, point in enumerate(polygon):
            if len(point) >= 2:
                # Add small buffer for edge cases - expand zone by 5 pixels on each side
                px = int(point[0] * frame_width)
                py = int(point[1] * frame_height)
                
                # Expand boundaries slightly to handle precision issues
                if point[0] <= 0.05:  # Near left edge
                    px = max(0, px - 10)
                elif point[0] >= 0.95:  # Near right edge  
                    px = min(frame_width, px + 10)
                    
                if point[1] <= 0.05:  # Near top edge
                    py = max(0, py - 10)
                elif point[1] >= 0.95:  # Near bottom edge
                    py = min(frame_height, py + 10)
                
                pixel_polygon.append([px, py])
                if i < 3:  # Log first 3 converted points
                    print(f"   Point {i}: normalized ({point[0]:.3f}, {point[1]:.3f}) -> pixel ({px}, {py})")
        
        print(f"   🎯 Checking point ({x}, {y}) against {len(pixel_polygon)} pixel points")
        result = self._point_in_polygon(x, y, pixel_polygon)
        print(f"   🎯 Point-in-polygon result: {result}")
        return result
    

    
    def _save_parking_event_sync(self, event_data: dict):
        """Save parking event to database synchronously"""
        print(f"💾 Saving parking event: {event_data.get('event_type')} for vehicle {event_data.get('vehicle_id')}")
        try:
            from mongodb_database_sync import save_parking_event_sync
            save_parking_event_sync(event_data)
        except Exception as e:
            print(f"❌ Error saving parking event: {e}")
    
    def _record_parking_violation_sync(self, camera_id: str, violation_count: int, image_filename: str):
        """Record parking violation in database with user tracking (sync)"""
        print(f"📝 Recording parking violation: {violation_count} violations for camera {camera_id}")
        # This is handled by the parking events now, so just log
    
    def set_parking_zones(self, camera_id: str, zones: List[Dict]):
        """Set parking zones for a camera"""
        self.parking_zones[camera_id] = zones
        print(f"✅ Set {len(zones)} parking zones for camera {camera_id}")
        for i, zone in enumerate(zones):
            points = zone.get('points', zone.get('coordinates', []))
            zone_type = zone.get('zone_type', 'unknown')
            print(f"   Zone {i}: {len(points)} points, type: {zone_type}")
            if points:
                print(f"      First point: {points[0]}")
                print(f"      Last point: {points[-1]}")
        print(f"🗂️ Total cameras with zones: {list(self.parking_zones.keys())}")
    
    def refresh_zones_for_camera(self, camera_id: str):
        """Force refresh zones for a specific camera"""
        print(f"🔄 ZONE REFRESH: Forcing zone refresh for camera {camera_id}")
        if camera_id in self.parking_zones:
            del self.parking_zones[camera_id]
        self._load_zones_from_database(camera_id)
    
    def _load_zones_from_database(self, camera_id: str):
        """Load parking zones from database for a camera - improved version"""
        try:
            print(f"🔍 ZONE LOADING: Attempting to load zones for camera {camera_id}")
            
            # Extract base camera ID (remove detection type suffix)
            base_camera_id = camera_id.split('_')[0] if '_' in camera_id else camera_id
            
            # Import and call the sync function
            from mongodb_database_sync import get_parking_zones_sync
            zones = get_parking_zones_sync(base_camera_id)
            
            print(f"🔍 ZONE LOADING: Database returned {len(zones) if zones is not None else 0} zones")
            
            if zones is not None and len(zones) > 0:
                # Validate zone data
                valid_zones = []
                for i, zone in enumerate(zones):
                    coordinates = zone.get('coordinates', [])
                    zone_type = zone.get('zone_type', 'unknown')
                    zone_id = zone.get('zone_id', f'zone_{i}')
                    
                    print(f"🔍 ZONE VALIDATION: Zone {i} - ID: {zone_id}, Type: {zone_type}, Coordinates: {len(coordinates)}")
                    
                    if coordinates and len(coordinates) >= 3:
                        # Ensure coordinates are properly formatted
                        formatted_zone = {
                            'zone_id': zone_id,
                            'name': zone.get('name', f'Zone {i+1}'),
                            'coordinates': coordinates,
                            'zone_type': zone_type,
                            'max_vehicles': zone.get('max_vehicles', 10)
                        }
                        valid_zones.append(formatted_zone)
                        print(f"✅ ZONE VALID: Zone {i} added to valid zones")
                        
                        # Log first few coordinates for debugging
                        if len(coordinates) > 0:
                            print(f"   First coordinate: {coordinates[0]}")
                            if len(coordinates) > 1:
                                print(f"   Second coordinate: {coordinates[1]}")
                    else:
                        print(f"⚠️ ZONE INVALID: Zone {i} has insufficient coordinates ({len(coordinates)})")
                
                if valid_zones:
                    self.parking_zones[camera_id] = valid_zones
                    print(f"✅ ZONE LOADING SUCCESS: Loaded {len(valid_zones)} valid zones for camera {camera_id}")
                    
                    # Log first zone details for verification
                    first_zone = valid_zones[0]
                    print(f"🔍 FIRST ZONE DETAILS: {first_zone.get('zone_id')} - {len(first_zone.get('coordinates', []))} points")
                else:
                    print(f"⚠️ ZONE LOADING: No valid zones found for camera {camera_id}")
                    self.parking_zones[camera_id] = []
            else:
                print(f"⚠️ ZONE LOADING: No zones returned from database for camera {camera_id}")
                self.parking_zones[camera_id] = []
                
        except Exception as e:
            print(f"❌ ZONE LOADING ERROR: Failed to load zones for camera {camera_id}: {e}")
            import traceback
            print(f"❌ ZONE LOADING TRACEBACK: {traceback.format_exc()}")
            self.parking_zones[camera_id] = []
    
    def refresh_zones_for_camera(self, camera_id: str):
        """Force refresh zones for a specific camera"""
        print(f"🔄 ZONE REFRESH: Forcing zone refresh for camera {camera_id}")
        if camera_id in self.parking_zones:
            del self.parking_zones[camera_id]
        self._load_zones_from_database(camera_id)
    
    def cleanup_parking_zones(self, camera_id: str):
        """Clean up parking zones for a camera"""
        if camera_id in self.parking_zones:
            del self.parking_zones[camera_id]
            print(f"🧹 Cleaned up parking zones for camera {camera_id}")
    
    def clear_all_zones(self):
        """Clear all parking zones"""
        self.parking_zones.clear()
        print("🧹 Cleared all parking zones")
    
    def restart_detection_with_new_zones(self, camera_id: str, zones: List[Dict]):
        """Restart detection when zones are changed"""
        try:
            # 1. Clear old zones from cache
            if camera_id in self.parking_zones:
                del self.parking_zones[camera_id]
                print(f"🧹 Cleared old zones for camera {camera_id}")
            
            # 2. Set new zones
            self.parking_zones[camera_id] = zones
            print(f"✅ Updated zones for camera {camera_id}: {len(zones)} zones")
            
            # 3. Signal that detection needs restart
            return True
            
        except Exception as e:
            print(f"❌ Zone restart error: {e}")
            return False

# Loitering Detection Model with fallback mode
class LoiteringDetectionModel:
    def __init__(self):
        self.enabled = False
        self.fallback_mode = True
        self.tracker = None
        self.person_positions = {}
        self.loiter_threshold = 30  # seconds
        self.last_alerts = {}
        self.alert_cooldown = 60  # seconds
        
        try:
            # Try to import DeepSort
            from deep_sort_realtime.deepsort_tracker import DeepSort
            self.tracker = DeepSort(max_age=30)
            self.fallback_mode = False
            self.enabled = True
            print("✅ Loitering Detection initialized with DeepSort")
        except ImportError:
            print("⚠️ DeepSort not available for loitering detection: No module named 'deep_sort_realtime'")
            # Fallback to simple position tracking
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO("yolov8n.pt")
                self.enabled = True
                print("✅ Loitering Detection initialized in fallback mode")
            except Exception as e:
                print(f"❌ Loitering detection failed: {e}")
                self.enabled = False
    
    def detect(self, frame_data: str) -> Optional[Dict]:
        results = self.detect_batch([frame_data])
        return results[0] if results else None
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled or not frame_batch:
            return [None] * len(frame_batch)
        
        try:
            # Process only first frame to prevent memory issues
            frame_data = frame_batch[0]
            image_data = base64.b64decode(frame_data)
            nparr = np.frombuffer(image_data, np.uint8)
            frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            if frame is None:
                return [None]
            
            current_time = time.time()
            
            if self.fallback_mode:
                # Simple fallback detection
                results = self.yolo_model.predict(
                    frame,
                    classes=[0],  # Person class
                    conf=0.4,
                    device='cpu',
                    verbose=False
                )
                
                detected_persons = []
                for result in results:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            if float(box.conf[0]) > 0.4:
                                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                                center_x = (x1 + x2) // 2
                                center_y = (y1 + y2) // 2
                                detected_persons.append({
                                    'center': (center_x, center_y),
                                    'bbox': [x1, y1, x2, y2],
                                    'confidence': float(box.conf[0])
                                })
                
                # Simple loitering detection based on position persistence
                for i, person in enumerate(detected_persons):
                    person_id = f"person_{i}"
                    center = person['center']
                    
                    if person_id not in self.person_positions:
                        self.person_positions[person_id] = {
                            'first_seen': current_time,
                            'last_position': center,
                            'position_history': [center]
                        }
                    else:
                        # Check if person is still in similar position
                        last_pos = self.person_positions[person_id]['last_position']
                        distance = ((center[0] - last_pos[0])**2 + (center[1] - last_pos[1])**2)**0.5
                        
                        if distance < 50:  # Within 50 pixels
                            time_in_area = current_time - self.person_positions[person_id]['first_seen']
                            
                            if time_in_area > self.loiter_threshold:
                                # Check cooldown
                                last_alert = self.last_alerts.get(person_id, 0)
                                if current_time - last_alert > self.alert_cooldown:
                                    self.last_alerts[person_id] = current_time
                                    
                                    # Save image
                                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                    filename = f"loitering_{person_id}_{timestamp}.jpg"
                                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                                    cv2.imwrite(image_path, frame)
                                    
                                    _, buffer = cv2.imencode('.jpg', frame)
                                    frame_b64 = base64.b64encode(buffer).decode()
                                    
                                    return [{
                                        "type": "loitering_detected",
                                        "message": f"Loitering detected: Person in area for {time_in_area:.1f} seconds",
                                        "confidence": person['confidence'],
                                        "metadata": {
                                            "person_id": person_id,
                                            "time_in_area": time_in_area,
                                            "detection_method": "fallback_position_tracking",
                                            "timestamp": datetime.now().isoformat(),
                                            "image_base64": frame_b64,
                                            "image_url": f"/snapshots/{filename}"
                                        }
                                    }]
                        else:
                            # Person moved, reset tracking
                            self.person_positions[person_id] = {
                                'first_seen': current_time,
                                'last_position': center,
                                'position_history': [center]
                            }
                
                return [None]
            
            else:
                # DeepSort tracking (if available)
                # This would be implemented with proper tracking
                return [None]
                
        except Exception as e:
            print(f"Loitering detection error: {e}")
            return [None]

# Optimized Detection Model Manager
class DetectionModelManager:
    def __init__(self):
        print("🔄 Initializing optimized detection model manager (True Lazy Loading)...")
        self.models = {}
        import torch
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.use_half_precision = torch.cuda.is_available()
        
        if torch.cuda.is_available():
            print(f"⚡ GPU acceleration enabled: {torch.cuda.get_device_name(0)}")
        else:
            print("💻 Using CPU processing")
            
        self._model_initializers = {
            "anpr": lambda: ANPRModel(),
            "worker_time_tracking": lambda: WorkerTimeModel(),
            "fall_detection": lambda: FallDetectionModel(),
            "fire_detection": lambda: FireDetectionModel(),
            "crowd_detection": lambda: CrowdDetectionModel(),
            "parking_analysis": lambda: ParkingAnalysisModel(),
            "loitering_detection": lambda: LoiteringDetectionModel(),
            "theft_detection": lambda: TheftDetectionModel(),
            "enhanced_loitering": lambda: EnhancedLoiteringDetectionModel(),
            "intrusion_detection": lambda: GeneralIntrusionDetectionModel(),
            "zone_intrusion_detection": lambda: IntrusionDetectionModel(),
        }
        
        # Restricted Area is special, it already exists as a global instance
        try:
            from restricted_area_ph_detection import restricted_area_ph_detector
            self.models["restricted_area_ph"] = restricted_area_ph_detector
        except Exception as e:
            print(f"⚠️ Restricted Area - PH registration error: {e}")

        # Start loading intrusion configs in background WITHOUT blocking __init__
        import threading
        threading.Thread(target=self._load_all_intrusion_configs, daemon=True).start()
        print("✅ Detection Manager ready (Models will load on first request)")

    def _get_model(self, detection_type: str):
        normalized_type = detection_type.replace("-", "_")
        
        if normalized_type in self.models:
            return self.models[normalized_type]
            
        if normalized_type in self._model_initializers:
            print(f"⏳ Lazy loading model for '{normalized_type}'...")
            import time
            start_time = time.time()
            try:
                model_instance = self._model_initializers[normalized_type]()
                self.models[normalized_type] = model_instance
                print(f"✅ Loaded '{normalized_type}' in {time.time() - start_time:.2f}s")
                return model_instance
            except Exception as e:
                print(f"❌ Error lazy loading '{normalized_type}': {e}")
                self.models[normalized_type] = None
                return None
        
        # Check if it was restricted-area-ph which might have been normalized
        if normalized_type == "restricted_area_ph" and "restricted_area_ph" in self.models:
            return self.models["restricted_area_ph"]

        print(f"⚠️ Unknown detection type requested: {normalized_type}")
        return None

    def _load_all_intrusion_configs(self):
        """Load intrusion configurations in background to facilitate fast startup"""
        try:
            import asyncio
            import time
            from mongodb_database import mongo_db
            
            # Wait a few seconds for database initialization maybe?
            # Actually, mongo_db is a global instance, it should be fine but the loop might not be ready.
            # We'll use a local loop to fetch then apply.
            
            def run_load_all():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(mongo_db.get_all_intrusion_configs())
                except:
                    return None
                finally:
                    new_loop.close()
            
            configs = run_load_all()
            if configs:
                # This will trigger lazy load of intrusion_detection if not yet loaded
                intrusion_model = self._get_model("intrusion_detection")
                if intrusion_model and hasattr(intrusion_model, '_apply_config_without_save'):
                    for config in configs:
                        camera_id = config.get("camera_id")
                        if camera_id:
                            intrusion_model._apply_config_without_save(camera_id, config)
                    print(f"✅ Applied {len(configs)} intrusion detection config(s) from DB (Async Background)")
        except Exception as e:
            # Silent fail for background init to keep it clean
            pass
            
    def detect_batch(self, detection_type: str, frame_batch: list, camera_id: str = "default"):
        from typing import List, Optional, Dict
        normalized_type = detection_type.replace("-", "_")
        model = self._get_model(normalized_type)
        if not model:
            return [None] * len(frame_batch)
        if not getattr(model, 'enabled', True):
            return [None] * len(frame_batch)
            
        if normalized_type == "restricted_area_ph":
            results = []
            for frame_data in frame_batch:
                result = model.detect(frame_data, camera_id)
                results.append(result)
            return results
        
        max_batch_size = self._get_optimal_batch_size(normalized_type)
        if len(frame_batch) > max_batch_size:
            results = []
            for i in range(0, len(frame_batch), max_batch_size):
                chunk = frame_batch[i:i + max_batch_size]
                if hasattr(model, 'detect_batch'):
                    chunk_results = model.detect_batch(chunk, camera_id)
                else:
                    chunk_results = [model.detect(frame) for frame in chunk]
                results.extend(chunk_results)
            return results
        else:
            if hasattr(model, 'detect_batch'):
                return model.detect_batch(frame_batch, camera_id)
            else:
                return [model.detect(frame) for frame in frame_batch]

    def _get_optimal_batch_size(self, model_type: str) -> int:
        import torch
        if not torch.cuda.is_available():
            return 8
        gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
        batch_sizes = {
            'fall_detection': min(32, int(gpu_memory_gb * 4)),
            'fire_detection': min(64, int(gpu_memory_gb * 8)),
            'crowd_detection': min(48, int(gpu_memory_gb * 6)),
            'anpr': min(24, int(gpu_memory_gb * 3)),
            'worker_time_tracking': min(24, int(gpu_memory_gb * 3))
        }
        return batch_sizes.get(model_type, min(16, int(gpu_memory_gb * 2)))

    def get_available_models(self) -> list:
        from typing import List
        available = []
        for name, model in self.models.items():
            if model and getattr(model, 'enabled', True):
                available.append(name)
        for name in self._model_initializers.keys():
            if name not in self.models:
                available.append(name)
        return sorted(list(set(available)))

# Theft Detection Model - Behavior analysis for suspicious activities in store rooms
class TheftDetectionModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            import os
            
            # Load custom trained model for theft behavior detection
            model_path = "models/theft_detection/shoplifting_wights.pt"
            if not os.path.exists(model_path):
                print(f"⚠️ Model not found at {model_path}")
                self.enabled = False
                return
            
            self.model = YOLO(model_path)
            device = "cuda" if torch.cuda.is_available() else "cpu"
            self.model.to(device)
            self.device = device
            self.enabled = True
            print("✅ Theft Detection Model loaded with behavior analysis")
        except Exception as e:
            print(f"⚠️ Theft detection error: {e}")
            self.enabled = False
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        try:
            results = []
            for frame_data in frame_batch:
                # Decode frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    results.append(None)
                    continue
                
                # Run behavior detection
                detections = self.model.predict(frame, conf=0.5, verbose=False)
                
                theft_detected = False
                
                for result in detections:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            conf = float(box.conf[0])
                            cls_id = int(box.cls[0])
                            
                            # Class 1: Theft behavior detected
                            if cls_id == 1 and conf > 0.5:
                                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                                
                                # Save snapshot
                                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                filename = f"theft_{timestamp}_{camera_id}.jpg"
                                image_path = os.path.join(SNAPSHOTS_DIR, filename)
                                cv2.imwrite(image_path, frame)
                                
                                # Encode frame
                                _, buffer = cv2.imencode('.jpg', frame)
                                frame_b64 = base64.b64encode(buffer).decode()
                                
                                results.append({
                                    "type": "theft_detected",
                                    "message": f"Theft behavior detected with {conf*100:.1f}% confidence",
                                    "confidence": conf,
                                    "metadata": {
                                        "behavior_class": "theft_behavior",
                                        "detection_method": "yolo_behavior_analysis",
                                        "person_bbox": [x1, y1, x2, y2],
                                        "timestamp": datetime.now().isoformat(),
                                        "image_base64": frame_b64,
                                        "image_url": f"/snapshots/{filename}"
                                    }
                                })
                                theft_detected = True
                                break
                            
                            # Class 0: Normal behavior (confidence > 0.8)
                            elif cls_id == 0 and conf > 0.8:
                                # Normal behavior detected, no alert needed
                                pass
                
                if not theft_detected:
                    results.append(None)
            
            return results
            
        except Exception as e:
            print(f"Theft detection error: {e}")
            return [None] * len(frame_batch)

# Enhanced Loitering Detection Model - Improved person idle detection
class EnhancedLoiteringDetectionModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            self.model = YOLO("yolov8n.pt")
            self.model.to("cpu")  # CPU optimized
            self.person_positions = {}
            self.last_seen_times = {}
            self.loiter_threshold = 120  # 2 minutes
            self.duplicate_timeout = 60
            self.enabled = True
            print("✅ Enhanced Loitering Detection Model loaded")
        except Exception as e:
            print(f"⚠️ Enhanced loitering detection error: {e}")
            self.enabled = False
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        try:
            results = []
            for frame_data in frame_batch:
                # Decode frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    results.append(None)
                    continue
                
                # Detect persons only
                detections = self.model.predict(frame, classes=[0], conf=0.4, verbose=False)
                
                current_time = time.time()
                loitering_detected = False
                
                for result in detections:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            conf = float(box.conf[0])
                            if conf < 0.4:
                                continue
                                
                            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                            center = ((x1 + x2) // 2, (y1 + y2) // 2)
                            person_id = f"person_{center[0]//50}_{center[1]//50}"  # Grid-based ID
                            
                            if person_id not in self.person_positions:
                                self.person_positions[person_id] = {
                                    'first_seen': current_time,
                                    'last_position': center,
                                    'last_alert': 0
                                }
                            else:
                                # Check if person is still in similar position
                                last_pos = self.person_positions[person_id]['last_position']
                                distance = ((center[0] - last_pos[0])**2 + (center[1] - last_pos[1])**2)**0.5
                                
                                if distance < 100:  # Within 100 pixels (stationary)
                                    time_in_area = current_time - self.person_positions[person_id]['first_seen']
                                    last_alert = self.person_positions[person_id]['last_alert']
                                    
                                    if (time_in_area > self.loiter_threshold and 
                                        current_time - last_alert > self.duplicate_timeout):
                                        
                                        self.person_positions[person_id]['last_alert'] = current_time
                                        
                                        # Save snapshot
                                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                                        filename = f"loitering_{timestamp}_{camera_id}.jpg"
                                        image_path = os.path.join(SNAPSHOTS_DIR, filename)
                                        cv2.imwrite(image_path, frame)
                                        
                                        # Encode frame
                                        _, buffer = cv2.imencode('.jpg', frame)
                                        frame_b64 = base64.b64encode(buffer).decode()
                                        
                                        results.append({
                                            "type": "loitering_detected",
                                            "message": f"Loitering detected: Person stationary for {time_in_area:.1f} seconds",
                                            "confidence": conf,
                                            "metadata": {
                                                "person_id": person_id,
                                                "time_in_area": time_in_area,
                                                "detection_method": "enhanced_position_tracking",
                                                "timestamp": datetime.now().isoformat(),
                                                "image_base64": frame_b64,
                                                "image_url": f"/snapshots/{filename}"
                                            }
                                        })
                                        loitering_detected = True
                                        break
                                else:
                                    # Person moved, reset tracking
                                    self.person_positions[person_id] = {
                                        'first_seen': current_time,
                                        'last_position': center,
                                        'last_alert': 0
                                    }
                
                if not loitering_detected:
                    results.append(None)
            
            return results
            
        except Exception as e:
            print(f"Enhanced loitering detection error: {e}")
            return [None] * len(frame_batch)

# General Intrusion Detection Model - After-hours person detection without zones
class GeneralIntrusionDetectionModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            import pytz
            self.model = YOLO("yolov8n.pt")
            self.model.to("cpu")  # CPU optimized
            
            # Per-camera configurations
            self.camera_configs = {}  # camera_id -> config dict
            
            self.last_alerts = {}
            self.alert_cooldown = 30  # 30 seconds between alerts
            self.enabled = True
            
            print("✅ General Intrusion Detection Model loaded with timezone support")
        except Exception as e:
            print(f"⚠️ General intrusion detection error: {e}")
            self.enabled = False
    
    def configure_camera_schedule(self, camera_id: str, config: dict):
        """Configure office hours and timezone for a specific camera"""
        try:
            import pytz
            
            # Validate and set timezone
            timezone_str = config.get('timezone', 'UTC')
            try:
                timezone = pytz.timezone(timezone_str)
            except:
                print(f"⚠️ Invalid timezone {timezone_str}, using UTC")
                timezone = pytz.timezone('UTC')
            
            camera_config = {
                'timezone': timezone,
                'office_start_hour': config.get('office_start_hour', 8),
                'office_end_hour': config.get('office_end_hour', 18),
                'weekend_detection': config.get('weekend_detection', True),
                'holiday_detection': config.get('holiday_detection', True),
                'custom_holidays': config.get('custom_holidays', [])
            }
            
            self.camera_configs[camera_id] = camera_config
            print(f"✅ Configured general intrusion detection for camera {camera_id}")
            
        except Exception as e:
            print(f"❌ Error configuring camera schedule: {e}")
    
    def is_after_hours(self, camera_id: str = "default") -> tuple:
        """Check if current time is after office hours for the camera"""
        try:
            from datetime import datetime
            import pytz
            
            # Get camera-specific config or use defaults
            if camera_id in self.camera_configs:
                config = self.camera_configs[camera_id]
                timezone = config['timezone']
                office_start = config['office_start_hour']
                office_end = config['office_end_hour']
                weekend_detection = config['weekend_detection']
                holiday_detection = config['holiday_detection']
                custom_holidays = config.get('custom_holidays', [])
            else:
                timezone = pytz.timezone('UTC')
                office_start = 8
                office_end = 18
                weekend_detection = True
                holiday_detection = True
                custom_holidays = []
            
            # Get current time in the camera's timezone
            utc_now = datetime.now(pytz.UTC)
            local_time = utc_now.astimezone(timezone)
            current_hour = local_time.hour
            current_weekday = local_time.weekday()
            current_date = local_time.date().isoformat()
            
            # Check if it's a weekend
            is_weekend = current_weekday >= 5
            
            # Check if it's a custom holiday
            is_holiday = current_date in custom_holidays
            
            # Determine if detection should be active
            after_hours = False
            reason = ""
            
            if is_holiday and holiday_detection:
                after_hours = True
                reason = f"Holiday ({current_date})"
            elif is_weekend and weekend_detection:
                after_hours = True
                reason = f"Weekend ({['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][current_weekday]})"
            elif not is_weekend and not is_holiday:
                if current_hour < office_start or current_hour >= office_end:
                    after_hours = True
                    reason = f"After office hours ({current_hour:02d}:00, office: {office_start:02d}:00-{office_end:02d}:00)"
            
            return after_hours, reason, local_time
            
        except Exception as e:
            print(f"❌ Error checking after hours: {e}")
            current_hour = datetime.now().hour
            is_after_hours = current_hour >= 21 or current_hour < 6
            return is_after_hours, f"Fallback check ({current_hour:02d}:00)", datetime.now()
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        try:
            # Check if we're in after-hours period
            is_after_hours, reason, local_time = self.is_after_hours(camera_id)
            
            if not is_after_hours:
                return [None] * len(frame_batch)  # Skip detection during office hours
            
            results = []
            current_time = time.time()
            
            for frame_data in frame_batch:
                # Decode frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    results.append(None)
                    continue
                
                # Detect persons only
                detections = self.model.predict(frame, classes=[0], conf=0.85, verbose=False)
                
                person_detected = False
                
                for result in detections:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            conf = float(box.conf[0])
                            if conf < 0.85:
                                continue
                            
                            person_detected = True
                            break
                    if person_detected:
                        break
                
                if person_detected:
                    # Check cooldown
                    last_alert = self.last_alerts.get(camera_id, 0)
                    if current_time - last_alert < self.alert_cooldown:
                        results.append(None)
                        continue
                    
                    self.last_alerts[camera_id] = current_time
                    
                    # Save snapshot
                    timestamp = local_time.strftime("%Y%m%d_%H%M%S")
                    filename = f"general_intrusion_{timestamp}_{camera_id}.jpg"
                    image_path = os.path.join(SNAPSHOTS_DIR, filename)
                    cv2.imwrite(image_path, frame)
                    
                    # Encode frame
                    _, buffer = cv2.imencode('.jpg', frame)
                    frame_b64 = base64.b64encode(buffer).decode()
                    
                    results.append({
                        "type": "general_intrusion_detected",
                        "message": f"General intrusion detected: Person detected during {reason} at {local_time.strftime('%H:%M %Z')}",
                        "confidence": conf,
                        "metadata": {
                            "detection_reason": reason,
                            "local_time": local_time.isoformat(),
                            "timezone": str(local_time.tzinfo),
                            "detection_method": "general_intrusion_detection",
                            "timestamp": datetime.now().isoformat(),
                            "image_base64": frame_b64,
                            "image_url": f"/snapshots/{filename}"
                        }
                    })
                else:
                    results.append(None)
            
            return results
            
        except Exception as e:
            print(f"General intrusion detection error: {e}")
            return [None] * len(frame_batch)

# Zone-Based Intrusion Detection Model - After-hours person detection with timezone support
class IntrusionDetectionModel:
    def __init__(self):
        try:
            from ultralytics import YOLO
            import pytz
            self.model = YOLO("yolov8n.pt")
            self.model.to("cpu")  # CPU optimized
            
            # Default configuration - can be updated via API
            self.timezone = pytz.timezone('UTC')  # Default timezone
            self.office_start_hour = 8   # 8 AM office start
            self.office_end_hour = 18    # 6 PM office end
            self.weekend_detection = True  # Detect on weekends
            self.holiday_detection = True  # Detect on holidays
            
            # Per-camera configurations
            self.camera_configs = {}  # camera_id -> config dict
            self.camera_zones = {}  # camera_id -> safe zone polygon points
            
            self.last_alerts = {}
            self.alert_cooldown = 30  # 30 seconds between alerts
            self.enabled = True
            
            # Load existing zones from database
            self._load_all_zones()
            
            print("✅ Intrusion Detection Model loaded with timezone and zone support")
            print(f"🕐 Default office hours: {self.office_start_hour}:00 - {self.office_end_hour}:00 ({self.timezone})")
        except Exception as e:
            print(f"⚠️ Intrusion detection error: {e}")
            self.enabled = False
    
    def configure_camera_schedule(self, camera_id: str, config: dict):
        """Configure office hours and timezone for a specific camera"""
        try:
            import pytz
            
            # Validate and set timezone
            timezone_str = config.get('timezone', 'UTC')
            try:
                timezone = pytz.timezone(timezone_str)
            except:
                print(f"⚠️ Invalid timezone {timezone_str}, using UTC")
                timezone = pytz.timezone('UTC')
            
            camera_config = {
                'timezone': timezone,
                'office_start_hour': config.get('office_start_hour', 8),
                'office_end_hour': config.get('office_end_hour', 18),
                'weekend_detection': config.get('weekend_detection', True),
                'holiday_detection': config.get('holiday_detection', True),
                'custom_holidays': config.get('custom_holidays', [])  # List of date strings
            }
            
            self.camera_configs[camera_id] = camera_config
            print(f"✅ Configured intrusion detection for camera {camera_id}:")
            print(f"   Timezone: {timezone_str}")
            print(f"   Office hours: {camera_config['office_start_hour']}:00 - {camera_config['office_end_hour']}:00")
            print(f"   Weekend detection: {camera_config['weekend_detection']}")
            
            # Save configuration to database for persistence
            self._save_config_to_database(camera_id, config)
            
        except Exception as e:
            print(f"❌ Error configuring camera schedule: {e}")
    
    def _save_config_to_database(self, camera_id: str, config: dict):
        """Save intrusion detection configuration to database"""
        try:
            import asyncio
            import threading
            from mongodb_database import mongo_db
            
            def run_save():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(mongo_db.save_intrusion_config(camera_id, config))
                finally:
                    new_loop.close()
            
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_save)
                future.result(timeout=5)
        except Exception as e:
            print(f"❌ Error saving intrusion config to database: {e}")
    
    def _load_config_from_database(self, camera_id: str):
        """Load intrusion detection configuration from database"""
        try:
            # Use direct pymongo connection to avoid async issues
            import pymongo
            import os
            from dotenv import load_dotenv
            
            # MongoDB connection details from environment
            load_dotenv('.env.production')
            MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
            
            # Create synchronous MongoDB client
            client = pymongo.MongoClient(MONGODB_URL)
            db = client[DATABASE_NAME]
            
            # Extract base camera ID (remove detection type suffix)
            base_camera_id = camera_id.split('_')[0] if '_' in camera_id else camera_id
            print(f"🔍 Loading config: camera_id='{camera_id}' -> base_camera_id='{base_camera_id}'")
            
            # Query intrusion config using base camera ID
            config_doc = db.intrusion_configs.find_one({"camera_id": base_camera_id})
            
            if config_doc:
                config = {
                    "timezone": config_doc.get("timezone", "UTC"),
                    "office_start_hour": config_doc.get("office_start_hour", 8),
                    "office_end_hour": config_doc.get("office_end_hour", 18),
                    "weekend_detection": config_doc.get("weekend_detection", True),
                    "holiday_detection": config_doc.get("holiday_detection", True),
                    "custom_holidays": config_doc.get("custom_holidays", [])
                }
                # Apply loaded configuration without saving again
                self._apply_config_without_save(camera_id, config)
                print(f"✅ Intrusion config loaded from database for camera {camera_id}")
                client.close()
                return True
            else:
                print(f"⚠️ No intrusion config found in database for camera {camera_id}")
                client.close()
                return False
        except Exception as e:
            print(f"❌ Error loading intrusion config from database: {e}")
            return False
    
    def _apply_config_without_save(self, camera_id: str, config: dict):
        """Apply configuration without saving to database (to avoid recursion)"""
        try:
            import pytz
            
            # Validate and set timezone
            timezone_str = config.get('timezone', 'UTC')
            try:
                timezone = pytz.timezone(timezone_str)
            except:
                print(f"⚠️ Invalid timezone {timezone_str}, using UTC")
                timezone = pytz.timezone('UTC')
            
            camera_config = {
                'timezone': timezone,
                'office_start_hour': config.get('office_start_hour', 8),
                'office_end_hour': config.get('office_end_hour', 18),
                'weekend_detection': config.get('weekend_detection', True),
                'holiday_detection': config.get('holiday_detection', True),
                'custom_holidays': config.get('custom_holidays', [])
            }
            
            self.camera_configs[camera_id] = camera_config
            print(f"✅ Applied intrusion detection config for camera {camera_id} from database")
            
        except Exception as e:
            print(f"❌ Error applying camera config: {e}")
    
    def set_intrusion_zone(self, camera_id: str, polygon_points: List[List[float]]):
        """Set intrusion zone for intrusion detection"""
        if len(polygon_points) < 3:
            raise ValueError("Intrusion zone polygon needs at least 3 points")
        
        self.camera_zones[camera_id] = polygon_points
        self._save_zone_to_db(camera_id, polygon_points)
        print(f"✅ Intrusion zone set for camera {camera_id}: {len(polygon_points)} points")
    
    def get_intrusion_zone(self, camera_id: str) -> Optional[List[List[float]]]:
        """Get intrusion zone for a camera"""
        return self.camera_zones.get(camera_id)
    
    def _save_zone_to_db(self, camera_id: str, polygon_points: List[List[float]]):
        """Save intrusion zone to database"""
        try:
            from mongodb_database_sync import save_intrusion_zone_sync
            save_intrusion_zone_sync(camera_id, polygon_points)
        except Exception as e:
            print(f"❌ Failed to save intrusion zone: {e}")
    
    def _load_all_zones(self):
        """Load all intrusion zones from database on startup"""
        try:
            from mongodb_database_sync import get_intrusion_zones_sync
            import pymongo
            
            # Get all cameras with intrusion zones
            import os
            from dotenv import load_dotenv
            load_dotenv('.env.production')
            MONGODB_URL = os.getenv('MONGO_URL', 'mongodb://localhost:27017/csense_production_db')
            DATABASE_NAME = os.getenv('DATABASE_NAME', 'csense_production_db')
            client = pymongo.MongoClient(MONGODB_URL)
            db = client[DATABASE_NAME]
            
            zones = db.intrusion_zones.find({})
            for zone in zones:
                camera_id = zone["camera_id"]
                polygon_points = zone["polygon_points"]
                self.camera_zones[camera_id] = polygon_points
                print(f"📍 Loaded intrusion zone for camera {camera_id}: {len(polygon_points)} points")
            
            client.close()
        except Exception as e:
            print(f"⚠️ Failed to load intrusion zones from database: {e}")
    
    def _is_inside_polygon(self, point, polygon):
        """Check if a point is inside the polygon"""
        return cv2.pointPolygonTest(np.array(polygon, np.int32), point, False) >= 0
    

    
    def is_after_hours(self, camera_id: str = "default") -> tuple:
        """Check if current time is after office hours for the camera"""
        try:
            from datetime import datetime
            import pytz
            
            # Get camera-specific config or use defaults
            if camera_id in self.camera_configs:
                config = self.camera_configs[camera_id]
                timezone = config['timezone']
                office_start = config['office_start_hour']
                office_end = config['office_end_hour']
                weekend_detection = config['weekend_detection']
                holiday_detection = config['holiday_detection']
                custom_holidays = config.get('custom_holidays', [])
            else:
                timezone = self.timezone
                office_start = self.office_start_hour
                office_end = self.office_end_hour
                weekend_detection = self.weekend_detection
                holiday_detection = self.holiday_detection
                custom_holidays = []
            
            # Get current time in the camera's timezone
            utc_now = datetime.now(pytz.UTC)
            local_time = utc_now.astimezone(timezone)
            current_hour = local_time.hour
            current_weekday = local_time.weekday()  # 0=Monday, 6=Sunday
            current_date = local_time.date().isoformat()
            
            # Check if it's a weekend
            is_weekend = current_weekday >= 5  # Saturday=5, Sunday=6
            
            # Check if it's a custom holiday
            is_holiday = current_date in custom_holidays
            
            # Determine if detection should be active
            after_hours = False
            reason = ""
            
            # FIXED: Holiday detection should work for full day
            if is_holiday and holiday_detection:
                after_hours = True
                reason = f"Holiday ({current_date})"
            elif is_weekend and weekend_detection:
                after_hours = True
                reason = f"Weekend ({['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][current_weekday]})"
            elif not is_weekend and not is_holiday:
                # Regular weekday - check office hours
                if current_hour < office_start or current_hour >= office_end:
                    after_hours = True
                    reason = f"After office hours ({current_hour:02d}:00, office: {office_start:02d}:00-{office_end:02d}:00)"
            
            return after_hours, reason, local_time
            
        except Exception as e:
            print(f"❌ Error checking after hours: {e}")
            # Fallback to simple hour check
            current_hour = datetime.now().hour
            is_after_hours = current_hour >= 21 or current_hour < 6
            return is_after_hours, f"Fallback check ({current_hour:02d}:00)", datetime.now()
    
    def reload_config_from_db(self, camera_id: str):
        """Force reload config from database - called when detection starts"""
        try:
            # Clear existing config
            if camera_id in self.camera_configs:
                del self.camera_configs[camera_id]
                print(f"🔄 Cleared existing config for camera {camera_id}")
            # Load fresh from DB
            success = self._load_config_from_database(camera_id)
            if success:
                print(f"✅ Reloaded intrusion config from DB for camera {camera_id}")
            else:
                print(f"⚠️ No intrusion config found in DB for camera {camera_id}")
        except Exception as e:
            print(f"❌ Error reloading config for camera {camera_id}: {e}")
    
    def clear_config_cache(self, camera_id: str):
        """Clear cached config - called when detection stops"""
        if camera_id in self.camera_configs:
            del self.camera_configs[camera_id]
            print(f"🧹 Cleared intrusion config cache for camera {camera_id}")
        else:
            print(f"ℹ️ No cached config to clear for camera {camera_id}")
    
    def detect_batch(self, frame_batch: List[str], camera_id: str = "default") -> List[Optional[Dict]]:
        if not self.enabled:
            return [None] * len(frame_batch)
        
        try:
            # Always ensure config is loaded (but don't reload if already in memory during processing)
            if camera_id not in self.camera_configs:
                self._load_config_from_database(camera_id)
            
            # Check if we're in after-hours period using timezone-aware logic
            is_after_hours, reason, local_time = self.is_after_hours(camera_id)
            
            # 🇦🇺 Australian timezone logging
            config = self.camera_configs.get(camera_id, {})
            timezone_str = str(config.get('timezone', 'UTC'))
            if timezone_str.startswith('Australia/'):
                print(f"🇦🇺 Australian Time Check - Camera {camera_id}: {local_time.strftime('%Y-%m-%d %H:%M:%S %Z')} - Detection {'ACTIVE' if is_after_hours else 'INACTIVE'} ({reason})")
            
            if not is_after_hours:
                return [None] * len(frame_batch)  # Skip detection during office hours
            
            results = []
            current_time = time.time()
            
            for frame_data in frame_batch:
                # Decode frame
                image_data = base64.b64decode(frame_data)
                nparr = np.frombuffer(image_data, np.uint8)
                frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if frame is None:
                    results.append(None)
                    continue
                
                h, w = frame.shape[:2]
                
                # Get safe zone for this camera
                safe_zone = self.camera_zones.get(camera_id)
                safe_zone_polygon = None
                if safe_zone:
                    safe_zone_polygon = [(int(x * w), int(y * h)) for x, y in safe_zone]
                
                # Detect persons only
                detections = self.model.predict(frame, classes=[0], conf=0.85, verbose=False)
                
                intrusion_detected = False
                
                for result in detections:
                    if hasattr(result, 'boxes') and result.boxes is not None:
                        for box in result.boxes:
                            conf = float(box.conf[0])
                            if conf < 0.85:
                                continue
                            
                            # Get person center point
                            x1, y1, x2, y2 = map(int, box.xyxy[0][:4])
                            cx = (x1 + x2) // 2
                            cy = y2  # Bottom of bounding box
                            
                            # Zone-based intrusion detection
                            is_intrusion = False
                            if safe_zone_polygon:
                                # If person is INSIDE intrusion zone, it's an intrusion
                                is_intrusion = self._is_inside_polygon((cx, cy), safe_zone_polygon)
                            else:
                                # No zone defined, any person detection is intrusion
                                is_intrusion = True
                            
                            if is_intrusion:
                                # Check cooldown
                                last_alert = self.last_alerts.get(camera_id, 0)
                                if current_time - last_alert < self.alert_cooldown:
                                    continue
                                
                                self.last_alerts[camera_id] = current_time
                                
                                # Create annotated frame
                                output_frame = frame.copy()
                                if safe_zone_polygon:
                                    cv2.polylines(output_frame, [np.array(safe_zone_polygon, np.int32)], True, (255, 165, 0), 3)
                                    cv2.putText(output_frame, "INTRUSION ZONE", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 165, 0), 2)
                                
                                # Highlight intruder
                                cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 0, 255), 3)
                                cv2.putText(output_frame, "INTRUSION!", (x1, y1 - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
                                
                                # Save snapshot
                                timestamp = local_time.strftime("%Y%m%d_%H%M%S")
                                filename = f"intrusion_{timestamp}_{camera_id}.jpg"
                                image_path = os.path.join(SNAPSHOTS_DIR, filename)
                                cv2.imwrite(image_path, output_frame)
                                
                                # Encode frame
                                _, buffer = cv2.imencode('.jpg', output_frame)
                                frame_b64 = base64.b64encode(buffer).decode()
                                
                                zone_info = "inside intrusion zone" if safe_zone_polygon else "no intrusion zone defined"
                                
                                results.append({
                                    "type": "intrusion_detected",
                                    "message": f"Intrusion detected: Person {zone_info} during {reason} at {local_time.strftime('%H:%M %Z')}",
                                    "confidence": conf,
                                    "metadata": {
                                        "detection_reason": reason,
                                        "zone_info": zone_info,
                                        "has_intrusion_zone": safe_zone_polygon is not None,
                                        "local_time": local_time.isoformat(),
                                        "timezone": str(local_time.tzinfo),
                                        "detection_method": "zone_aware_intrusion_detection",
                                        "timestamp": datetime.now().isoformat(),
                                        "image_base64": frame_b64,
                                        "image_url": f"/snapshots/{filename}"
                                    }
                                })
                                intrusion_detected = True
                                break
                
                if not intrusion_detected:
                    results.append(None)
            
            return results
            
        except Exception as e:
            print(f"Intrusion detection error: {e}")
            return [None] * len(frame_batch)


# This is the MAIN detection manager instance - ensure it's properly initialized
try:
    # Check if detection_manager already exists
    detection_manager
except NameError:
    detection_manager = None

if detection_manager is None:
    try:
        detection_manager = DetectionModelManager()
        print(f"✅ Main Detection Manager initialized")
    except Exception as e:
        print(f"❌ Failed to initialize main detection manager: {e}")
        detection_manager = None

if detection_manager:
    available = detection_manager.get_available_models()
    print(f"✅ Detection Manager has {len(available)} models: {available}")
    
    # Ensure critical models are available and properly enabled
    critical_models = ['fire_detection', 'restricted_area_ph', 'parking_analysis']
    for model_name in critical_models:
        if model_name not in available:
            print(f"⚠️ Critical model {model_name} missing, attempting to add...")
            try:
                if model_name == 'fire_detection':
                    detection_manager.models[model_name] = FireDetectionModel()
                elif model_name == 'restricted_area_ph':
                    try:
                        from restricted_area_ph_detection import restricted_area_ph_detector
                        detection_manager.models[model_name] = restricted_area_ph_detector
                        print(f"✅ Loaded restricted area PH model")
                    except ImportError:
                        print(f"❌ Failed to load restricted area PH model")
                elif model_name == 'parking_analysis':
                    detection_manager.models[model_name] = ParkingAnalysisModel()
                print(f"✅ Added critical model: {model_name}")
            except Exception as model_error:
                print(f"❌ Failed to add {model_name}: {model_error}")
        else:
            # Verify the model is enabled
            model = detection_manager.models.get(model_name)
            if model and hasattr(model, 'enabled'):
                print(f"🔍 {model_name} enabled status: {model.enabled}")
    
    # Update available models list
    available = detection_manager.get_available_models()
    print(f"✅ Final available models: {available}")
    
    # Special check for restricted_area_ph
    if 'restricted_area_ph' in detection_manager.models:
        model = detection_manager.models['restricted_area_ph']
        enabled_status = getattr(model, 'enabled', True)
        print(f"🇵🇭 RESTRICTED AREA PH STATUS: {'ENABLED' if enabled_status else 'DISABLED'}")
        if not enabled_status:
            print(f"⚠️ WARNING: restricted_area_ph is disabled - this may cause detection failures")
    else:
        print(f"❌ CRITICAL: restricted_area_ph model not found in detection manager")
    
    # Warm up models for better performance (skip for stability)
    # if torch.cuda.is_available():
    #     print("🔥 Warming up GPU models...")
    #     dummy_frame = base64.b64encode(np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8).tobytes()).decode()
    #     for model_name in available[:2]:  # Warm up first 2 models
    #         try:
    #             detection_manager.detect_batch(model_name, [dummy_frame])
    #             print(f"✅ Warmed up {model_name}")
    #         except:
    #             pass
    #     print("✅ GPU warmup complete")


# Use the existing detection_manager instance created above
# No need to create another instance as it causes model override issues
print(f"✅ Using existing detection manager instance with models: {list(detection_manager.models.keys()) if detection_manager else 'None'}")

# Verify restricted_area_ph model status
if detection_manager and 'restricted_area_ph' in detection_manager.models:
    model = detection_manager.models['restricted_area_ph']
    enabled_status = getattr(model, 'enabled', True)
    print(f"🔍 Restricted Area PH model status: {'ENABLED' if enabled_status else 'DISABLED'}")
else:
    print(f"⚠️ Restricted Area PH model not found in detection manager")