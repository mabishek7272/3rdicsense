import os
import cv2
import time
import torch
import requests
import base64
from threading import Event, Thread
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from ultralytics import YOLO
from fire_detection import run_fire_detection  # Import the new fire detection module

app = FastAPI(title="C.S.E.N.S.E Fire & Smoke Detection API")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://103.118.158.92:3001", "http://103.118.158.92:3000", "http://103.118.158.92:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 🔁 Load YOLOv8 model trained on fire and smoke
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print(f"🚀 Using device: {device}")

try:
    model = YOLO("optimized150.pt").to(device)
    print("✅ Custom fire detection model loaded successfully!")
except Exception as e:
    print(f"⚠️ Failed to load custom model, using fallback: {e}")
    model = YOLO("yolov8m.pt").to(device)

# Global tracking
active_threads = []
active_streams = {}  # Store active video streams for live viewing

def send_alert(callback_url, frame_number, confidence, label, image_path, stream_id="unknown"):
    """Send fire/smoke alert with image to backend"""
    try:
        # Convert image to base64 for JSON transmission
        image_base64 = None
        if os.path.exists(image_path):
            with open(image_path, "rb") as img_file:
                image_data = img_file.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')

        alert_data = {
            "cameraId": stream_id,
            "type": "fire-smoke",
            "message": f"{label} detected with {confidence:.2f} confidence",
            "confidence": confidence,
            "metadata": {
                "label": label,
                "frame_number": frame_number,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "detection_type": "fire-smoke",
                "image_base64": image_base64,  # Include image data
                "image_filename": os.path.basename(image_path) if os.path.exists(image_path) else None
            }
        }
        
        response = requests.post(callback_url, json=alert_data, timeout=5)
        if response.status_code == 200:
            print(f"🔥 {label} Alert sent with image | Confidence: {confidence:.2f} | Response: {response.status_code}")
        else:
            print(f"❌ Failed to send alert: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Failed to send alert: {e}")

def generate_video_stream(stream_url):
    """Generate video stream for frontend display"""
    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        print(f"❌ Cannot open video stream for display: {stream_url}")
        return
    
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Resize frame for better streaming performance
            height, width = frame.shape[:2]
            if width > 640:
                new_width = 640
                new_height = int(height * (new_width / width))
                frame = cv2.resize(frame, (new_width, new_height))
            
            # Encode frame as JPEG
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            frame_bytes = buffer.tobytes()
            
            # Yield frame in multipart format
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            time.sleep(0.033)  # ~30 FPS
    finally:
        cap.release()

# API Routes
@app.get("/")
def root():
    return {
        "message": "C.S.E.N.S.E Fire & Smoke Detection API",
        "status": "running",
        "device": str(device)
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "fire-smoke-detection",
        "device": str(device),
        "active_streams": len(active_threads)
    }

@app.get("/stats")
def get_stats():
    return {
        "service": "Fire & Smoke Detection",
        "active_streams": len(active_threads),
        "device": str(device),
        "uptime": "running"
    }

@app.get("/video-stream/{stream_id}")
def video_stream(stream_id: str):
    """Serve live video stream for frontend"""
    if stream_id not in active_streams:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    stream_url = active_streams[stream_id]
    return StreamingResponse(
        generate_video_stream(stream_url),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

@app.get("/process-stream")
def process_stream(http_url: str, callback_url: str, stream_id: str = None, detection_type: str = "fire-smoke"):
    """Start fire/smoke detection on a stream"""
    if not stream_id:
        stream_id = f"fire_stream_{int(time.time())}"
    
    stop_event = Event()

    def detection_runner():
        run_fire_detection(http_url, callback_url, stop_event, stream_id)

    thread = Thread(target=detection_runner, daemon=True)
    thread.start()
    active_threads.append((thread, stop_event, stream_id))
    
    return {
        "status": "Fire/smoke detection started",
        "stream_id": stream_id
    }

@app.get("/stop-stream")
def stop_stream(stream_id: str = None):
    """Stop fire/smoke detection"""
    if stream_id:
        # Stop specific stream
        for i, (thread, stop_event, sid) in enumerate(active_threads):
            if sid == stream_id:
                stop_event.set()
                active_threads.pop(i)
                if stream_id in active_streams:
                    del active_streams[stream_id]
                return {"status": f"Stream {stream_id} stopped"}
        return {"status": "Stream not found"}
    else:
        # Stop all streams
        for thread, stop_event, sid in active_threads:
            stop_event.set()
        active_threads.clear()
        active_streams.clear()
        return {"status": "All detection threads stopped"}

# Print routes
print("🔍 ROUTES REGISTERED:")
for route in app.routes:
    if hasattr(route, 'path') and hasattr(route, 'methods'):
        print(f"➡️ {route.path} | methods: {route.methods}")

if __name__ == "__main__":
    import uvicorn
    print("🔥 Starting Fire & Smoke Detection API")
    print(f"📱 Device: {device}")
    print("🌐 Available endpoints:")
    print("   - GET  / - API info")
    print("   - GET  /health - Service health")
    print("   - GET  /process-stream - Start detection") 
    print("   - GET  /stop-stream - Stop detection")
    print("   - GET  /video-stream/{stream_id} - Live video")
    uvicorn.run(app, host="0.0.0.0", port=8001)
