"""
Model Improvements for Fall Detection and Custom UI Integration
"""
import cv2
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Tuple, Optional
import json
from datetime import datetime
import math

class ImprovedFallDetection:
    def __init__(self, model_path: Optional[str] = None):
        self.model = self._load_model(model_path)
        self.pose_detector = self._initialize_pose_detector()
        self.angle_threshold = 45  # degrees for fall detection
        self.confidence_threshold = 0.7
        self.temporal_buffer = []  # For temporal consistency
        self.buffer_size = 10
        
    def _load_model(self, model_path: Optional[str]):
        """Load improved fall detection model"""
        # Placeholder for actual model loading
        # In production, load your trained PyTorch/TensorFlow model
        return None
    
    def _initialize_pose_detector(self):
        """Initialize pose detection for angle calculation"""
        # Using MediaPipe or OpenPose for pose detection
        try:
            import mediapipe as mp
            mp_pose = mp.solutions.pose
            return mp_pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
        except ImportError:
            print("MediaPipe not available, using alternative pose detection")
            return None
    
    def detect_fall(self, frame: np.ndarray, camera_angle: float = 0) -> Dict:
        """
        Improved fall detection with camera angle compensation
        
        Args:
            frame: Input video frame
            camera_angle: Camera mounting angle in degrees (0 = horizontal, 90 = vertical)
        
        Returns:
            Detection result with confidence and angles
        """
        result = {
            "fall_detected": False,
            "confidence": 0.0,
            "person_angle": None,
            "compensated_angle": None,
            "bounding_box": None,
            "keypoints": None,
            "timestamp": datetime.now().isoformat()
        }
        
        # Detect person and pose
        person_bbox, keypoints = self._detect_person_and_pose(frame)
        
        if person_bbox is None or keypoints is None:
            return result
        
        result["bounding_box"] = person_bbox
        result["keypoints"] = keypoints
        
        # Calculate person orientation angle
        person_angle = self._calculate_person_angle(keypoints)
        if person_angle is None:
            return result
        
        result["person_angle"] = person_angle
        
        # Compensate for camera angle
        compensated_angle = self._compensate_camera_angle(person_angle, camera_angle)
        result["compensated_angle"] = compensated_angle
        
        # Determine if fall occurred
        fall_confidence = self._calculate_fall_confidence(compensated_angle, keypoints, frame)
        result["confidence"] = fall_confidence
        
        # Apply temporal filtering to reduce false positives
        temporal_confidence = self._apply_temporal_filtering(fall_confidence)
        
        # Fall detected if confidence above threshold
        if temporal_confidence > self.confidence_threshold:
            result["fall_detected"] = True
            result["confidence"] = temporal_confidence
        
        return result
    
    def _detect_person_and_pose(self, frame: np.ndarray) -> Tuple[Optional[List], Optional[Dict]]:
        """Detect person and extract pose keypoints"""
        if self.pose_detector is None:
            return None, None
        
        # Convert BGR to RGB for MediaPipe
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process frame
        results = self.pose_detector.process(rgb_frame)
        
        if not results.pose_landmarks:
            return None, None
        
        # Extract keypoints
        keypoints = {}
        landmarks = results.pose_landmarks.landmark
        
        # Key body parts for fall detection
        keypoint_indices = {
            'nose': 0,
            'left_shoulder': 11,
            'right_shoulder': 12,
            'left_hip': 23,
            'right_hip': 24,
            'left_knee': 25,
            'right_knee': 26,
            'left_ankle': 27,
            'right_ankle': 28
        }
        
        h, w = frame.shape[:2]
        for name, idx in keypoint_indices.items():
            if idx < len(landmarks):
                landmark = landmarks[idx]
                keypoints[name] = {
                    'x': landmark.x * w,
                    'y': landmark.y * h,
                    'visibility': landmark.visibility
                }
        
        # Calculate bounding box
        if keypoints:
            x_coords = [kp['x'] for kp in keypoints.values()]
            y_coords = [kp['y'] for kp in keypoints.values()]
            bbox = [min(x_coords), min(y_coords), max(x_coords), max(y_coords)]
        else:
            bbox = None
        
        return bbox, keypoints
    
    def _calculate_person_angle(self, keypoints: Dict) -> Optional[float]:
        """Calculate person's body angle relative to vertical"""
        try:
            # Use shoulder to hip line for body orientation
            if 'left_shoulder' in keypoints and 'left_hip' in keypoints:
                shoulder = keypoints['left_shoulder']
                hip = keypoints['left_hip']
            elif 'right_shoulder' in keypoints and 'right_hip' in keypoints:
                shoulder = keypoints['right_shoulder']
                hip = keypoints['right_hip']
            else:
                return None
            
            # Calculate angle from vertical
            dx = hip['x'] - shoulder['x']
            dy = hip['y'] - shoulder['y']
            
            # Angle from vertical (0 degrees = standing upright)
            angle = math.degrees(math.atan2(abs(dx), abs(dy)))
            
            return angle
            
        except Exception as e:
            print(f"Error calculating person angle: {e}")
            return None
    
    def _compensate_camera_angle(self, person_angle: float, camera_angle: float) -> float:
        """Compensate person angle based on camera mounting angle"""
        # Adjust for camera tilt
        # If camera is tilted, the perceived "vertical" changes
        compensated = person_angle
        
        if camera_angle != 0:
            # Simple compensation - in practice, this would be more sophisticated
            # accounting for perspective and camera calibration
            compensation_factor = math.cos(math.radians(camera_angle))
            compensated = person_angle * compensation_factor
        
        return compensated
    
    def _calculate_fall_confidence(self, angle: float, keypoints: Dict, frame: np.ndarray) -> float:
        """Calculate fall confidence based on multiple factors"""
        confidence = 0.0
        
        # Angle-based confidence
        if angle > self.angle_threshold:
            angle_confidence = min((angle - self.angle_threshold) / (90 - self.angle_threshold), 1.0)
            confidence += angle_confidence * 0.4
        
        # Aspect ratio confidence (fallen person is wider than tall)
        aspect_confidence = self._calculate_aspect_ratio_confidence(keypoints)
        confidence += aspect_confidence * 0.3
        
        # Motion-based confidence (sudden movement)
        motion_confidence = self._calculate_motion_confidence(keypoints)
        confidence += motion_confidence * 0.2
        
        # Position-based confidence (person low in frame)
        position_confidence = self._calculate_position_confidence(keypoints, frame.shape)
        confidence += position_confidence * 0.1
        
        return min(confidence, 1.0)
    
    def _calculate_aspect_ratio_confidence(self, keypoints: Dict) -> float:
        """Calculate confidence based on person's aspect ratio"""
        try:
            # Get person dimensions
            x_coords = [kp['x'] for kp in keypoints.values() if kp['visibility'] > 0.5]
            y_coords = [kp['y'] for kp in keypoints.values() if kp['visibility'] > 0.5]
            
            if len(x_coords) < 3 or len(y_coords) < 3:
                return 0.0
            
            width = max(x_coords) - min(x_coords)
            height = max(y_coords) - min(y_coords)
            
            if height == 0:
                return 0.0
            
            aspect_ratio = width / height
            
            # Fallen person typically has aspect ratio > 1.5
            if aspect_ratio > 1.5:
                return min((aspect_ratio - 1.5) / 1.0, 1.0)
            
            return 0.0
            
        except Exception:
            return 0.0
    
    def _calculate_motion_confidence(self, keypoints: Dict) -> float:
        """Calculate confidence based on motion patterns"""
        # Placeholder for motion analysis
        # In practice, compare with previous frames to detect sudden movements
        return 0.0
    
    def _calculate_position_confidence(self, keypoints: Dict, frame_shape: Tuple) -> float:
        """Calculate confidence based on person's position in frame"""
        try:
            # Check if person is in lower part of frame (typical for falls)
            y_coords = [kp['y'] for kp in keypoints.values() if kp['visibility'] > 0.5]
            
            if not y_coords:
                return 0.0
            
            avg_y = sum(y_coords) / len(y_coords)
            frame_height = frame_shape[0]
            
            # Higher confidence if person is in lower 60% of frame
            relative_position = avg_y / frame_height
            
            if relative_position > 0.6:
                return min((relative_position - 0.6) / 0.3, 1.0)
            
            return 0.0
            
        except Exception:
            return 0.0
    
    def _apply_temporal_filtering(self, current_confidence: float) -> float:
        """Apply temporal filtering to reduce false positives"""
        self.temporal_buffer.append(current_confidence)
        
        # Keep buffer size limited
        if len(self.temporal_buffer) > self.buffer_size:
            self.temporal_buffer.pop(0)
        
        # Require sustained high confidence for fall detection
        if len(self.temporal_buffer) >= 3:
            recent_high_confidence = sum(1 for c in self.temporal_buffer[-3:] if c > 0.5)
            if recent_high_confidence >= 2:
                return max(self.temporal_buffer[-3:])
        
        return current_confidence * 0.5  # Reduce confidence for isolated detections

