import cv2
import numpy as np
from ultralytics import YOLO
from collections import OrderedDict
from datetime import datetime
import time
import requests
import json
import asyncio

class HeadlessPeopleCounter:
    """Headless people detection and tracking system for Barista Analytics"""

    def __init__(self, model_path='yolov8n.pt', confidence_threshold=0.4):
        self.model = YOLO(model_path)
        self.confidence_threshold = confidence_threshold

        self.people_data = OrderedDict()
        self.active_people = set()
        self.total_people_detected = 0

        self.stats = {
            'current_count': 0,
            'peak_count': 0,
            'average_time_spent': 0
        }

    def detect_and_count(self, frame):
        current_time = datetime.now()

        # YOLOv8 detection with ByteTrack
        results = self.model.track(
            frame,
            persist=True,
            conf=self.confidence_threshold,
            classes=[0], # Person class
            tracker="bytetrack.yaml",
            verbose=False
        )

        detected_ids = set()

        if results and len(results) > 0 and results[0].boxes and results[0].boxes.id is not None:
            track_ids = results[0].boxes.id.cpu().numpy().astype(int)

            for track_id in track_ids:
                detected_ids.add(track_id)
                if track_id not in self.people_data:
                    self._register_new_person(track_id, current_time)
                else:
                    self._update_person(track_id, current_time)

        self._check_exits(detected_ids, current_time)
        
        self.stats['current_count'] = len(detected_ids)
        if self.stats['current_count'] > self.stats['peak_count']:
            self.stats['peak_count'] = self.stats['current_count']
            
        return self.stats

    def _register_new_person(self, track_id, entry_time):
        self.total_people_detected += 1
        self.people_data[track_id] = {
            'entry_time': entry_time,
            'last_seen': entry_time,
            'total_time_seconds': 0,
            'is_active': True,
        }
        self.active_people.add(track_id)

    def _update_person(self, track_id, current_time):
        person = self.people_data[track_id]
        person['last_seen'] = current_time
        if person['is_active']:
            time_spent = (current_time - person['entry_time']).total_seconds()
            person['total_time_seconds'] = float(time_spent)

    def _check_exits(self, detected_ids, current_time):
        for track_id in list(self.active_people):
            if track_id not in detected_ids:
                person = self.people_data[track_id]
                if person['is_active']:
                    time_since_seen = (current_time - person['last_seen']).total_seconds()
                    # If not seen for 2 seconds, consider exited
                    if time_since_seen > 2.0:
                        person['is_active'] = False
                        self.active_people.remove(track_id)

async def run_barista_inference(stream_id: str, rtsp_url: str, callback_url: str, active_streams_dict: dict):
    """
    Run Barista Object Tracking in a background loop.
    Posts updates to callback_url.
    """
    counter = HeadlessPeopleCounter(model_path='yolov8n.pt')
    cap = cv2.VideoCapture(rtsp_url)

    if not cap.isOpened():
        print(f"[{stream_id}] Cannot open stream {rtsp_url}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    active_streams_dict[stream_id]["status"] = "running"
    
    frame_idx = 0
    last_post_time = time.time()
    
    while True:
        # Check if requested to stop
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

        stats = counter.detect_and_count(frame)
        
        current_time = time.time()
        # Post to callback every 2 seconds if count > 0 to avoid flooding
        if current_time - last_post_time > 2.0:
            if stats['current_count'] > 0:
                payload = {
                    "stream_id": stream_id,
                    "detection_type": "barista-analytics",
                    "timestamp": datetime.now().isoformat(),
                    "detections": [{
                        "label": "person",
                        "count": stats['current_count'],
                        "peak_count": stats['peak_count'],
                        "confidence": 1.0,
                        "metadata": {
                            "total_detected_today": counter.total_people_detected
                        }
                    }]
                }
                try:
                    requests.post(callback_url, json=payload, timeout=2)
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
    print(f"[{stream_id}] Barista inference stopped.")
