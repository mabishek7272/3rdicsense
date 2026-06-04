# alpr_engine.py

import os
import cv2
import time
import requests
from datetime import datetime
from threading import Event
from fast_alpr import ALPR

SNAPSHOT_DIR = "snapshots"
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

alpr = ALPR(
    detector_model="yolo-v9-t-384-license-plate-end2end",
    ocr_model="cct-xs-v1-global-model"
)

DETECTION_INTERVAL = 3  # Run detection every 3 seconds
DUPLICATE_TIMEOUT = 15  # Avoid same plate for 15 seconds

def run_alpr_stream(http_url: str, callback_url: str, stop_event: Event):
    print(f"🔍 Starting ALPR on stream: {http_url}")
    cap = cv2.VideoCapture(http_url)
    if not cap.isOpened():
        print(f"❌ Failed to open stream: {http_url}")
        return

    last_detection_time = 0
    seen_plates = {}
    frame_count = 0

    while not stop_event.is_set() and cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            print("⚠️ Frame read failed. Retrying...")
            time.sleep(1)
            continue

        frame_count += 1
        current_time = time.time()

        # Only process every 3 seconds
        if current_time - last_detection_time < DETECTION_INTERVAL:
            time.sleep(0.05)  # Small sleep to prevent high CPU usage
            continue

        try:
            print(f"🔍 Running ALPR detection on frame {frame_count}...")
            results = alpr.predict(frame)
            
            for result in results:
                plate = result.ocr.text.strip()
                conf = result.ocr.confidence
                now = time.time()

                # Skip if confidence too low
                if conf < 0.6:
                    continue

                # Avoid duplicate alerts for same plate
                if plate in seen_plates and now - seen_plates[plate] < DUPLICATE_TIMEOUT:
                    print(f"⏭️ Skipping duplicate plate: {plate}")
                    continue

                seen_plates[plate] = now
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                filename = f"plate_{plate}_{timestamp.replace(':', '-').replace(' ', '_')}.jpg"
                image_path = os.path.join(SNAPSHOT_DIR, filename)
                cv2.imwrite(image_path, frame)

                print(f"📸 Detected plate: {plate} | Confidence: {conf:.2f}")

                with open(image_path, "rb") as img_file:
                    files = {"image": img_file}
                    data = {
                        "label": "plate_detected",
                        "plate": plate,
                        "confidence": conf,
                        "timestamp": timestamp
                    }
                    response = requests.post(callback_url, data=data, files=files)
                    print(f"📤 Sent alert for plate: {plate} | Status: {response.status_code}")

            last_detection_time = current_time

        except Exception as e:
            print(f"❌ ALPR error: {e}")
            last_detection_time = current_time  # Still update time to avoid rapid retries

    cap.release()
    print("🛑 ALPR stream closed.")
