import os
import cv2
import csv
import time
import math
import torch
import requests
import base64
from ultralytics import YOLO

# Set device
device = "cuda" if torch.cuda.is_available() else "cpu"

# Load YOLOv8-pose model to device
model = YOLO("yolov8m-pose.pt").to(device)

def compute_shoulder_hip_angle(keypoints, confidences):
    try:
        # Left shoulder = 5, Left hip = 11 (based on COCO keypoints)
        if confidences[5] < 0.5 or confidences[11] < 0.5:
            return None
        dx = keypoints[11][0] - keypoints[5][0]
        dy = keypoints[11][1] - keypoints[5][1]
        angle_rad = math.atan2(dy, dx)
        angle_deg = abs(math.degrees(angle_rad))
        return angle_deg
    except Exception as e:
        print(f"⚠ Error in angle calculation: {e}")
        return None

def send_alert(callback_url, frame_number, angle_logged, image_path, stream_id="unknown"):
    """Send fall detection alert with base64 encoded image"""
    try:
        # Convert image to base64 for JSON transmission
        image_base64 = None
        if os.path.exists(image_path):
            with open(image_path, "rb") as img_file:
                image_data = img_file.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')

        alert_data = {
            "cameraId": stream_id,
            "type": "fall-detection",
            "message": f"Fall detected at frame {frame_number}",
            "confidence": 0.95,
            "metadata": {
                "frame_number": frame_number,
                "angles": angle_logged,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "detection_type": "fall-detection",
                "image_base64": image_base64,  # Include image data
                "image_filename": os.path.basename(image_path) if os.path.exists(image_path) else None
            }
        }
        
        response = requests.post(callback_url, json=alert_data, timeout=5)
        if response.status_code == 200:
            print(f"📤 Fall Alert sent with image | Frame: {frame_number} | Response: {response.status_code}")
        else:
            print(f"❌ Failed to send alert: HTTP {response.status_code}")
    except Exception as e:
        print(f"❌ Failed to send fall alert: {e}")

def run_fall_detection(stream_url, callback_url, stop_event):
    print(f"🔍 Starting fall detection from: {stream_url}")

    save_dir = "fall_frames"
    os.makedirs(save_dir, exist_ok=True)

    # Use the provided stream_url directly (should be RTSP)
    cap = cv2.VideoCapture(stream_url)
    if not cap.isOpened():
        print(f"❌ Cannot open video stream: {stream_url}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = int(fps * 3) if fps > 0 else 90  # Process every 3 seconds
    frame_count = 0
    last_detection_time = 0

    csv_path = "alerts.csv"
    csv_exists = os.path.exists(csv_path)
    csv_file = open(csv_path, mode="a", newline="")
    csv_writer = csv.writer(csv_file)
    if not csv_exists:
        csv_writer.writerow(["frame", "person_id", "angle", "status"])

    while cap.isOpened() and not stop_event.is_set():
        ret = cap.grab()
        if not ret:
            print("⚠ Failed to grab frame. Exiting...")
            break

        current_time = time.time()
        
        # Only process every 3 seconds
        if current_time - last_detection_time < 3:
            time.sleep(0.05)
            continue

        success, frame = cap.retrieve()
        if not success:
            print("⚠ Failed to retrieve frame.")
            frame_count += 1
            continue

        try:
            print(f"🔍 Running fall detection on frame {frame_count}...")
            results = model.predict(frame, conf=0.25, save=False, imgsz=960, device=device)
            if not results or not hasattr(results[0], 'keypoints') or results[0].keypoints is None:
                print("⚠ No keypoints detected.")
                frame_count += 1
                last_detection_time = current_time
                continue
        except Exception as e:
            print(f"❌ Model prediction error: {e}")
            frame_count += 1
            last_detection_time = current_time
            continue

        output_frame = frame.copy()
        alert_this_frame = False
        angle_logged = {}

        keypoints_all = results[0].keypoints.xy
        confidences_all = results[0].keypoints.conf
        classes = results[0].boxes.cls.cpu().tolist() if results[0].boxes else []

        for i, keypoints_tensor in enumerate(keypoints_all):
            if len(classes) > i and int(classes[i]) != 0:  # 0 = person
                continue

            keypoints = keypoints_tensor.detach().cpu().numpy()
            confidences = confidences_all[i].detach().cpu().numpy() if confidences_all is not None else None
            if confidences is None:
                continue

            angle = compute_shoulder_hip_angle(keypoints, confidences)
            alert = "No Alert"

            if angle is not None:
                x, y = int(keypoints[5][0]), int(keypoints[5][1])
                cv2.putText(output_frame, f"Angle: {angle:.2f}", (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

                if angle < 40 or angle > 140:
                    alert = "Alert"
                    alert_this_frame = True
                    cv2.putText(output_frame, "⚠ FALL DETECTED", (x, y - 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 0, 255), 3)
                    angle_logged[i] = round(angle, 2)

            csv_writer.writerow([frame_count, i, f"{angle:.2f}" if angle else "N/A", alert])

        # Draw bounding boxes for detected persons
        if hasattr(results[0], 'boxes') and results[0].boxes is not None:
            boxes = results[0].boxes.xyxy.detach().cpu().numpy()
            for box in boxes:
                x1, y1, x2, y2 = map(int, box)
                cv2.rectangle(output_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

        if alert_this_frame:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = os.path.join(save_dir, f"fall_detected_{timestamp}_{frame_count:04d}.jpg")
            success = cv2.imwrite(filename, output_frame)
            
            if success:
                print(f"💾 Saved fall detection image: {filename}")
                send_alert(callback_url, frame_count, angle_logged, filename)
            else:
                print(f"❌ Failed to save image: {filename}")

        frame_count += 1
        last_detection_time = current_time

    cap.release()
    csv_file.close()
    print("✅ Fall detection finished.")
