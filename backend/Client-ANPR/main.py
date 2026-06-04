from fastapi import FastAPI, UploadFile, File, Form, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from threading import Thread, Event
import shutil, os, time
from datetime import datetime
from alpr_engine import run_alpr_stream

app = FastAPI()
received_alerts = []
active_threads = []

SNAPSHOT_DIR = "snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# Serve image snapshots
app.mount("/snapshots", StaticFiles(directory=SNAPSHOT_DIR), name="snapshots")

@app.post("/alert")
async def receive_alert(
    label: str = Form(...),
    plate: str = Form(...),
    confidence: float = Form(...),
    timestamp: str = Form(...),
    image: UploadFile = File(...)
):
    image_filename = f"{label}_{plate}_{timestamp.replace(':', '-').replace(' ', '_')}.jpg"
    image_path = os.path.join(SNAPSHOT_DIR, image_filename)
    with open(image_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    alert = {
        "label": label,
        "plate": plate,
        "confidence": confidence,
        "timestamp": timestamp,
        "image_path": f"snapshots/{image_filename}"
    }
    received_alerts.append(alert)
    print("📨 ALPR Alert received:", alert)
    return {"status": "ok", "plate": plate}

@app.get("/alerts")
def get_alerts():
    return {"alerts": received_alerts}

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "ANPR Detection",
        "port": 8003,
        "active_streams": len(active_threads)
    }

@app.get("/stats")
def get_stats():
    return {
        "service": "ANPR Detection",
        "total_alerts": len(received_alerts),
        "active_streams": len(active_threads),
        "uptime": "running"
    }

@app.get("/process-stream")
def process_stream(http_url: str = Query(...), callback_url: str = Query(...), stream_id: str = Query(None), detection_type: str = Query("anpr")):
    if not stream_id:
        stream_id = f"anpr_stream_{int(time.time())}"
    
    # Stop existing stream if it exists
    for i, (thread, stop_event) in enumerate(active_threads):
        if hasattr(thread, 'stream_id') and thread.stream_id == stream_id:
            print(f"🔄 Stopping existing ANPR stream {stream_id}")
            stop_event.set()
            active_threads.pop(i)
            break
    
    stop_event = Event()
    thread = Thread(target=run_alpr_stream, args=(http_url, callback_url, stop_event), daemon=True)
    thread.stream_id = stream_id  # Add stream ID to thread for tracking
    thread.start()
    active_threads.append((thread, stop_event))
    return {"status": f"ANPR detection started for stream {stream_id}", "stream_id": stream_id}

@app.get("/stop-stream")
def stop_stream(stream_id: str = Query(None)):
    if stream_id:
        # Stop specific stream
        for i, (thread, stop_event) in enumerate(active_threads):
            if hasattr(thread, 'stream_id') and thread.stream_id == stream_id:
                stop_event.set()
                active_threads.pop(i)
                return {"status": f"ANPR stream {stream_id} stopped"}
        return {"status": "Stream not found"}
    else:
        # Stop all streams
        for _, stop_event in active_threads:
            stop_event.set()
        active_threads.clear()
        return {"status": "All ANPR streams stopped"}

@app.get("/", response_class=HTMLResponse)
def root():
    html = "<h2>🚘 License Plate Alerts</h2><div style='display: flex; flex-wrap: wrap;'>"
    for alert in reversed(received_alerts):
        html += f"""
        <div style='margin: 10px; border: 1px solid #ccc; padding: 10px; width: 240px'>
            <img src='/{alert["image_path"]}' width='220' /><br>
            <strong>Plate:</strong> {alert['plate']}<br>
            <strong>Confidence:</strong> {alert['confidence']:.2f}<br>
            <small>{alert['timestamp']}</small>
        </div>
        """
    html += "</div>"
    return HTMLResponse(content=html)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)