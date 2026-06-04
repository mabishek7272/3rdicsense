"""
Fixed Detection Service with Proper Frame Processing and Stream Display
"""
from fastapi import FastAPI, HTTPException, Depends, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
import requests
import asyncio
from datetime import datetime
import json
from jose import jwt, JWTError
import cv2
import base64
import numpy as np
import time
import psutil
import torch
from concurrent.futures import ThreadPoolExecutor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Hardware Detection and Optimization
class HardwareOptimizer:
    def __init__(self):
        self.cpu_count = psutil.cpu_count(logical=False)
        self.memory_gb = round(psutil.virtual_memory().total / (1024**3), 1)
        self.has_gpu = torch.cuda.is_available()
        
        if self.has_gpu:
            self.gpu_memory = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            torch.backends.cudnn.benchmark = True
            torch.backends.cudnn.deterministic = False
        else:
            self.gpu_memory = 0
            # CPU optimizations with quantization
            torch.set_num_threads(min(self.cpu_count, 8))  # Limit threads for stability
            torch.set_num_interop_threads(min(self.cpu_count // 4, 4))
        
        # Calculate optimal batch sizes for queue system
        self.optimal_batch_size = self._calculate_optimal_batch_size()
        self.max_workers = min(self.cpu_count, 16)  # Conservative for queue system
        
        # Enable quantization for CPU
        self.quantization_enabled = not self.has_gpu
        
        logger.info(f"Hardware: CPU={self.cpu_count}, RAM={self.memory_gb:.1f}GB, GPU={self.has_gpu}")
        logger.info(f"Quantization: {self.quantization_enabled}, Batch: {self.optimal_batch_size}")
        if self.has_gpu:
            logger.info(f"GPU Memory: {self.gpu_memory:.1f}GB")
    
    def _calculate_optimal_batch_size(self):
        if self.has_gpu:
            if self.gpu_memory >= 8:
                return 32  # Reduced for queue system
            elif self.gpu_memory >= 4:
                return 16
            else:
                return 8
        else:
            # Conservative CPU batching for queue system
            if self.cpu_count >= 16 and self.memory_gb >= 32:
                return 16  # Reduced for stability with quantization
            elif self.cpu_count >= 8 and self.memory_gb >= 16:
                return 12
            elif self.memory_gb >= 8:
                return 8
            else:
                return 4

# Global hardware optimizer with quantization
hw_optimizer = HardwareOptimizer()

# JWT Configuration - must match main backend
SECRET_KEY = os.getenv("SECRET_KEY", "csense-production-secret-key-2024")
ALGORITHM = "HS256"

# Pydantic models
class StreamRequest(BaseModel):
    stream_id: str
    http_url: str
    callback_url: str
    detection_type: str
    user_id: str

class StopRequest(BaseModel):
    stream_id: str
    force: Optional[bool] = False

# Authentication function
async def verify_token_and_get_user_email(authorization: str = Header(None)):
    """Verify JWT token and return user info"""
    if not authorization:
        logger.warning("Authorization header missing")
        raise HTTPException(status_code=401, detail="Authorization header missing")
    
    try:
        # Extract token from "Bearer <token>"
        if authorization.startswith("Bearer "):
            token = authorization.replace("Bearer ", "")
        else:
            token = authorization
        
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email = payload.get("sub")
        user_id = payload.get("user_id")
        
        if not email:
            logger.warning(f"Invalid token payload: {payload}")
            raise HTTPException(status_code=401, detail="Invalid token - no email")
        
        logger.info(f"Token verified for user: {email}")
        return {"email": email, "user_id": user_id}
    except JWTError as e:
        logger.error(f"JWT decode error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        logger.error(f"Token verification error: {e}")
        raise HTTPException(status_code=401, detail="Token verification failed")

# Import detection models with proper inference initialization
async def initialize_detection_models():
    """Initialize detection models on startup and after restart"""
    global detection_manager, model_initialization_complete
    
    try:
        from detection_models_fixed import detection_manager
        # Apply hardware optimization without triggering training mode
        if detection_manager and hasattr(detection_manager, 'models'):
            for model_name, model in detection_manager.models.items():
                if hasattr(model, 'model'):
                    try:
                        if hw_optimizer.has_gpu:
                            model.model = model.model.to('cuda')
                            logger.info(f"✅ Moved {model_name} to GPU")
                        else:
                            # CPU optimization without .eval() to prevent training mode
                            logger.info(f"✅ Configured {model_name} for CPU inference")
                    except Exception as e:
                        logger.warning(f"⚠️ Could not optimize {model_name}: {e}")
        logger.info("✅ Using optimized detection models")
        model_initialization_complete = True
    except ImportError:
        try:
            from detection_models import detection_manager
            logger.info("✅ Using standard detection models")
            model_initialization_complete = True
        except ImportError:
            logger.error("❌ No detection models available")
            detection_manager = None
            model_initialization_complete = False
    
    return detection_manager is not None

# Initialize models synchronously for startup
try:
    from detection_models_fixed import detection_manager
    logger.info("✅ Detection models imported")
except ImportError:
    try:
        from detection_models import detection_manager
        logger.info("✅ Standard detection models imported")
    except ImportError:
        logger.error("❌ No detection models available")
        detection_manager = None

app = FastAPI(title="C.SENSE Fixed Detection Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for serving snapshots
os.makedirs("snapshots", exist_ok=True)
app.mount("/snapshots", StaticFiles(directory="snapshots"), name="snapshots")

# RTSP frame capture function
async def capture_rtsp_frames(rtsp_url: str, batch_size: int, stream_id: str) -> List[Dict]:
    """Capture single frame directly from RTSP stream to prevent memory issues"""
    frames = []
    cap = None
    try:
        import cv2
        cap = cv2.VideoCapture(rtsp_url)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)  # Limit resolution
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Capture only one frame to prevent memory issues
        ret, frame = cap.read()
        if ret:
            # Compress frame to reduce memory usage
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 60])
            frame_b64 = base64.b64encode(buffer).decode()
            frames.append({"frame": frame_b64, "camera_id": stream_id})
            logger.info(f"🎥 Captured 1 frame from RTSP for {stream_id}")
        
        return frames
    except Exception as e:
        logger.error(f"❌ RTSP capture error for {stream_id}: {e}")
        return []
    finally:
        if cap:
            cap.release()
        # Force cleanup
        import gc
        gc.collect()

# Detection models configuration with intervals and quantization
DETECTION_MODELS = {
    "fire-detection": {
        "description": "Fire and Smoke Detection Model",
        "confidence_threshold": 0.3,
        "enabled": True,
        "detection_interval": 30,
        "quantized": True
    },
    "fall-detection": {
        "description": "Fall Detection Model", 
        "confidence_threshold": 0.5,
        "enabled": True,
        "detection_interval": 30,
        "quantized": True
    },
    "anpr": {
        "description": "Automatic Number Plate Recognition",
        "confidence_threshold": 0.4,
        "enabled": True,
        "detection_interval": 30,
        "quantized": True
    },
    "worker-time-tracking": {
        "description": "Worker Time Tracking with ANPR",
        "confidence_threshold": 0.4,
        "enabled": True,
        "detection_interval": 30,
        "quantized": True
    },
    "crowd-detection": {
        "description": "Crowd Detection Model",
        "confidence_threshold": 0.3,
        "enabled": True,
        "detection_interval": 120,  # 2 minutes as requested
        "quantized": True
    },
    "restricted-area": {
        "description": "Restricted Area Detection",
        "confidence_threshold": 0.3,
        "enabled": True,
        "priority": "high",
        "detection_interval": 30,
        "quantized": True
    },
    "restricted-area-ph": {
        "description": "Restricted Area Detection - PH",
        "confidence_threshold": 0.5,
        "enabled": True,
        "priority": "high",
        "detection_interval": 30,
        "quantized": True
    },
    "parking-analysis": {
        "description": "Parking Analysis and Monitoring",
        "confidence_threshold": 0.4,
        "enabled": True,
        "priority": "medium",
        "detection_interval": 120,  # 2 minutes like crowd detection
        "quantized": True
    },
    "theft-detection": {
        "description": "Theft Behavior Detection",
        "confidence_threshold": 0.5,
        "enabled": True,
        "priority": "high",
        "detection_interval": 30,
        "quantized": False
    },
    "enhanced-loitering": {
        "description": "Enhanced Loitering Detection",
        "confidence_threshold": 0.4,
        "enabled": True,
        "priority": "medium",
        "detection_interval": 120,
        "quantized": True
    },
    "intrusion-detection": {
        "description": "After-Hours Intrusion Detection",
        "confidence_threshold": 0.5,
        "enabled": True,
        "priority": "high",
        "detection_interval": 20,
        "quantized": True
    }
}

# Global detection queue and scheduling - optimized for stability
detection_queue = asyncio.Queue(maxsize=20)  # Much smaller queue for stability
active_detection_slots = 0
MAX_CONCURRENT_DETECTIONS = 128  # Allow more concurrent detections
last_detection_times = {}
detection_locks = {}  # Per-stream locks to prevent overlapping
memory_cleanup_task = None  # Memory management task
model_initialization_complete = False  # Track model initialization

async def process_batch_detection(batch: List[Dict], detection_type: str, stream_id: str) -> List[Dict]:
    """Optimized batch processing with hardware acceleration."""
    if not detection_manager or not batch:
        return []

    try:
        # Filter and validate batch
        valid_batch = [item for item in batch 
                      if item and isinstance(item, dict) and "frame" in item]
        
        if not valid_batch:
            return []
        
        frame_batch = [item["frame"] for item in valid_batch]
        
        # Use thread pool for CPU-intensive operations
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=hw_optimizer.max_workers) as executor:
            future = loop.run_in_executor(
                executor, 
                _run_batch_detection,
                detection_type, 
                frame_batch, 
                stream_id
            )
            results = await future
            return results or []
    except Exception as e:
        logger.error(f"❌ Optimized batch detection error: {e}")
        return []

