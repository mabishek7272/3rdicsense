import cv2
from ultralytics import YOLO
from datetime import datetime
import time
import requests
import json
import asyncio
import os

async def run_yolo_inference(stream_id: str, rtsp_url: str, callback_url: str, detection_type: str, active_streams_dict: dict):
    """
    Run generic YOLO inference in a background loop for custom .pt models.
    Supports: atm-face-cover, ppe-hairnet-gloves
    """
    # Determine model path
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    if detection_type == "atm-face-cover":
        model_path = os.path.join(base_dir, "csense", "face_Cover_for_atm", "best (3).pt")
    elif detection_type == "ppe-hairnet-gloves":
        model_path = os.path.join(base_dir, "csense", "hairnet_gloves_detector", "best (5).pt")
    else:
        print(f"[{stream_id}] Unknown YOLO detection type: {detection_type}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    if not os.path.exists(model_path):
        print(f"[{stream_id}] Model not found at {model_path}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    print(f"[{stream_id}] Loading YOLO model {model_path}...")
    model = YOLO(model_path)
    
    cap = cv2.VideoCapture(rtsp_url)

    if not cap.isOpened():
        print(f"[{stream_id}] Cannot open stream {rtsp_url}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    active_streams_dict[stream_id]["status"] = "running"
    
    frame_idx = 0
    last_post_time = time.time()
    
    while True:
        if stream_id not in active_streams_dict or active_streams_dict[stream_id].get("status") == "stopping":
            break

        ret, frame = cap.read()
        if not ret:
            print(f"[{stream_id}] Failed to read frame or stream ended.")
            break
            
        frame_idx += 1
        
        # Process every 5th frame for efficiency
        if frame_idx % 5 != 0:
            continue

        results = model.predict(frame, conf=0.5, verbose=False)
        
        current_time = time.time()
        
        if current_time - last_post_time > 2.0:
            detections = []
            
            if results and len(results) > 0 and results[0].boxes:
                boxes = results[0].boxes
                for i in range(len(boxes)):
                    conf = float(boxes.conf[i].cpu().numpy())
                    cls_id = int(boxes.cls[i].cpu().numpy())
                    label = model.names[cls_id] if model.names else str(cls_id)
                    
                    # Use normalized coordinates (xyxyn) so frontend can draw percentages easily
                    bbox = boxes.xyxyn[i].cpu().numpy().tolist()
                    
                    detections.append({
                        "label": label,
                        "confidence": conf,
                        "box": bbox
                    })
            
            if len(detections) > 0:
                payload = {
                    "stream_id": stream_id,
                    "detection_type": detection_type,
                    "timestamp": datetime.now().isoformat(),
                    "detections": detections
                }
                try:
                    requests.post(callback_url, json=payload, timeout=2)
                    print(f"[{stream_id}] Posted {len(detections)} {detection_type} detections.")
                except Exception as e:
                    pass # Ignore callback failures
            last_post_time = current_time
            
        # Yield to event loop
        await asyncio.sleep(0.01)

    cap.release()
    try:
        del active_streams_dict[stream_id]
    except KeyError:
        pass
    print(f"[{stream_id}] YOLO inference stopped.")
