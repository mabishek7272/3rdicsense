"""
Enhanced Detection Service using SOLID Architecture
Replaces detection_service_fixed.py with new architecture
"""
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from typing import Dict, List, Any, Optional
import asyncio
import cv2
import numpy as np
from datetime import datetime
import requests
import json
from detection_architecture import DetectionOrchestrator, ModelFactory
from usecase_registry import UseCaseRegistry

app = FastAPI(title="Enhanced Detection Service")

# Global orchestrator instance
orchestrator = DetectionOrchestrator()

# Active streams tracking
active_streams: Dict[str, Dict[str, Any]] = {}

class EnhancedDetectionService:
    """Enhanced detection service using SOLID architecture"""
    
    def __init__(self):
        self.orchestrator = DetectionOrchestrator()
        self.active_streams = {}
    
    async def initialize_models(self):
        """Initialize all available models"""
        try:
            # Get all registered use cases
            from mongodb_connection import async_db
            cursor = async_db.usecase_registry.find({})
            usecases = await cursor.to_list(length=None)
            
            for usecase in usecases:
                usecase_id = usecase["usecase_id"]
                model_class = usecase["model_class"]
                config = {"alert_threshold": 0.7}
                
                success = await self.orchestrator.load_model(usecase_id, model_class, config)
                if success:
                    print(f"✅ Loaded model for use case: {usecase_id}")
                else:
                    print(f"❌ Failed to load model for use case: {usecase_id}")
            
            print(f"🎯 Enhanced detection service initialized with {len(self.orchestrator.loaded_models)} models")
            
        except Exception as e:
            print(f"❌ Model initialization error: {e}")
    
    async def start_detection(
        self, 
        stream_id: str, 
        rtsp_url: str, 
        usecase_id: str, 
        callback_url: str,
        user_id: str
    ) -> bool:
        """Start detection for a stream"""
        try:
            if usecase_id not in self.orchestrator.loaded_models:
                print(f"❌ Model not loaded for use case: {usecase_id}")
                return False
            
            # Create detection task
            task = asyncio.create_task(
                self._detection_loop(stream_id, rtsp_url, usecase_id, callback_url, user_id)
            )
            
            self.active_streams[stream_id] = {
                "usecase_id": usecase_id,
                "rtsp_url": rtsp_url,
                "callback_url": callback_url,
                "user_id": user_id,
                "task": task,
                "started_at": datetime.now(),
                "status": "active"
            }
            
            print(f"✅ Started detection: {stream_id} with use case: {usecase_id}")
            return True
            
        except Exception as e:
            print(f"❌ Start detection error: {e}")
            return False
    
    async def stop_detection(self, stream_id: str) -> bool:
        """Stop detection for a stream"""
        try:
            if stream_id in self.active_streams:
                stream_info = self.active_streams[stream_id]
                task = stream_info.get("task")
                
                if task and not task.done():
                    task.cancel()
                    try:
                        await task
                    except asyncio.CancelledError:
                        pass
                
                del self.active_streams[stream_id]
                print(f"✅ Stopped detection: {stream_id}")
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ Stop detection error: {e}")
            return False
    
    async def _detection_loop(
        self, 
        stream_id: str, 
        rtsp_url: str, 
        usecase_id: str, 
        callback_url: str,
        user_id: str
    ):
        """Main detection loop for a stream"""
        cap = None
        try:
            cap = cv2.VideoCapture(rtsp_url)
            if not cap.isOpened():
                print(f"❌ Failed to open stream: {rtsp_url}")
                return
            
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            frame_count = 0
            
            while stream_id in self.active_streams:
                ret, frame = cap.read()
                if not ret:
                    print(f"❌ Failed to read frame from {stream_id}")
                    await asyncio.sleep(0.1)
                    continue
                
                frame_count += 1
                
                # Process every 30th frame (1 FPS at 30 FPS input)
                if frame_count % 30 == 0:
                    try:
                        # Get camera info (mock for now)
                        camera_info = {
                            "_id": stream_id,
                            "name": f"Camera {stream_id}",
                            "location": "Unknown"
                        }
                        
                        # Process frame with orchestrator
                        result = await self.orchestrator.process_frame(usecase_id, frame, camera_info)
                        
                        if result and not result.get("error"):
                            # Send alert if detection found
                            alert = result.get("alert")
                            if alert:
                                await self._send_alert(alert, callback_url, stream_id, user_id)
                            
                            # Store analytics if available
                            analytics = result.get("analytics")
                            if analytics:
                                await self._store_analytics(analytics, stream_id, user_id)
                    
                    except Exception as process_error:
                        print(f"❌ Frame processing error: {process_error}")
                
                await asyncio.sleep(0.033)  # ~30 FPS
            
        except Exception as e:
            print(f"❌ Detection loop error for {stream_id}: {e}")
        finally:
            if cap:
                cap.release()
            if stream_id in self.active_streams:
                del self.active_streams[stream_id]
    
    async def _send_alert(self, alert: Dict, callback_url: str, camera_id: str, user_id: str):
        """Send alert to callback URL"""
        try:
            alert_data = {
                "cameraId": camera_id,
                "type": alert.get("alert_type", "unknown"),
                "message": alert.get("message", "Detection alert"),
                "confidence": alert.get("confidence", 0),
                "timestamp": alert.get("timestamp", datetime.now().isoformat()),
                "priority": alert.get("severity", "medium").lower(),
                "user_id": user_id
            }
            
            response = requests.post(callback_url, json=alert_data, timeout=10)
            if response.status_code == 200:
                print(f"✅ Alert sent for camera {camera_id}")
            else:
                print(f"❌ Alert callback failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Send alert error: {e}")
    
    async def _store_analytics(self, analytics: Dict, camera_id: str, user_id: str):
        """Store analytics data"""
        try:
            from mongodb_connection import async_db
            
            analytics_doc = {
                "camera_id": camera_id,
                "user_id": user_id,
                "analytics_type": analytics.get("analytics_type"),
                "data": analytics,
                "timestamp": datetime.now(),
                "date": datetime.now().strftime("%Y-%m-%d")
            }
            
            await async_db.analytics_data.insert_one(analytics_doc)
            print(f"✅ Analytics stored for camera {camera_id}")
            
        except Exception as e:
            print(f"❌ Store analytics error: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics"""
        return {
            "total_active_streams": len(self.active_streams),
            "loaded_models": len(self.orchestrator.loaded_models),
            "model_info": self.orchestrator.get_loaded_models(),
            "active_streams": {
                stream_id: {
                    "usecase_id": info["usecase_id"],
                    "status": info["status"],
                    "started_at": info["started_at"].isoformat()
                }
                for stream_id, info in self.active_streams.items()
            }
        }

# Global service instance
detection_service = EnhancedDetectionService()

@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    await UseCaseRegistry.initialize_default_usecases()
    await detection_service.initialize_models()
    print("🚀 Enhanced Detection Service started")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "models_initialized": len(detection_service.orchestrator.loaded_models) > 0,
        "active_streams": len(detection_service.active_streams),
        "timestamp": datetime.now().isoformat()
    }