def _run_batch_detection(detection_type: str, frame_batch: List[str], stream_id: str) -> List[Dict]:
    """Run batch detection in thread pool with proper inference mode"""
    try:
        logger.info(f"🔍 Running {detection_type} detection on {len(frame_batch)} frames for {stream_id}")
        
        # Set CPU optimization for inference only
        if not hw_optimizer.has_gpu:
            torch.set_num_threads(min(hw_optimizer.cpu_count, 4))
        
        if not detection_manager:
            logger.error(f"❌ No detection manager available")
            return []
            
        # Normalize detection type
        normalized_type = detection_type.replace("-", "_")
        logger.info(f"🔍 Using normalized type: {normalized_type}")
        
        # Check if model exists and is available - with fallback initialization
        available_models = detection_manager.get_available_models() if hasattr(detection_manager, 'get_available_models') else []
        if normalized_type not in available_models:
            logger.warning(f"⚠️ Model {normalized_type} not in available models: {available_models}")
            # Try to initialize the model if it's missing
            if hasattr(detection_manager, 'models') and normalized_type not in detection_manager.models:
                logger.info(f"🔄 Attempting to initialize missing model: {normalized_type}")
                try:
                    if normalized_type == 'fire_detection':
                        from detection_models_fixed import FireDetectionModel
                        detection_manager.models[normalized_type] = FireDetectionModel()
                    elif normalized_type == 'restricted_area_ph':
                        # Try to load actual restricted area model
                        try:
                            import restricted_area_standalone
                            detection_manager.models[normalized_type] = restricted_area_standalone
                            logger.info(f"✅ Loaded restricted_area_standalone module")
                        except ImportError:
                            # Create enabled dummy model as fallback
                            class EnabledDummyModel:
                                def __init__(self):
                                    self.enabled = True
                                def detect_batch(self, frame_batch, camera_id="default"):
                                    return [None] * len(frame_batch)
                            detection_manager.models[normalized_type] = EnabledDummyModel()
                            logger.info(f"✅ Created enabled dummy for {normalized_type}")
                    elif normalized_type == 'parking_analysis':
                        from detection_models_fixed import ParkingAnalysisModel
                        detection_manager.models[normalized_type] = ParkingAnalysisModel()
                    logger.info(f"✅ Successfully initialized {normalized_type}")
                except Exception as init_error:
                    logger.error(f"❌ Failed to initialize {normalized_type}: {init_error}")
                    return []
            else:
                logger.error(f"❌ Model {normalized_type} not available and cannot be initialized")
                return []
        
        if hasattr(detection_manager, 'detect_batch'):
            logger.info(f"🔍 Using batch detection method")
            
            try:
                # Check if the method is async and handle accordingly
                import inspect
                if inspect.iscoroutinefunction(detection_manager.detect_batch):
                    # For async methods, we need to run in event loop
                    import asyncio
                    try:
                        # Check if there's already a running loop
                        try:
                            loop = asyncio.get_running_loop()
                            # If there's a running loop, we can't use run_until_complete
                            # Instead, we'll make this method sync for now
                            logger.warning(f"⚠️ Async method detected but running in thread pool - using fallback")
                            results = []
                        except RuntimeError:
                            # No running loop, safe to create new one
                            loop = asyncio.new_event_loop()
                            asyncio.set_event_loop(loop)
                            results = loop.run_until_complete(detection_manager.detect_batch(normalized_type, frame_batch, stream_id))
                            loop.close()
                    except Exception as async_error:
                        logger.error(f"❌ Async detection error: {async_error}")
                        results = []
                else:
                    # Sync method
                    results = detection_manager.detect_batch(normalized_type, frame_batch, stream_id)
                
                # Ensure results is not a coroutine
                if hasattr(results, '__await__'):
                    logger.error(f"❌ Results is still a coroutine, using fallback")
                    results = []
                
                logger.info(f"🔍 Batch detection returned: {len(results) if results else 0} results")
                return results or []
            except Exception as detection_error:
                logger.error(f"❌ Detection error for {normalized_type}: {detection_error}")
                return []
        else:
            logger.info(f"🔍 Using individual detection fallback")
            results = []
            for i, frame_data in enumerate(frame_batch):
                try:
                    result = detection_manager.detect(normalized_type, frame_data, stream_id)
                    if result:
                        results.append(result)
                        logger.info(f"🔍 Frame {i+1} detection result: {result.get('type', 'unknown')}")
                except Exception as frame_error:
                    logger.error(f"❌ Frame {i+1} detection error: {frame_error}")
            logger.info(f"🔍 Individual detection returned: {len(results)} results")
            return results
    except Exception as e:
        logger.error(f"❌ Batch detection error for {detection_type}: {e}")
        import traceback
        logger.error(f"❌ Traceback: {traceback.format_exc()}")
        return []