class CustomUIModelIntegration:
    """Integration layer for custom UI models (attendance, restricted area, time tracking)"""
    
    def __init__(self):
        self.attendance_model = self._load_attendance_model()
        self.restricted_area_model = self._load_restricted_area_model()
        self.time_tracking_model = self._load_time_tracking_model()
        
    def _load_attendance_model(self):
        """Load face recognition model for attendance"""
        # Placeholder for attendance model
        return None
    
    def _load_restricted_area_model(self):
        """Load model for restricted area access detection"""
        # Placeholder for restricted area model
        return None
    
    def _load_time_tracking_model(self):
        """Load model for time in/out tracking"""
        # Placeholder for time tracking model
        return None
    
    def process_attendance(self, frame: np.ndarray, known_faces: Dict) -> Dict:
        """Process frame for attendance tracking"""
        result = {
            "persons_detected": [],
            "attendance_events": [],
            "timestamp": datetime.now().isoformat()
        }
        
        # Face detection and recognition logic
        faces = self._detect_faces(frame)
        
        for face in faces:
            # Recognize face
            person_id = self._recognize_face(face, known_faces)
            
            if person_id:
                result["persons_detected"].append({
                    "person_id": person_id,
                    "confidence": face.get("confidence", 0.0),
                    "bounding_box": face.get("bbox"),
                    "timestamp": datetime.now().isoformat()
                })
                
                # Check if this is a new attendance event
                if self._is_new_attendance_event(person_id):
                    result["attendance_events"].append({
                        "person_id": person_id,
                        "event_type": "check_in",  # or "check_out"
                        "timestamp": datetime.now().isoformat(),
                        "location": "main_entrance"  # configurable
                    })
        
        return result
    
    def process_restricted_area(self, frame: np.ndarray, restricted_zones: List[Dict]) -> Dict:
        """Process frame for restricted area access detection"""
        result = {
            "violations": [],
            "persons_in_zones": [],
            "timestamp": datetime.now().isoformat()
        }
        
        # Detect persons in frame
        persons = self._detect_persons(frame)
        
        for person in persons:
            person_center = self._get_person_center(person)
            
            # Check each restricted zone
            for zone in restricted_zones:
                if self._point_in_polygon(person_center, zone["polygon"]):
                    # Check if person is authorized for this zone
                    person_id = person.get("person_id")
                    
                    if not self._is_authorized_for_zone(person_id, zone["zone_id"]):
                        result["violations"].append({
                            "person_id": person_id,
                            "zone_id": zone["zone_id"],
                            "zone_name": zone["name"],
                            "violation_type": "unauthorized_access",
                            "person_bbox": person["bbox"],
                            "timestamp": datetime.now().isoformat()
                        })
                    
                    result["persons_in_zones"].append({
                        "person_id": person_id,
                        "zone_id": zone["zone_id"],
                        "authorized": self._is_authorized_for_zone(person_id, zone["zone_id"]),
                        "timestamp": datetime.now().isoformat()
                    })
        
        return result
    
    def process_time_tracking(self, frame: np.ndarray, entry_zones: List[Dict], exit_zones: List[Dict]) -> Dict:
        """Process frame for time in/out tracking"""
        result = {
            "time_events": [],
            "active_persons": [],
            "timestamp": datetime.now().isoformat()
        }
        
        # Detect and track persons
        persons = self._detect_and_track_persons(frame)
        
        for person in persons:
            person_center = self._get_person_center(person)
            person_id = person.get("person_id")
            
            # Check entry zones
            for entry_zone in entry_zones:
                if self._point_in_polygon(person_center, entry_zone["polygon"]):
                    if self._is_new_entry_event(person_id, entry_zone["zone_id"]):
                        result["time_events"].append({
                            "person_id": person_id,
                            "event_type": "time_in",
                            "zone_id": entry_zone["zone_id"],
                            "zone_name": entry_zone["name"],
                            "timestamp": datetime.now().isoformat()
                        })
            
            # Check exit zones
            for exit_zone in exit_zones:
                if self._point_in_polygon(person_center, exit_zone["polygon"]):
                    if self._is_new_exit_event(person_id, exit_zone["zone_id"]):
                        result["time_events"].append({
                            "person_id": person_id,
                            "event_type": "time_out",
                            "zone_id": exit_zone["zone_id"],
                            "zone_name": exit_zone["name"],
                            "timestamp": datetime.now().isoformat()
                        })
            
            # Track active persons
            result["active_persons"].append({
                "person_id": person_id,
                "current_location": self._get_current_location(person_center),
                "time_in_area": self._calculate_time_in_area(person_id),
                "timestamp": datetime.now().isoformat()
            })
        
        return result
    
    # Helper methods (placeholders for actual implementations)
    def _detect_faces(self, frame: np.ndarray) -> List[Dict]:
        """Detect faces in frame"""
        return []
    
    def _recognize_face(self, face: Dict, known_faces: Dict) -> Optional[str]:
        """Recognize face against known faces database"""
        return None
    
    def _detect_persons(self, frame: np.ndarray) -> List[Dict]:
        """Detect persons in frame"""
        return []
    
    def _detect_and_track_persons(self, frame: np.ndarray) -> List[Dict]:
        """Detect and track persons across frames"""
        return []
    
    def _get_person_center(self, person: Dict) -> Tuple[float, float]:
        """Get center point of person bounding box"""
        bbox = person.get("bbox", [0, 0, 0, 0])
        return ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
    
    def _point_in_polygon(self, point: Tuple[float, float], polygon: List[Tuple[float, float]]) -> bool:
        """Check if point is inside polygon"""
        x, y = point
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
    
    def _is_authorized_for_zone(self, person_id: str, zone_id: str) -> bool:
        """Check if person is authorized for zone"""
        # Placeholder - check against authorization database
        return False
    
    def _is_new_attendance_event(self, person_id: str) -> bool:
        """Check if this is a new attendance event"""
        # Placeholder - check against recent events
        return True
    
    def _is_new_entry_event(self, person_id: str, zone_id: str) -> bool:
        """Check if this is a new entry event"""
        return True
    
    def _is_new_exit_event(self, person_id: str, zone_id: str) -> bool:
        """Check if this is a new exit event"""
        return True
    
    def _get_current_location(self, point: Tuple[float, float]) -> str:
        """Get current location name for point"""
        return "main_area"
    
    def _calculate_time_in_area(self, person_id: str) -> float:
        """Calculate time person has been in area (minutes)"""
        return 0.0

