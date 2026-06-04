"""
SOLID Detection Architecture
Refactored detection system following SOLID principles
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple
import cv2
import numpy as np
from datetime import datetime
import asyncio

# Abstract Base Classes (Interface Segregation)
class BaseDetectionModel(ABC):
    """Base class for all detection models"""
    
    def __init__(self, model_config: Dict[str, Any]):
        self.model_config = model_config
        self.model = None
        self.is_loaded = False
    
    @abstractmethod
    async def load_model(self) -> bool:
        """Load the detection model"""
        pass
    
    @abstractmethod
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        """Perform detection on frame"""
        pass
    
    @abstractmethod
    def get_model_info(self) -> Dict[str, str]:
        """Get model information"""
        pass

class AlertingModel(BaseDetectionModel):
    """Abstract class for real-time alerting models"""
    
    @abstractmethod
    async def process_alert(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        """Process detection result for alerting"""
        pass
    
    @abstractmethod
    def get_alert_threshold(self) -> float:
        """Get alert confidence threshold"""
        pass

class AnalyticsModel(BaseDetectionModel):
    """Abstract class for analytics models"""
    
    @abstractmethod
    async def process_analytics(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        """Process detection result for analytics"""
        pass
    
    @abstractmethod
    def get_analytics_config(self) -> Dict[str, Any]:
        """Get analytics configuration"""
        pass

# Concrete Alerting Models
class FireSmokeDetectionModel(AlertingModel):
    """Fire and smoke detection model"""
    
    async def load_model(self) -> bool:
        """Load fire/smoke detection model"""
        try:
            # Placeholder for actual model loading
            self.model = "fire_smoke_model_loaded"
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"❌ Failed to load fire/smoke model: {e}")
            return False
    
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        """Detect fire and smoke in frame"""
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        # Placeholder detection logic
        confidence = 0.85 if np.random.random() > 0.9 else 0.3
        
        return {
            "detected": confidence > self.get_alert_threshold(),
            "confidence": confidence,
            "type": "fire_smoke",
            "timestamp": datetime.now().isoformat(),
            "bounding_boxes": [] if confidence <= self.get_alert_threshold() else [{"x": 100, "y": 100, "w": 200, "h": 150}]
        }
    
    async def process_alert(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        """Process fire/smoke alert"""
        if detection_result.get("detected"):
            return {
                "alert_type": "FIRE_SMOKE",
                "severity": "HIGH",
                "message": f"Fire/Smoke detected on camera {camera_info.get('name', 'Unknown')}",
                "confidence": detection_result["confidence"],
                "timestamp": detection_result["timestamp"],
                "camera_id": camera_info.get("_id"),
                "requires_immediate_action": True
            }
        return None
    
    def get_alert_threshold(self) -> float:
        return self.model_config.get("alert_threshold", 0.7)
    
    def get_model_info(self) -> Dict[str, str]:
        return {
            "name": "Fire & Smoke Detection",
            "version": "1.0",
            "type": "ALERTING"
        }

class IntrusionDetectionModel(AlertingModel):
    """Intrusion detection model for after hours"""
    
    async def load_model(self) -> bool:
        try:
            self.model = "intrusion_model_loaded"
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"❌ Failed to load intrusion model: {e}")
            return False
    
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        # Check if it's after hours
        current_hour = datetime.now().hour
        business_hours = camera_config.get("business_hours", {"start": 9, "end": 17})
        is_after_hours = current_hour < business_hours["start"] or current_hour > business_hours["end"]
        
        if not is_after_hours:
            return {"detected": False, "reason": "Within business hours"}
        
        confidence = 0.9 if np.random.random() > 0.85 else 0.4
        
        return {
            "detected": confidence > self.get_alert_threshold(),
            "confidence": confidence,
            "type": "intrusion",
            "timestamp": datetime.now().isoformat(),
            "after_hours": is_after_hours,
            "bounding_boxes": [] if confidence <= self.get_alert_threshold() else [{"x": 150, "y": 200, "w": 180, "h": 300}]
        }
    
    async def process_alert(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        if detection_result.get("detected"):
            return {
                "alert_type": "INTRUSION",
                "severity": "HIGH",
                "message": f"Unauthorized intrusion detected after hours on camera {camera_info.get('name', 'Unknown')}",
                "confidence": detection_result["confidence"],
                "timestamp": detection_result["timestamp"],
                "camera_id": camera_info.get("_id"),
                "requires_immediate_action": True
            }
        return None
    
    def get_alert_threshold(self) -> float:
        return self.model_config.get("alert_threshold", 0.75)
    
    def get_model_info(self) -> Dict[str, str]:
        return {
            "name": "Intrusion Detection",
            "version": "1.0", 
            "type": "ALERTING"
        }

class LoiteringDetectionModel(AlertingModel):
    """Loitering detection model"""
    
    async def load_model(self) -> bool:
        try:
            self.model = "loitering_model_loaded"
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"❌ Failed to load loitering model: {e}")
            return False
    
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        confidence = 0.8 if np.random.random() > 0.88 else 0.3
        
        return {
            "detected": confidence > self.get_alert_threshold(),
            "confidence": confidence,
            "type": "loitering",
            "timestamp": datetime.now().isoformat(),
            "duration": 120,  # seconds
            "bounding_boxes": [] if confidence <= self.get_alert_threshold() else [{"x": 200, "y": 150, "w": 100, "h": 250}]
        }
    
    async def process_alert(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        if detection_result.get("detected"):
            return {
                "alert_type": "LOITERING",
                "severity": "MEDIUM",
                "message": f"Loitering detected on camera {camera_info.get('name', 'Unknown')}",
                "confidence": detection_result["confidence"],
                "timestamp": detection_result["timestamp"],
                "camera_id": camera_info.get("_id"),
                "duration": detection_result.get("duration", 0)
            }
        return None
    
    def get_alert_threshold(self) -> float:
        return self.model_config.get("alert_threshold", 0.6)
    
    def get_model_info(self) -> Dict[str, str]:
        return {
            "name": "Loitering Detection",
            "version": "1.0",
            "type": "ALERTING"
        }

class FallDetectionModel(AlertingModel):
    """Fall detection model"""
    
    async def load_model(self) -> bool:
        try:
            self.model = "fall_model_loaded"
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"❌ Failed to load fall model: {e}")
            return False
    
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        confidence = 0.95 if np.random.random() > 0.95 else 0.2
        
        return {
            "detected": confidence > self.get_alert_threshold(),
            "confidence": confidence,
            "type": "fall",
            "timestamp": datetime.now().isoformat(),
            "bounding_boxes": [] if confidence <= self.get_alert_threshold() else [{"x": 300, "y": 400, "w": 80, "h": 60}]
        }
    
    async def process_alert(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        if detection_result.get("detected"):
            return {
                "alert_type": "FALL",
                "severity": "CRITICAL",
                "message": f"Person fall detected on camera {camera_info.get('name', 'Unknown')}",
                "confidence": detection_result["confidence"],
                "timestamp": detection_result["timestamp"],
                "camera_id": camera_info.get("_id"),
                "requires_immediate_action": True
            }
        return None
    
    def get_alert_threshold(self) -> float:
        return self.model_config.get("alert_threshold", 0.8)
    
    def get_model_info(self) -> Dict[str, str]:
        return {
            "name": "Fall Detection",
            "version": "1.0",
            "type": "ALERTING"
        }

# Analytics Models
class ANPRModel(AnalyticsModel):
    """ANPR (License Plate Recognition) model"""
    
    async def load_model(self) -> bool:
        try:
            self.model = "anpr_model_loaded"
            self.is_loaded = True
            return True
        except Exception as e:
            print(f"❌ Failed to load ANPR model: {e}")
            return False
    
    async def detect(self, frame: np.ndarray, camera_config: Dict) -> Dict[str, Any]:
        if not self.is_loaded:
            return {"error": "Model not loaded"}
        
        # Simulate plate detection
        has_plate = np.random.random() > 0.7
        
        if has_plate:
            plate_number = f"ABC{np.random.randint(1000, 9999)}"
            return {
                "detected": True,
                "confidence": 0.92,
                "type": "anpr",
                "timestamp": datetime.now().isoformat(),
                "plate_number": plate_number,
                "bounding_boxes": [{"x": 400, "y": 300, "w": 120, "h": 40}]
            }
        
        return {
            "detected": False,
            "type": "anpr",
            "timestamp": datetime.now().isoformat()
        }
    
    async def process_analytics(self, detection_result: Dict, camera_info: Dict) -> Optional[Dict]:
        if detection_result.get("detected"):
            return {
                "analytics_type": "ANPR",
                "plate_number": detection_result.get("plate_number"),
                "confidence": detection_result["confidence"],
                "timestamp": detection_result["timestamp"],
                "camera_id": camera_info.get("_id"),
                "location": camera_info.get("location", "Unknown")
            }
        return None
    
    def get_analytics_config(self) -> Dict[str, Any]:
        return {
            "store_images": True,
            "min_confidence": 0.7,
            "export_format": "csv"
        }
    
    def get_model_info(self) -> Dict[str, str]:
        return {
            "name": "ANPR",
            "version": "1.0",
            "type": "ANALYTICS"
        }

# Factory Pattern (Open/Closed Principle)
class ModelFactory:
    """Factory for creating detection models"""
    
    _model_registry = {
        "FireSmokeDetectionModel": FireSmokeDetectionModel,
        "IntrusionDetectionModel": IntrusionDetectionModel,
        "LoiteringDetectionModel": LoiteringDetectionModel,
        "FallDetectionModel": FallDetectionModel,
        "ANPRModel": ANPRModel
    }
    
    @classmethod
    def create_model(cls, model_class: str, config: Dict[str, Any]) -> Optional[BaseDetectionModel]:
        """Create model instance from class name"""
        if model_class in cls._model_registry:
            return cls._model_registry[model_class](config)
        return None
    
    @classmethod
    def register_model(cls, model_class: str, model_type: type):
        """Register new model type"""
        cls._model_registry[model_class] = model_type
    
    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get list of available model classes"""
        return list(cls._model_registry.keys())