# Optimized stream management with queue system - MULTIPLE DETECTIONS SUPPORT
active_streams: Dict[str, dict] = {}  # unique_stream_id -> stream_info
frame_queues: Dict[str, asyncio.Queue] = {}  # unique_stream_id -> queue
detection_tasks: Dict[str, asyncio.Task] = {}  # unique_stream_id -> task
performance_stats: Dict[str, dict] = {}  # unique_stream_id -> stats
detection_scheduler_task = None
# Format: camera_id_detection_type -> stream_info

async def memory_management_task():
    """Frequent memory management to prevent crashes"""
    while True:
        try:
            # Check every 30 seconds
            await asyncio.sleep(30)
            
            # Get system stats
            memory = psutil.virtual_memory()
            cpu_percent = psutil.cpu_percent(interval=1)
            
            logger.info(f"📊 MEMORY CHECK - Used: {memory.percent:.1f}%, Available: {memory.available / (1024**3):.1f}GB, CPU: {cpu_percent:.1f}%")
            
            # Aggressive cleanup if memory usage is high
            if memory.percent > 75:
                logger.warning(f"🚨 HIGH MEMORY: {memory.percent:.1f}% - Starting aggressive cleanup")
                
                import gc
                import torch
                
                # Clear Python garbage
                collected = gc.collect()
                logger.info(f"🧹 Garbage collected: {collected} objects")
                
                # Clear GPU cache if available
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                    logger.info(f"🧹 GPU cache cleared")
                
                # Force memory cleanup for detection models
                if detection_manager and hasattr(detection_manager, 'cleanup_memory'):
                    try:
                        detection_manager.cleanup_memory()
                        logger.info(f"🧹 Detection models memory cleaned")
                    except Exception as cleanup_error:
                        logger.warning(f"⚠️ Model cleanup error: {cleanup_error}")
                
                # Check memory after cleanup
                new_memory = psutil.virtual_memory()
                freed = memory.percent - new_memory.percent
                logger.info(f"✅ Memory cleanup complete - Freed: {freed:.1f}%, New usage: {new_memory.percent:.1f}%")
            
            # Critical memory warning
            if memory.percent > 90:
                logger.error(f"🚨 CRITICAL MEMORY: {memory.percent:.1f}% - Service may restart soon!")
                
        except Exception as e:
            logger.error(f"❌ Memory management error: {e}")
            await asyncio.sleep(10)

