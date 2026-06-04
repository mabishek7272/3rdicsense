from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
import asyncio
from typing import Dict, Any

from barista_wrapper import run_barista_inference
from yolo_wrapper import run_yolo_inference
from face_wrapper import run_face_recognition
from harassment_wrapper import run_harassment_inference

app = FastAPI(title="CSense Advanced ML Engine", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global dictionary to track active inference tasks
# Format: { "stream_id": { "status": "running", "type": "...", "task": Task_Object } }
active_streams: Dict[str, Any] = {}

class InferenceStartRequest(BaseModel):
    stream_id: str
    rtsp_url: str
    detection_type: str  # e.g., barista-analytics, atm-face-cover, advanced-face-recognition
    callback_url: str

class InferenceStopRequest(BaseModel):
    stream_id: str

@app.post("/start_inference")
async def start_inference(request: InferenceStartRequest):
    if request.stream_id in active_streams and active_streams[request.stream_id]["status"] == "running":
        return {"status": "already_running", "stream_id": request.stream_id}

    if request.detection_type == "barista-analytics":
        task = asyncio.create_task(run_barista_inference(
            request.stream_id, request.rtsp_url, request.callback_url, active_streams
        ))
    elif request.detection_type in ["atm-face-cover", "ppe-hairnet-gloves"]:
        task = asyncio.create_task(run_yolo_inference(
            request.stream_id, request.rtsp_url, request.callback_url, request.detection_type, active_streams
        ))
    elif request.detection_type == "advanced-face-recognition":
        task = asyncio.create_task(run_face_recognition(
            request.stream_id, request.rtsp_url, request.callback_url, active_streams
        ))
    elif request.detection_type == "harassment-detection":
        task = asyncio.create_task(run_harassment_inference(
            request.stream_id, request.rtsp_url, request.callback_url, active_streams
        ))
    else:
        raise HTTPException(status_code=400, detail=f"Unknown detection type: {request.detection_type}")

    active_streams[request.stream_id] = {
        "status": "starting",
        "type": request.detection_type,
        "task": task
    }

    return {"status": "started", "stream_id": request.stream_id, "type": request.detection_type}

@app.post("/stop_inference")
async def stop_inference(request: InferenceStopRequest):
    if request.stream_id not in active_streams:
        raise HTTPException(status_code=404, detail="Stream ID not found")
        
    active_streams[request.stream_id]["status"] = "stopping"
    
    return {"status": "stopping", "stream_id": request.stream_id}

@app.get("/health")
def health_check():
    streams_info = {
        sid: {"status": info["status"], "type": info["type"]}
        for sid, info in active_streams.items()
    }
    return {
        "status": "online",
        "active_streams_count": len(active_streams),
        "streams": streams_info
    }

if __name__ == "__main__":
    print("Starting CSense ML Engine on port 8008...")
    uvicorn.run("main:app", host="0.0.0.0", port=8008, reload=False)