# Strategy Pattern (Single Responsibility)
class AlertingStrategy:
    """Strategy for handling alerting models"""
    
    @staticmethod
    async def process_detection(model: AlertingModel, frame: np.ndarray, camera_info: Dict) -> Optional[Dict]:
        """Process detection with alerting strategy"""
        detection_result = await model.detect(frame, camera_info)
        
        if detection_result.get("error"):
            return {"error": detection_result["error"]}
        
        alert = await model.process_alert(detection_result, camera_info)
        
        return {
            "detection": detection_result,
            "alert": alert,
            "strategy": "ALERTING"
        }

class AnalyticsStrategy:
    """Strategy for handling analytics models"""
    
    @staticmethod
    async def process_detection(model: AnalyticsModel, frame: np.ndarray, camera_info: Dict) -> Optional[Dict]:
        """Process detection with analytics strategy"""
        detection_result = await model.detect(frame, camera_info)
        
        if detection_result.get("error"):
            return {"error": detection_result["error"]}
        
        analytics = await model.process_analytics(detection_result, camera_info)
        
        return {
            "detection": detection_result,
            "analytics": analytics,
            "strategy": "ANALYTICS"
        }

# Main Orchestrator (Dependency Inversion)
class DetectionOrchestrator:
    """Main orchestrator for detection system"""
    
    def __init__(self):
        self.loaded_models: Dict[str, BaseDetectionModel] = {}
        self.alerting_strategy = AlertingStrategy()
        self.analytics_strategy = AnalyticsStrategy()
    
    async def load_model(self, usecase_id: str, model_class: str, config: Dict[str, Any]) -> bool:
        """Load model for use case"""
        model = ModelFactory.create_model(model_class, config)
        if not model:
            print(f"❌ Unknown model class: {model_class}")
            return False
        
        success = await model.load_model()
        if success:
            self.loaded_models[usecase_id] = model
            print(f"✅ Loaded model for use case: {usecase_id}")
        
        return success
    
    async def process_frame(self, usecase_id: str, frame: np.ndarray, camera_info: Dict) -> Optional[Dict]:
        """Process frame with appropriate model and strategy"""
        if usecase_id not in self.loaded_models:
            return {"error": f"Model not loaded for use case: {usecase_id}"}
        
        model = self.loaded_models[usecase_id]
        
        # Choose strategy based on model type
        if isinstance(model, AlertingModel):
            return await self.alerting_strategy.process_detection(model, frame, camera_info)
        elif isinstance(model, AnalyticsModel):
            return await self.analytics_strategy.process_detection(model, frame, camera_info)
        
        return {"error": "Unknown model type"}
    
    def get_loaded_models(self) -> Dict[str, str]:
        """Get information about loaded models"""
        return {
            usecase_id: model.get_model_info()["name"] 
            for usecase_id, model in self.loaded_models.items()
        }
    
    async def unload_model(self, usecase_id: str) -> bool:
        """Unload model for use case"""
        if usecase_id in self.loaded_models:
            del self.loaded_models[usecase_id]
            print(f"✅ Unloaded model for use case: {usecase_id}")
            return True
        return False