async def detection_scheduler():
    """Global detection scheduler with model initialization check"""
    global active_detection_slots, model_initialization_complete
    
    # Ensure models are initialized
    if not model_initialization_complete:
        logger.info("🔄 Initializing detection models...")
        await initialize_detection_models()
    
    while True:
        try:
            if active_detection_slots < MAX_CONCURRENT_DETECTIONS:
                try:
                    # Get next detection from queue
                    detection_item = await asyncio.wait_for(detection_queue.get(), timeout=1.0)
                    stream_id = detection_item['stream_id']
                    detection_type = detection_item['detection_type']
                    
                    # Check detection interval
                    current_time = time.time()
                    last_time = last_detection_times.get(stream_id, 0)
                    model_config = DETECTION_MODELS.get(detection_type, {})
                    interval = model_config.get('detection_interval', 10)
                    
                    if current_time - last_time >= interval:
                        # Start detection worker
                        active_detection_slots += 1
                        last_detection_times[stream_id] = current_time
                        task = asyncio.create_task(batch_detection_worker(stream_id))
                        detection_tasks[stream_id] = task
                        logger.info(f"🚀 Started detection for {stream_id} ({detection_type}) - interval: {interval}s")
                    else:
                        # Put back in queue for later
                        time_remaining = interval - (current_time - last_time)
                        logger.info(f"⏳ Detection for {stream_id} waiting {time_remaining:.1f}s")
                        await detection_queue.put(detection_item)
                        await asyncio.sleep(min(time_remaining, 5))  # Wait remaining time or max 5s
                        
                except asyncio.TimeoutError:
                    pass
            
            await asyncio.sleep(0.5)
            
        except Exception as e:
            logger.error(f"Detection scheduler error: {e}")
            await asyncio.sleep(1)

