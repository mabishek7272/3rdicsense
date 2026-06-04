# alpr_engine.py
import os
import cv2
import time
import requests
from datetime import datetime
from fast_alpr import ALPR

# Configuration (tweak as needed or via env)
HTTP_CALLBACK = os.environ.get('ALPR_CALLBACK_URL', 'http://localhost:8003/alert')
DETECTION_INTERVAL = float(os.environ.get('DETECTION_INTERVAL', '3'))
DUPLICATE_TIMEOUT = float(os.environ.get('DUPLICATE_TIMEOUT', '15'))
SNAPSHOT_DIR = os.environ.get('SNAPSHOT_DIR', 'app/static/snapshots')

os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# Initialize your ALPR (adjust model names if yours differ)
alpr = ALPR(
    detector_model='yolo-v9-t-384-license-plate-end2end',
    ocr_model='cct-xs-v1-global-model'
)

def run_alpr_stream(http_url: str, callback_url: str = HTTP_CALLBACK, stop_event=None):
    print('Starting ALPR on', http_url)
    cap = cv2.VideoCapture(http_url)
    if not cap.isOpened():
        print('Failed to open stream')
        return

    last_detection_time = 0
    seen_plates = {}

    while True:
        if stop_event and stop_event.is_set():
            break
        ret, frame = cap.read()
        if not ret:
            time.sleep(1)
            continue

        now = time.time()
        if now - last_detection_time < DETECTION_INTERVAL:
            time.sleep(0.05)
            continue

        try:
            results = alpr.predict(frame)
            for res in results:
                plate = res.ocr.text.strip()
                conf = float(res.ocr.confidence)
                if conf < 0.6:
                    continue

                # avoid rapid duplicates
                if plate in seen_plates and now - seen_plates[plate] < DUPLICATE_TIMEOUT:
                    continue

                # save snapshot locally to send
                ts = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
                filename = f"plate_{plate}_{ts}.jpg"
                path = os.path.join(SNAPSHOT_DIR, filename)
                cv2.imwrite(path, frame)

                # POST to callback
                files = {'image': open(path, 'rb')}
                data = {
                    'label': 'plate_detected',
                    'plate': plate,
                    'confidence': conf,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                }
                try:
                    resp = requests.post(callback_url, data=data, files=files, timeout=5)
                    print('Alert posted', plate, resp.status_code)
                except Exception as e:
                    print('Failed to post alert', e)

                seen_plates[plate] = now

        except Exception as e:
            print('ALPR error', e)

        last_detection_time = now

    cap.release()
    print('ALPR stream closed')


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python alpr_engine.py <rtsp_or_http_stream_url>')
        sys.exit(1)
    run_alpr_stream(sys.argv[1])