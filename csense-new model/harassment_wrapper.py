import os
import cv2
import numpy as np
import tensorflow as tf
from tensorflow import keras
import time
from datetime import datetime
import requests
import asyncio
from collections import deque

async def run_harassment_inference(stream_id: str, rtsp_url: str, callback_url: str, active_streams_dict: dict):
    """
    Run Women Harassment Detection using Keras CNN-LSTM model.
    Maintains a rolling window of 15 frames.
    """
    SEQUENCE_LENGTH = 15
    FRAME_HEIGHT = 160
    FRAME_WIDTH = 160
    DECISION_THRESHOLD = 0.7

    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, "csense", "women_harrasment", "scvd_cnn_lstm_v2.h5")

    if not os.path.exists(model_path):
        print(f"[{stream_id}] Model not found at {model_path}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    print(f"[{stream_id}] Loading Keras model {model_path}...")
    try:
        model = keras.models.load_model(model_path)
    except Exception as e:
        print(f"[{stream_id}] Error loading model: {e}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    cap = cv2.VideoCapture(rtsp_url)

    if not cap.isOpened():
        print(f"[{stream_id}] Cannot open stream {rtsp_url}")
        active_streams_dict[stream_id]["status"] = "failed"
        return

    active_streams_dict[stream_id]["status"] = "running"
    
    frame_idx = 0
    last_post_time = time.time()
    
    # Store recent processed frames
    frame_queue = deque(maxlen=SEQUENCE_LENGTH)
    
    while True:
        if stream_id not in active_streams_dict or active_streams_dict[stream_id].get("status") == "stopping":
            break

        ret, frame = cap.read()
        if not ret:
            print(f"[{stream_id}] Failed to read frame or stream ended.")
            break
            
        frame_idx += 1
        
        # Sample every 6th frame to match the original sample_rate=6 in extract_frames
        if frame_idx % 6 != 0:
            continue

        # Preprocess frame
        resized_frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))
        rgb_frame = cv2.cvtColor(resized_frame, cv2.COLOR_BGR2RGB)
        
        frame_queue.append(rgb_frame)
        
        current_time = time.time()
        
        # Once we have 15 frames and it's been 2 seconds since last post
        if len(frame_queue) == SEQUENCE_LENGTH and (current_time - last_post_time > 2.0):
            # Format input
            frames_array = np.array(list(frame_queue), dtype="float32")
            frames_array = (frames_array / 127.5) - 1.0 # Normalize -1 to 1
            
            # Predict
            input_tensor = np.expand_dims(frames_array, axis=0)
            prediction = model.predict(input_tensor, verbose=0)
            probability = float(prediction[0][0])
            
            is_harassment = probability >= DECISION_THRESHOLD
            
            # Only post if harassment is detected or occasionally for heartbeat
            if is_harassment or (current_time - last_post_time > 10.0):
                payload = {
                    "stream_id": stream_id,
                    "detection_type": "harassment-detection",
                    "timestamp": datetime.now().isoformat(),
                    "detections": [{
                        "label": "HARASSMENT" if is_harassment else "NORMAL",
                        "confidence": probability,
                        "metadata": {
                            "threshold": DECISION_THRESHOLD,
                            "frames_analyzed": SEQUENCE_LENGTH
                        }
                    }]
                }
                
                try:
                    requests.post(callback_url, json=payload, timeout=2)
                    if is_harassment:
                        print(f"[{stream_id}] 🚨 HARASSMENT DETECTED! Prob: {probability:.3f}")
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
    print(f"[{stream_id}] Harassment inference stopped.")