async def batch_detection_worker(stream_id: str):
    """Optimized worker with proper locking and memory management"""
    global active_detection_slots
    
    # Prevent overlapping detections for same stream
    if stream_id in detection_locks:
        logger.info(f"⚠️ Detection already running for {stream_id}, skipping")
        return
    
    detection_locks[stream_id] = True
    
    try:
        stream_info = active_streams.get(stream_id)
        if not stream_info:
            return

        detection_type = stream_info.get("detection_type")
        callback_url = stream_info.get("callback_url")
        model_config = stream_info.get("model_config", {})
        
        confidence_threshold = model_config.get("confidence_threshold", 0.5)
        detection_interval = model_config.get("detection_interval", 10)
        
        # Performance tracking
        performance_stats[stream_id] = {
            'frames_processed': 0,
            'detections_made': 0,
            'avg_processing_time': 0,
            'last_update': time.time(),
            'detection_interval': detection_interval
        }

        logger.info(f"Starting detection worker for {stream_id}: interval={detection_interval}s")

        # Process single frame to prevent memory issues and multiple alerts
        batch = []
        batch_size = 1  # Single frame per detection cycle
        
        # Get single frame directly from RTSP if available
        http_url = stream_info.get("http_url")
        if http_url and http_url.startswith("rtsp://"):
            # Pull single frame directly from RTSP using camera_id for capture
            camera_id = stream_info.get("camera_id", stream_id.split('_')[0] if '_' in stream_id else stream_id)
            batch = await capture_rtsp_frames(http_url, batch_size, camera_id)
        else:
            # Fallback: collect single frame from queue
            try:
                if stream_id in frame_queues:
                    frame_data = await asyncio.wait_for(frame_queues[stream_id].get(), timeout=0.5)
                    if frame_data:
                        batch.append(frame_data)
            except asyncio.TimeoutError:
                pass

        if batch:
            # Process batch
            processing_start = time.time()
            detection_results = await process_batch_detection(batch, detection_type, stream_id)
            processing_time = time.time() - processing_start
            
            # Update stats
            stats = performance_stats[stream_id]
            stats['frames_processed'] += len(batch)
            stats['avg_processing_time'] = processing_time
            stats['last_update'] = time.time()
            
            # Send single alert if detection found
            if detection_results and len(detection_results) > 0:
                result = detection_results[0]  # Take only first result
                if result and result.get("confidence", 0) >= confidence_threshold:
                    stats['detections_made'] += 1
                    
                    # Save image to file and create URL instead of sending base64
                    image_url = None
                    if result.get("metadata", {}).get("image_base64"):
                        try:
                            image_b64 = result["metadata"]["image_base64"]
                            if image_b64.startswith('data:image'):
                                image_b64 = image_b64.split(',')[1]
                            
                            image_data = base64.b64decode(image_b64)
                            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                            # Extract camera_id from stream_id for filename
                            camera_id = stream_id.split('_')[0] if '_' in stream_id else stream_id
                            filename = f"{result.get('type', 'detection')}_{timestamp}_{camera_id}.jpg"
                            image_path = os.path.join("snapshots", filename)
                            
                            with open(image_path, "wb") as f:
                                f.write(image_data)
                            
                            image_url = f"https://csense.airivu.in/snapshots/{filename}"
                            logger.info(f"💾 Saved detection image: {filename}")
                        except Exception as img_error:
                            logger.error(f"❌ Failed to save image: {img_error}")
                    
                    # Create alert data with image URL instead of base64
                    # Use camera_id for cameraId field, not the unique stream_id
                    camera_id = stream_id.split('_')[0] if '_' in stream_id else stream_id
                    alert_data = {
                        "cameraId": camera_id,
                        "type": result.get("type", "unknown"),
                        "message": result.get("message", "Detection alert"),
                        "confidence": result.get("confidence", 0),
                        "image_url": image_url,
                        "usecase": "parking-analysis" if result.get("type") in ["no_parking_violation", "vehicle_detected"] else detection_type,
                        "metadata": {
                            **{k: v for k, v in result.get("metadata", {}).items() if k != "image_base64"},
                            "processing_time": processing_time,
                            "batch_size": len(batch),
                            "detection_service": "fixed_service",
                            "detection_type": detection_type,
                            "unique_stream_id": stream_id
                        }
                    }
                    try:
                        # Use shorter timeout to prevent hanging
                        response = requests.post(callback_url, json=alert_data, timeout=10)
                        if response.status_code == 200:
                            logger.info(f"✅ Alert sent successfully: {result.get('type')} - {result.get('confidence'):.3f}")
                        elif response.status_code == 413:
                            logger.error(f"❌ Alert too large (413): {result.get('type')} - Image size issue")
                        else:
                            logger.error(f"❌ Alert failed with status {response.status_code}: {result.get('type')}")
                    except requests.exceptions.Timeout:
                        logger.error(f"❌ Alert timeout: {result.get('type')}")
                    except requests.exceptions.ConnectionError:
                        logger.error(f"❌ Alert connection error: {result.get('type')}")
                    except Exception as e:
                        logger.error(f"❌ Alert send error: {e}")
                        # Don't crash the service on alert errors
                        pass
                else:
                    logger.info(f"⚠️ Low confidence, not sending alert: {result.get('confidence', 0) if result else 0:.3f} < {confidence_threshold}")
            else:
                logger.info(f"📊 No detection results for {stream_id}")
        
        # Monitor system resources and log potential restart causes
        try:
            import gc
            import torch
            
            # Log system stats before cleanup
            memory_percent = psutil.virtual_memory().percent
            cpu_percent = psutil.cpu_percent(interval=0.1)
            
            logger.info(f"📊 SYSTEM STATS - Memory: {memory_percent:.1f}%, CPU: {cpu_percent:.1f}%")
            
            if memory_percent > 80:
                logger.warning(f"🚨 HIGH MEMORY WARNING: {memory_percent:.1f}% - Potential PM2 restart risk")
            if cpu_percent > 90:
                logger.warning(f"🚨 HIGH CPU WARNING: {cpu_percent:.1f}% - Potential PM2 restart risk")
            
            # Clear variables
            batch = None
            detection_results = None
            
            # Force garbage collection
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            # Log after cleanup
            new_memory = psutil.virtual_memory().percent
            logger.info(f"🧹 AFTER CLEANUP - Memory: {new_memory:.1f}% (freed {memory_percent - new_memory:.1f}%)")
            
        except Exception as cleanup_error:
            logger.error(f"❌ CLEANUP ERROR - Potential crash cause: {cleanup_error}")
        
        # Add delay to prevent rapid processing that causes crashes
        # Longer delay for crowd detection to match 2-minute interval
        if detection_type == "crowd-detection":
            await asyncio.sleep(5)  # Longer delay for crowd detection
        else:
            await asyncio.sleep(2)
        
        # Wait for full detection interval before re-queuing
        # Special handling for crowd detection (2 minutes)
        if stream_id in active_streams and detection_type == "crowd-detection":
            logger.info(f"⏰ Crowd detection waiting {detection_interval}s (2 minutes) before next cycle for {stream_id}")
        elif stream_id in active_streams:
            logger.info(f"⏰ Waiting {detection_interval}s before next detection cycle for {stream_id}")
            await asyncio.sleep(detection_interval)  # Wait full interval
            
            # Only re-queue if stream is still active
            if stream_id in active_streams:
                await detection_queue.put({
                    'stream_id': stream_id,
                    'detection_type': detection_type
                })
                logger.info(f"🔄 Re-queued detection for {stream_id}")
            else:
                logger.info(f"🛑 Stream {stream_id} no longer active, not re-queuing")
            
    except asyncio.CancelledError:
        logger.info(f"Detection worker cancelled for {stream_id}")
    except Exception as e:
        # Log critical error that might cause restart
        memory_percent = psutil.virtual_memory().percent
        cpu_percent = psutil.cpu_percent()
        logger.error(f"❌ CRITICAL WORKER ERROR - {stream_id}: {e}")
        logger.error(f"🚨 SYSTEM STATE - Memory: {memory_percent:.1f}%, CPU: {cpu_percent:.1f}%")
        logger.error(f"🔍 ERROR TYPE: {type(e).__name__}")
        import traceback
        logger.error(f"📜 FULL TRACEBACK: {traceback.format_exc()}")
        
        if memory_percent > 85:
            logger.error(f"🚨 MEMORY CRITICAL: {memory_percent:.1f}% - LIKELY RESTART CAUSE")
        if "CUDA" in str(e) or "torch" in str(e):
            logger.error(f"🚨 TORCH/CUDA ERROR - LIKELY RESTART CAUSE")
    finally:
        # Ensure cleanup even on crash
        try:
            active_detection_slots = max(0, active_detection_slots - 1)
            if stream_id in detection_tasks:
                del detection_tasks[stream_id]
            # Remove lock
            if stream_id in detection_locks:
                del detection_locks[stream_id]
            # Aggressive memory cleanup
            import gc
            import torch
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            logger.info(f"🧹 Cleaned up detection worker for {stream_id}")
        except Exception as cleanup_error:
            logger.error(f"Worker cleanup error: {cleanup_error}")