@app.post("/process-stream")
async def start_stream_processing(request: Request):
    """Start processing a stream"""
    try:
        data = await request.json()
        
        stream_id = data.get("stream_id")
        rtsp_url = data.get("http_url")  # Legacy compatibility
        usecase_id = data.get("detection_type")  # Map to usecase_id
        callback_url = data.get("callback_url")
        user_id = data.get("user_id", "unknown")
        
        if not all([stream_id, rtsp_url, usecase_id, callback_url]):
            raise HTTPException(status_code=400, detail="Missing required parameters")
        
        success = await detection_service.start_detection(
            stream_id, rtsp_url, usecase_id, callback_url, user_id
        )
        
        if success:
            return {"status": "success", "message": "Stream processing started"}
        else:
            raise HTTPException(status_code=500, detail="Failed to start stream processing")
    
    except Exception as e:
        print(f"❌ Start stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/stop-stream")
async def stop_stream_processing(request: Request):
    """Stop processing a stream"""
    try:
        data = await request.json()
        stream_id = data.get("stream_id")
        
        if not stream_id:
            raise HTTPException(status_code=400, detail="stream_id required")
        
        success = await detection_service.stop_detection(stream_id)
        
        return {
            "status": "success" if success else "not_found",
            "message": "Stream processing stopped" if success else "Stream not found"
        }
    
    except Exception as e:
        print(f"❌ Stop stream error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_service_stats():
    """Get service statistics"""
    return detection_service.get_stats()

@app.get("/models")
async def get_loaded_models():
    """Get loaded models information"""
    return {
        "loaded_models": detection_service.orchestrator.get_loaded_models(),
        "available_models": ModelFactory.get_available_models()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)