import os
import cv2
import time
import torch
import requests
import base64
from ultralytics import YOLO

# Set device
device = "cuda" if torch.cuda.is_available() else "cpu"

# Load YOLOv8 model
model = YOLO("optimized150.pt").to(device)

def send_alert(callback_url, frame_number, confidence, label, image_path, stream_id="unknown"):
    """Send fire/smoke detection alert with base64 encoded image"""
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
            "confidence": float(confidence),
            "metadata": {
                "frame_number": frame_number,
                "label": label,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "detection_type": "fire-smoke",
                "image_base64": image_base64,
                "image_filename": os.path.basename(image_path) if os.path.exists(image_path) else None
            }
        }
        
        response = requests.post(callback_url, json=alert_data, timeout=5)
        if response.status_code == 200:
            print(f"🔥 {label} Alert sent with image | Confidence: {confidence:.2f} | Response: {response.status_code}")
        else:
            print(f"❌ Failed to send alert: HTTP {response.status_code}")
            
    except Exception as e:
        print(f"❌ Failed to send fire/smoke alert: {e}")

def run_fire_detection(stream_url, callback_url, stop_event, stream_id="unknown"):
    """Run fire/smoke detection with improved frame handling"""
    print(f"🔍 Starting fire/smoke detection from stream: {stream_url}")

    save_dir = "fire_smoke_frames"
    os.makedirs(save_dir, exist_ok=True)

    # Open video stream
    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        print(f"❌ Cannot open video stream: {stream_url}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_count = 0
    last_detection_time = 0

    while cap.isOpened() and not stop_event.is_set():
        ret = cap.grab()
        if not ret:
            print("⚠ Failed to grab frame. Retrying...")
            time.sleep(1)
            continue

        current_time = time.time()
        
        # Process frame every 10 seconds
        if current_time - last_detection_time < 10:
            continue

        success, frame = cap.retrieve()
        if not success:
            print("⚠ Failed to retrieve frame.")
            continue

        try:
            print(f"🔍 Processing frame {frame_count} at {time.strftime('%H:%M:%S')}")
            print("🔄 Running detection...")
            
            # Run detection
            results = model.predict(frame, conf=0.4, save=False, imgsz=960, device=device)
            
            if not results or not hasattr(results[0], 'boxes'):
                frame_count += 1
                last_detection_time = current_time
                continue

            # Process detections
            boxes = results[0].boxes
            if len(boxes) == 0:
                frame_count += 1
                last_detection_time = current_time
                continue

            output_frame = frame.copy()
            
            for box in boxes:
                cls_id = int(box.cls.item())
                confidence = float(box.conf.item())
                label = model.names[cls_id]

                if confidence > 0.4:  # Confidence threshold
                    # Draw bounding box
                    x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                    cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(output_frame, f"{label} {confidence:.2f}", 
                              (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 
                              0.6, (0, 0, 255), 2)

                    # Save detection image
                    timestamp = time.strftime("%Y%m%d_%H%M%S")
                    filename = os.path.join(save_dir, 
                        f"{label}_{timestamp}_{stream_id}_{frame_count:04d}.jpg")
                    
                    if cv2.imwrite(filename, output_frame):
                        print(f"💾 Saved detection image: {filename}")
                        send_alert(callback_url, frame_count, confidence, 
                                 label, filename, stream_id)
                    else:
                        print(f"❌ Failed to save image: {filename}")

            frame_count += 1
            last_detection_time = current_time

        except Exception as e:
            print(f"❌ Detection error: {e}")
            continue

    cap.release()
    print("✅ Fire/Smoke detection finished.")