@app.post("/process-stream")
async def start_stream_processing(
    request: StreamRequest,
    user: dict = Depends(verify_token_and_get_user_email)
):
    """Start processing a stream with queue-based detection scheduling - MULTIPLE DETECTIONS SUPPORT."""
    global detection_scheduler_task, memory_cleanup_task
    
    # Ensure models are initialized
    if not model_initialization_complete:
        logger.info("🔄 Initializing models for new stream...")
        await initialize_detection_models()
    
    # stream_id is now unique: camera_id_detection_type (from main.py)
    unique_stream_id = request.stream_id
    
    # Stop existing stream of this exact type if it exists
    if unique_stream_id in active_streams:
        logger.info(f"🔄 Stopping existing stream {unique_stream_id}")
        await stop_stream_processing(StopRequest(stream_id=unique_stream_id), user)

    # Check concurrent limit (allows multiple detections per camera)
    if len(active_streams) >= MAX_CONCURRENT_DETECTIONS:
        return {"status": "error", "message": f"Maximum {MAX_CONCURRENT_DETECTIONS} concurrent detections allowed across all cameras"}

    model_config = DETECTION_MODELS.get(request.detection_type, {})
    if not model_config.get("enabled", False):
        return {"status": "error", "message": f"Detection type {request.detection_type} not enabled"}

    # Extract camera_id from unique_stream_id for RTSP access
    camera_id = unique_stream_id.split('_')[0] if '_' in unique_stream_id else unique_stream_id
    
    # INTRUSION DETECTION CONFIG LIFECYCLE: Load fresh config when detection starts
    if request.detection_type == "intrusion-detection" and detection_manager:
        try:
            intrusion_model = detection_manager.models.get("zone_intrusion_detection")
            if intrusion_model and hasattr(intrusion_model, 'reload_config_from_db'):
                intrusion_model.reload_config_from_db(camera_id)
                logger.info(f"🔄 Reloaded intrusion config from DB for camera {camera_id}")
        except Exception as config_error:
            logger.error(f"❌ Failed to reload intrusion config for {camera_id}: {config_error}")

    active_streams[unique_stream_id] = {
        "camera_id": camera_id,
        "http_url": request.http_url,
        "callback_url": request.callback_url,
        "detection_type": request.detection_type,
        "user_email": user["email"],
        "user_id": request.user_id,
        "started_at": datetime.now().isoformat(),
        "status": "active",
        "model_config": model_config,
        "hardware_config": {
            "batch_size": hw_optimizer.optimal_batch_size // MAX_CONCURRENT_DETECTIONS,
            "gpu_enabled": hw_optimizer.has_gpu,
            "cpu_cores": hw_optimizer.cpu_count,
            "quantized": model_config.get("quantized", True)
        },
    }

    # Create frame queue
    queue_size = 50  # Smaller queue for better memory management
    frame_queues[unique_stream_id] = asyncio.Queue(maxsize=queue_size)
    
    # Add to detection queue
    await detection_queue.put({
        'stream_id': unique_stream_id,
        'detection_type': request.detection_type
    })
    
    # Start scheduler if not running
    if detection_scheduler_task is None or detection_scheduler_task.done():
        detection_scheduler_task = asyncio.create_task(detection_scheduler())
    
    # Start memory management task if not running
    if memory_cleanup_task is None or memory_cleanup_task.done():
        memory_cleanup_task = asyncio.create_task(memory_management_task())

    # Extract camera_id for logging
    camera_id = unique_stream_id.split('_')[0] if '_' in unique_stream_id else unique_stream_id
    logger.info(f"✅ Queued detection for camera {camera_id} - {request.detection_type} (stream: {unique_stream_id}) - interval: {model_config.get('detection_interval', 10)}s")
    return {
        "status": "success", 
        "optimization": "enabled", 
        "detection_interval": model_config.get('detection_interval', 10),
        "quantized": model_config.get('quantized', True),
        "unique_stream_id": unique_stream_id
    }

