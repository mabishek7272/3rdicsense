import os
import cv2
import csv
import time
import math
import torch
import requests
from threading import Event, Thread
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Optional

from fall_detection import run_fall_detection

app = FastAPI()

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://103.118.158.92:3000", "http://103.118.158.92:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Set device
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

active_threads = []  # [(thread, stop_event)]

# Data models for API
class StreamInfo(BaseModel):
    stream_id: str
    http_url: str
    callback_url: str
    status: str
    started_at: Optional[str] = None

class DetectionStats(BaseModel):
    total_frames: int
    alerts_sent: int
    active_streams: int
    uptime: str

# Global tracking
stream_registry: Dict[str, StreamInfo] = {}
detection_stats = {
    "total_frames": 0,
    "alerts_sent": 0,
    "start_time": time.time()
}

@app.get("/")
def root():
    return {"message": "C.S.E.N.S.E Fall Detection API", "status": "running"}

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "device": str(device),
        "active_threads": len(active_threads)
    }

@app.get("/stats")
def get_stats():
    uptime = time.time() - detection_stats["start_time"]
    return DetectionStats(
        total_frames=detection_stats["total_frames"],
        alerts_sent=detection_stats["alerts_sent"],
        active_streams=len(active_threads),
        uptime=f"{int(uptime//3600)}h {int((uptime%3600)//60)}m {int(uptime%60)}s"
    )

@app.get("/streams")
def list_streams():
    return {"streams": list(stream_registry.values())}

@app.post("/detection-callback")
async def detection_callback(data: dict):
    """Endpoint to receive detection alerts from the system"""
    try:
        print(f"🚨 Detection callback received: {data}")
        detection_stats["alerts_sent"] += 1
        return {"status": "alert received", "timestamp": time.time()}
    except Exception as e:
        print(f"❌ Callback error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/process-stream")
def process_stream(
    http_url: str, 
    callback_url: str, 
    stream_id: str,
    detection_type: str = "fall-detection"
):
    if not stream_id:
        stream_id = f"fall_stream_{int(time.time())}"
    
    # Check if stream already exists and stop it
    if stream_id in stream_registry:
        print(f"🔄 Stopping existing stream {stream_id}")
        stop_stream(stream_id)
    
    stop_event = Event()

    def detection_runner():
        # Use the provided URL directly (should be RTSP)
        run_fall_detection(http_url, callback_url, stop_event)

    thread = Thread(target=detection_runner, daemon=True)
    thread.start()
    active_threads.append((thread, stop_event))
    
    # Register stream
    stream_info = StreamInfo(
        stream_id=stream_id,
        http_url=http_url,
        callback_url=callback_url,
        status="active",
        started_at=time.strftime("%Y-%m-%d %H:%M:%S")
    )
    stream_registry[stream_id] = stream_info
    
    return {"status": f"Started {detection_type} for stream {stream_id}"}

@app.get("/stop-stream")
def stop_stream(stream_id: str = None):
    if stream_id:
        # Stop specific stream
        if stream_id in stream_registry:
            # Find and stop the specific thread
            for i, (thread, stop_event) in enumerate(active_threads):
                if stream_registry[stream_id].stream_id == stream_id:
                    stop_event.set()
                    active_threads.pop(i)
                    break
            del stream_registry[stream_id]
            return {"status": f"Stream {stream_id} stopped"}
        else:
            raise HTTPException(status_code=404, detail="Stream not found")
    else:
        # Stop all streams
        for thread, stop_event in active_threads:
            stop_event.set()
        active_threads.clear()
        stream_registry.clear()
        return {"status": "All detection threads stopped"}

@app.get("/test-camera")
def test_camera(ip: str):
    """Test camera connectivity"""
    try:
        import socket
        socket.settimeout(5)
        result = socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect_ex((ip, 80))
        if result == 0:
            return {"status": "success", "accessible": True}
        else:
            return {"status": "connection_failed", "accessible": False}
    except Exception as e:
        return {"status": f"error: {str(e)}", "accessible": False}

if __name__ == "__main__":
    import uvicorn
    print("🛡️ Starting Fall Detection API")
    print("🌐 Available endpoints:")
    print("   - GET  / - API info")
    print("   - GET  /health - Service health")
    print("   - GET  /process-stream - Start fall detection") 
    print("   - GET  /stop-stream - Stop detection")
    uvicorn.run(app, host="0.0.0.0", port=8004)