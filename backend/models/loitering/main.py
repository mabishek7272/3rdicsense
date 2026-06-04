import os
import time
import torch
import socket
from uuid import uuid4
from threading import Event, Thread, Lock
from fastapi import FastAPI, HTTPException, Query, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Optional

# --- IMPORTANT: Safe globals fix before YOLO loads ---
from torch.serialization import add_safe_globals
from ultralytics.nn.tasks import DetectionModel
add_safe_globals([DetectionModel])

from loiter_engine import run_loitering_detection  # Your detection function with stop_event support

# FastAPI app
app = FastAPI(title="C.S.E.N.S.E Loitering Detection API", version="1.2")

# CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this in production!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# Thread-safe globals
active_threads = []  # List of tuples: (stream_id, Thread, Event)
stream_registry: Dict[str, 'StreamInfo'] = {}
thread_lock = Lock()

# Models
class StreamInfo(BaseModel):
    stream_id: str
    http_url: str
    callback_url: Optional[str] = None
    status: str
    started_at: Optional[str] = None

class DetectionStats(BaseModel):
    total_frames: int
    alerts_sent: int
    active_streams: int
    uptime: str

# Stats dict
detection_stats = {
    "total_frames": 0,
    "alerts_sent": 0,
    "start_time": time.time()
}

@app.get("/", response_class=HTMLResponse)
def root():
    return '''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>C.S.E.N.S.E Loitering Detection</title>
        <link href="https://fonts.googleapis.com/css2?family=Roboto:wght@400;700&display=swap" rel="stylesheet">
        <style>
            body {
                font-family: 'Roboto', sans-serif;
                background: linear-gradient(135deg, #e0eafc 0%, #cfdef3 100%);
                min-height: 100vh;
                margin: 0;
                display: flex;
                align-items: center;
                justify-content: center;
            }
            .container {
                background: #fff;
                padding: 2rem 2.5rem;
                border-radius: 1.5rem;
                box-shadow: 0 8px 32px rgba(44, 62, 80, 0.15);
                max-width: 400px;
                width: 100%;
            }
            h2 {
                color: #2d3e50;
                margin-bottom: 1.5rem;
                text-align: center;
            }
            label {
                font-weight: 700;
                color: #34495e;
                display: block;
                margin-bottom: 0.5rem;
            }
            input[type="text"], input[type="number"] {
                width: 100%;
                padding: 0.75rem;
                margin-bottom: 1.2rem;
                border: 1px solid #b2bec3;
                border-radius: 0.5rem;
                font-size: 1rem;
                background: #f7faff;
                transition: border-color 0.2s;
            }
            input[type="text"]:focus, input[type="number"]:focus {
                border-color: #0984e3;
                outline: none;
            }
            button {
                width: 100%;
                padding: 0.9rem;
                background: linear-gradient(90deg, #0984e3 0%, #00b894 100%);
                color: #fff;
                border: none;
                border-radius: 0.5rem;
                font-size: 1.1rem;
                font-weight: 700;
                cursor: pointer;
                box-shadow: 0 2px 8px rgba(44, 62, 80, 0.08);
                transition: background 0.2s;
            }
            button:hover {
                background: linear-gradient(90deg, #00b894 0%, #0984e3 100%);
            }
            .footer {
                text-align: center;
                margin-top: 1.5rem;
                color: #636e72;
                font-size: 0.95rem;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h2>C.S.E.N.S.E Loitering Detection</h2>
            <form method="post" action="/detect">
                <label for="source">IP/Stream URL</label>
                <input type="text" id="source" name="source" placeholder="rtsp://ip:port/stream" required>
                <label for="loiter_threshold">Loiter Threshold (seconds)</label>
                <input type="number" id="loiter_threshold" name="loiter_threshold" value="10" min="1" required>
                <button type="submit">Start Detection</button>
            </form>
            <div class="footer">&copy; 2025 C.S.E.N.S.E | Smart Surveillance</div>
        </div>
    </body>
    </html>
    '''

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "device": str(device),
        "active_threads": len(active_threads),
        "gpu_available": torch.cuda.is_available()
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
    with thread_lock:
        return {"streams": list(stream_registry.values())}

