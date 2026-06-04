import os
import cv2
import time
from datetime import datetime
import requests
import asyncio
from insightface.app import FaceAnalysis

async def run_face_recognition(stream_id: str, rtsp_url: str, callback_url: str, active_streams_dict: dict):
    """
    Run Advanced Face Recognition using InsightFace (buffalo_l ONNX models).
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_dir = os.path.join(base_dir, "csense", "face_detection") # buffalo_l is inside here

    print(f"[{stream_id}] Loading InsightFace model from {model_dir}...")
    try:
        # Load the FaceAnalysis app pointing to the local directory
        app = FaceAnalysis(name='buffalo_l', root=model_dir, providers=['CPUExecutionProvider'])
        app.prepare(ctx_id=0, det_size=(640, 640))
    except Exception as e:
        print(f"[{stream_id}] Error loading InsightFace model: {e}")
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
    
    while True:
        if stream_id not in active_streams_dict or active_streams_dict[stream_id].get("status") == "stopping":
            break

        ret, frame = cap.read()
        if not ret:
            print(f"[{stream_id}] Failed to read frame or stream ended.")
            break
            
        frame_idx += 1
        
        # Process every 10th frame for efficiency
        if frame_idx % 10 != 0:
            continue

        try:
            faces = app.get(frame)
        except Exception as e:
            print(f"[{stream_id}] InsightFace inference error: {e}")
            faces = []
        
        current_time = time.time()
        
        if current_time - last_post_time > 2.0:
            detections = []
            
            for face in faces:
                bbox = face.bbox.astype(int).tolist()
                score = float(face.det_score)
                gender = "Male" if face.gender == 1 else "Female"
                age = int(face.age)
                # Face embedding vector (512-dim) can be used for matching
                
                detections.append({
                    "label": "face",
                    "confidence": score,
                    "box": bbox,
                    "metadata": {
                        "gender": gender,
                        "age": age,
                        "has_embedding": face.embedding is not None
                    }
                })
            
            if len(detections) > 0:
                payload = {
                    "stream_id": stream_id,
                    "detection_type": "advanced-face-recognition",
                    "timestamp": datetime.now().isoformat(),
                    "detections": detections
                }
                try:
                    requests.post(callback_url, json=payload, timeout=2)
                    print(f"[{stream_id}] Detected {len(detections)} faces.")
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
    print(f"[{stream_id}] Face recognition inference stopped.")