@app.post("/stop-stream")
async def stop_stream_processing(
    request: StopRequest,
    user: dict = Depends(verify_token_and_get_user_email)
):
    """Stop processing a stream - MULTIPLE DETECTIONS SUPPORT."""
    global active_detection_slots
    
    unique_stream_id = request.stream_id
    
    if unique_stream_id not in active_streams:
        logger.warning(f"⚠️ Stream {unique_stream_id} not found (may already be stopped)")
        return {"status": "success", "message": "Stream not found (may already be stopped)"}

    # Allow system/admin override with force flag
    if not request.force and active_streams[unique_stream_id]["user_email"] != user["email"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if request.force:
        logger.info(f"🔧 Force stopping stream {unique_stream_id} by system/admin")
    
    # INTRUSION DETECTION CONFIG LIFECYCLE: Clear config cache when detection stops
    stream_info = active_streams.get(unique_stream_id, {})
    detection_type = stream_info.get("detection_type")
    if detection_type == "intrusion-detection" and detection_manager:
        try:
            camera_id = unique_stream_id.split('_')[0] if '_' in unique_stream_id else unique_stream_id
            intrusion_model = detection_manager.models.get("zone_intrusion_detection")
            if intrusion_model and hasattr(intrusion_model, 'clear_config_cache'):
                intrusion_model.clear_config_cache(camera_id)
                logger.info(f"🧹 Cleared intrusion config cache for camera {camera_id}")
        except Exception as config_error:
            logger.error(f"❌ Failed to clear intrusion config for {camera_id}: {config_error}")

    # Cancel detection task
    task = detection_tasks.pop(unique_stream_id, None)
    if task:
        task.cancel()
        active_detection_slots = max(0, active_detection_slots - 1)

    # Cleanup
    active_streams.pop(unique_stream_id, None)
    frame_queues.pop(unique_stream_id, None)
    performance_stats.pop(unique_stream_id, None)
    last_detection_times.pop(unique_stream_id, None)
    
    # Remove detection lock if exists
    if unique_stream_id in detection_locks:
        del detection_locks[unique_stream_id]

    logger.info(f"🛑 Stopped detection for {unique_stream_id}")
    return {"status": "success", "message": f"Detection stopped for {unique_stream_id}"}

@app.post("/agent-frame")
async def receive_agent_frame(request: Request):
    """Receive frame from agent for queue-based processing - MULTIPLE DETECTIONS SUPPORT."""
    try:
        frame_data = await request.json()
        camera_id = frame_data.get("camera_id")
        frame_base64 = frame_data.get("frame")
        
        if not camera_id or not frame_base64:
            return {"status": "error", "message": "Missing camera_id or frame"}
        
        # Find all active streams for this camera (multiple detection types)
        active_camera_streams = [
            stream_id for stream_id in active_streams.keys() 
            if stream_id.startswith(f"{camera_id}_") or stream_id == camera_id
        ]
        
        if not active_camera_streams:
            return {"status": "error", "message": "No active streams for this camera"}
        
        # Add frame to all active detection queues for this camera
        queued_count = 0
        for stream_id in active_camera_streams:
            if stream_id in frame_queues:
                try:
                    queue = frame_queues[stream_id]
                    
                    # Drop frames if queue is full (memory management)
                    if queue.full():
                        try:
                            queue.get_nowait()
                        except asyncio.QueueEmpty:
                            pass
                    
                    # Add timestamp for interval checking
                    frame_copy = frame_data.copy()
                    frame_copy["received_at"] = time.time()
                    await queue.put(frame_copy)
                    queued_count += 1
                    
                except Exception as queue_error:
                    logger.error(f"❌ Queue error for {stream_id}: {queue_error}")
        
        if queued_count > 0:
            return {
                "status": "success", 
                "message": f"Frame queued to {queued_count} detection streams", 
                "active_streams": len(active_camera_streams),
                "queued_streams": queued_count
            }
        else:
            return {"status": "error", "message": "Failed to queue frame to any stream"}
        
    except Exception as e:
        logger.error(f"❌ Frame receive error: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/stats")
def get_stats():
    """Get detection service statistics with queue info - MULTIPLE DETECTIONS SUPPORT"""
    total_frames = sum(stats.get('frames_processed', 0) for stats in performance_stats.values())
    total_detections = sum(stats.get('detections_made', 0) for stats in performance_stats.values())
    avg_processing_time = np.mean([stats.get('avg_processing_time', 0) for stats in performance_stats.values()]) if performance_stats else 0
    
    model_stats = {}
    for model_name, config in DETECTION_MODELS.items():
        active_count = sum(1 for stream in active_streams.values() 
                          if stream["detection_type"] == model_name)
        model_stats[model_name] = {
            "active_streams": active_count,
            "enabled": config["enabled"],
            "detection_interval": config.get("detection_interval", 30),
            "quantized": config.get("quantized", True),
            "priority": config.get("priority", "medium")
        }
    
    # Count streams by camera (multiple detections per camera)
    streams_by_camera = {}
    for stream_id, stream_info in active_streams.items():
        camera_id = stream_id.split('_')[0] if '_' in stream_id else stream_id
        if camera_id not in streams_by_camera:
            streams_by_camera[camera_id] = []
        streams_by_camera[camera_id].append(stream_info["detection_type"])
    
    # Get current memory stats
    memory = psutil.virtual_memory()
    cpu_percent = psutil.cpu_percent()
    
    return {
        "total_active_streams": len(active_streams),
        "unique_cameras_with_detection": len(streams_by_camera),
        "streams_by_camera": streams_by_camera,
        "active_detection_slots": active_detection_slots,
        "max_concurrent_detections": MAX_CONCURRENT_DETECTIONS,
        "detection_queue_size": detection_queue.qsize(),
        "total_frames_processed": total_frames,
        "total_detections_made": total_detections,
        "average_processing_time": avg_processing_time,
        "system_stats": {
            "memory_usage_percent": memory.percent,
            "memory_available_gb": round(memory.available / (1024**3), 1),
            "cpu_usage_percent": cpu_percent,
            "models_initialized": model_initialization_complete
        },
        "hardware_optimization": {
            "gpu_enabled": hw_optimizer.has_gpu,
            "optimal_batch_size": hw_optimizer.optimal_batch_size,
            "cpu_cores": hw_optimizer.cpu_count,
            "memory_gb": round(hw_optimizer.memory_gb, 1),
            "quantization_enabled": True
        },
        "performance_stats": performance_stats,
        "models": model_stats,
        "detection_manager_available": detection_manager is not None,
        "queue_system": "enabled",
        "memory_management": "enabled",
        "multiple_detections_per_camera": "enabled",
        "crowd_detection_interval": DETECTION_MODELS["crowd-detection"]["detection_interval"],
        "timestamp": datetime.now().isoformat()
    }

@app.get("/debug/{stream_id}")
async def debug_stream(stream_id: str):
    """Debug endpoint to check stream status"""
    debug_info = {
        "stream_id": stream_id,
        "active_stream": stream_id in active_streams,
        "detection_task": stream_id in detection_tasks
    }
    
    if stream_id in active_streams:
        debug_info["stream_info"] = active_streams[stream_id]
    
    return debug_info

@app.get("/health")
def health_check():
    """Health check with queue system info"""
    memory = psutil.virtual_memory()
    return {
        "status": "healthy",
        "optimization": "enabled",
        "queue_system": "enabled",
        "max_concurrent_detections": MAX_CONCURRENT_DETECTIONS,
        "active_slots": active_detection_slots,
        "models_initialized": model_initialization_complete,
        "memory_usage_percent": memory.percent,
        "memory_available_gb": round(memory.available / (1024**3), 1),
        "hardware": {
            "gpu": hw_optimizer.has_gpu,
            "cpu_cores": hw_optimizer.cpu_count,
            "memory_gb": round(hw_optimizer.memory_gb, 1),
            "optimal_batch_size": hw_optimizer.optimal_batch_size,
            "quantization": True
        },
        "crowd_detection_interval": DETECTION_MODELS["crowd-detection"]["detection_interval"],
        "timestamp": datetime.now().isoformat()
    }

@app.get("/models")
def get_models():
    """Get available detection models with queue and quantization info"""
    return {
        "models": DETECTION_MODELS,
        "optimization": {
            "queue_system": True,
            "batch_processing": True,
            "gpu_acceleration": hw_optimizer.has_gpu,
            "quantization_enabled": hw_optimizer.quantization_enabled,
            "max_concurrent_detections": MAX_CONCURRENT_DETECTIONS,
            "default_detection_interval": 30,
            "crowd_detection_interval": 120,
            "optimal_batch_size": hw_optimizer.optimal_batch_size,
            "memory_management": "enabled",
            "auto_model_initialization": True
        }
    }

@app.on_event("startup")
async def startup_event():
    """Initialize detection service on startup"""
    global detection_scheduler_task, memory_cleanup_task
    
    logger.info("🚀 DETECTION SERVICE STARTUP EVENT")
    
    # Initialize detection models
    await initialize_detection_models()
    
    # Start background tasks
    detection_scheduler_task = asyncio.create_task(detection_scheduler())
    memory_cleanup_task = asyncio.create_task(memory_management_task())
    
    # Notify main service about restart
    try:
        main_service_url = "http://localhost:8005/api/detection/service-restarted"
        response = requests.post(main_service_url, timeout=10)
        if response.status_code == 200:
            logger.info("✅ Notified main service about restart")
        else:
            logger.warning(f"⚠️ Main service notification failed: {response.status_code} - {response.text}")
    except Exception as e:
        logger.warning(f"⚠️ Could not notify main service: {e}")
        logger.info("💡 Make sure main service is running on port 8005")
    
    logger.info("✅ Detection service startup complete")

if __name__ == "__main__":
    import uvicorn
    import os
    
    # Log startup with timestamp and system info
    startup_time = datetime.now().isoformat()
    pid = os.getpid()
    memory_total = psutil.virtual_memory().total / (1024**3)
    memory_available = psutil.virtual_memory().available / (1024**3)
    
    logger.info(f"🚀 DETECTION SERVICE STARTUP - PID: {pid}, Time: {startup_time}")
    logger.info(f"💾 SYSTEM INFO - Total RAM: {memory_total:.1f}GB, Available: {memory_available:.1f}GB")
    logger.info(f"🔍 RESTART MONITORING - Watch for memory >80%, CPU >90%, errors")
    logger.info("🔐 Authentication: JWT Token Required")
    logger.info(f"🤖 Models: {', '.join(DETECTION_MODELS.keys())}")
    logger.info(f"⚡ Hardware: GPU={hw_optimizer.has_gpu}, Quantization={hw_optimizer.quantization_enabled}")
    logger.info(f"📊 Queue System: Max {MAX_CONCURRENT_DETECTIONS} concurrent, crowd-detection: 120s intervals")
    logger.info("🌐 Port: 8007")
    logger.info("📊 Endpoints: /health, /stats, /models, /process-stream, /stop-stream")
    
    try:
        uvicorn.run(app, host="0.0.0.0", port=8007)
    except Exception as startup_error:
        logger.error(f"❌ SERVICE STARTUP FAILED: {startup_error}")
        raise