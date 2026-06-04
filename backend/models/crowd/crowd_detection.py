import cv2
import os
from ultralytics import YOLO
from datetime import datetime
import time

# Load YOLOv8 nano model (fast, small)
model = YOLO("yolov8n.pt")

# IP Camera stream URL (change to your actual RTSP/HTTP URL)
video_url = "http://192.168.1.4:8080/video" 
cap = cv2.VideoCapture(video_url)

# Folder to save snapshots
SNAPSHOT_DIR = "snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# Crowd threshold
CROWD_LIMIT = 7

print("🚀 Crowd detection started in background (press Ctrl+C to stop)")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("❌ Failed to read from camera. Retrying in 5 seconds...")
            time.sleep(5)
            continue

        # Run YOLO person detection (class 0 = person)
        results = model(frame, stream=True, classes=[0])

        people_count = 0
        for result in results:
            for box in result.boxes:
                if float(box.conf[0]) > 0.5:  # Confidence threshold
                    people_count += 1

        if people_count >= CROWD_LIMIT:
            timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
            snapshot_path = os.path.join(SNAPSHOT_DIR, f"crowd_{timestamp}.jpg")
            cv2.imwrite(snapshot_path, frame)
            print(f"[{datetime.now()}] 🚨 Crowd detected ({people_count} people) — Snapshot saved: {snapshot_path}")

        # Small delay to reduce CPU usage
        time.sleep(0.5)

except KeyboardInterrupt:
    print("\n🛑 Stopped by user.")

finally:
    cap.release()