# Model training and improvement utilities
class ModelTrainingUtils:
    """Utilities for training and improving detection models"""
    
    @staticmethod
    def augment_fall_detection_data(images: List[np.ndarray], labels: List[int]) -> Tuple[List[np.ndarray], List[int]]:
        """Augment fall detection training data"""
        augmented_images = []
        augmented_labels = []
        
        for img, label in zip(images, labels):
            # Original image
            augmented_images.append(img)
            augmented_labels.append(label)
            
            # Rotation augmentation (important for fall detection)
            for angle in [-15, -10, -5, 5, 10, 15]:
                rotated = ModelTrainingUtils._rotate_image(img, angle)
                augmented_images.append(rotated)
                augmented_labels.append(label)
            
            # Brightness augmentation
            for brightness in [0.8, 0.9, 1.1, 1.2]:
                bright_img = ModelTrainingUtils._adjust_brightness(img, brightness)
                augmented_images.append(bright_img)
                augmented_labels.append(label)
            
            # Noise augmentation
            noisy_img = ModelTrainingUtils._add_noise(img)
            augmented_images.append(noisy_img)
            augmented_labels.append(label)
        
        return augmented_images, augmented_labels
    
    @staticmethod
    def _rotate_image(image: np.ndarray, angle: float) -> np.ndarray:
        """Rotate image by given angle"""
        height, width = image.shape[:2]
        center = (width // 2, height // 2)
        
        rotation_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, rotation_matrix, (width, height))
        
        return rotated
    
    @staticmethod
    def _adjust_brightness(image: np.ndarray, factor: float) -> np.ndarray:
        """Adjust image brightness"""
        bright_img = cv2.convertScaleAbs(image, alpha=factor, beta=0)
        return bright_img
    
    @staticmethod
    def _add_noise(image: np.ndarray, noise_factor: float = 0.1) -> np.ndarray:
        """Add random noise to image"""
        noise = np.random.normal(0, noise_factor * 255, image.shape).astype(np.uint8)
        noisy_img = cv2.add(image, noise)
        return noisy_img

# Example usage
def main():
    # Initialize improved fall detection
    fall_detector = ImprovedFallDetection()
    
    # Initialize custom UI integration
    ui_integration = CustomUIModelIntegration()
    
    # Example frame processing
    # frame = cv2.imread("test_frame.jpg")
    # 
    # # Fall detection with camera angle compensation
    # fall_result = fall_detector.detect_fall(frame, camera_angle=15)
    # print("Fall Detection Result:", fall_result)
    # 
    # # Attendance processing
    # attendance_result = ui_integration.process_attendance(frame, known_faces={})
    # print("Attendance Result:", attendance_result)
    
    print("Model improvements initialized successfully")

if __name__ == "__main__":
    main()