@app.post("/detection-callback")
async def detection_callback(data: dict):
    """Endpoint to receive detection alerts"""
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
    callback_url: Optional[str] = None,
    stream_id: Optional[str] = None,
    detection_type: str = "loitering-detection"
):
    if not stream_id:
        stream_id = f"loitering_{uuid4().hex[:8]}"

    with thread_lock:
        if stream_id in stream_registry:
            return {"error": "Stream already exists", "stream_id": stream_id}

        stop_event = Event()

        def detection_runner():
            try:
                run_loitering_detection(http_url, callback_url, stop_event)
            except Exception as e:
                print(f"❌ Detection error for {stream_id}: {e}")
            finally:
                # Cleanup on finish
                with thread_lock:
                    stream_registry.pop(stream_id, None)
                    for i, (sid, _, _) in enumerate(active_threads):
                        if sid == stream_id:
                            active_threads.pop(i)
                            break

        thread = Thread(target=detection_runner, daemon=True)
        thread.start()
        active_threads.append((stream_id, thread, stop_event))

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
def stop_stream(stream_id: Optional[str] = None):
    with thread_lock:
        if stream_id:
            if stream_id in stream_registry:
                # Signal stop event and remove thread
                for i, (sid, _, stop_event) in enumerate(active_threads):
                    if sid == stream_id:
                        stop_event.set()
                        active_threads.pop(i)
                        break
                stream_registry.pop(stream_id, None)
                return {"status": f"Stream {stream_id} stopped"}
            else:
                raise HTTPException(status_code=404, detail="Stream not found")
        else:
            # Stop all streams
            for _, _, stop_event in active_threads:
                stop_event.set()
            active_threads.clear()
            stream_registry.clear()
            return {"status": "All detection threads stopped"}

@app.get("/test-camera")
def test_camera(ip: str):
    """Check camera TCP port 80 connectivity"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex((ip, 80))
        sock.close()
        if result == 0:
            return {"status": "success", "accessible": True}
        else:
            return {"status": "connection_failed", "accessible": False}
    except Exception as e:
        return {"status": f"error: {str(e)}", "accessible": False}

@app.get("/", response_class=HTMLResponse)
async def home():
    return """
    <html>
        <head><title>Loitering Detection</title></head>
        <body>
            <h2>Enter IP/Stream URL for Loitering Detection</h2>
            <form method="post" action="/detect">
                <input type="text" name="source" placeholder="rtsp://ip:port/stream" required style="width:300px;">
                <input type="number" name="loiter_threshold" value="10" min="1" required>
                <button type="submit">Start Detection</button>
            </form>
        </body>
    </html>
    """

@app.post("/detect", response_class=HTMLResponse)
async def detect_loitering(source: str = Form(...), loiter_threshold: int = Form(10)):
    stop_event = Event()
    thread = Thread(target=run_loitering_detection, args=(source, None, stop_event, loiter_threshold), daemon=True)
    thread.start()
    with thread_lock:
        stream_id = f"manual_{uuid4().hex[:8]}"
        active_threads.append((stream_id, thread, stop_event))
        stream_registry[stream_id] = StreamInfo(
            stream_id=stream_id,
            http_url=source,
            callback_url=None,
            status="active",
            started_at=time.strftime("%Y-%m-%d %H:%M:%S")
        )

    return f"""
    <html>
        <body>
            <h3>Started loitering detection on: {source}</h3>
            <p>Threshold: {loiter_threshold} seconds</p>
            <a href="/">Back</a>
        </body>
    </html>
    """

@app.on_event("shutdown")
def shutdown_event():
    print("🔻 Shutting down: stopping all detection threads")
    with thread_lock:
        for _, _, stop_event in active_threads:
            stop_event.set()
        active_threads.clear()
        stream_registry.clear()
