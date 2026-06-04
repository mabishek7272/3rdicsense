import time
import os
import cv2
import requests
from collections import deque, defaultdict
from multiprocessing import Process, Queue
from deep_sort_realtime.deepsort_tracker import DeepSort
from dotenv import load_dotenv
import threading

load_dotenv()

# Default config (env or fallback)
DEFAULT_LOITER_SECONDS = float(os.getenv("LOITER_SECONDS", 10))
VELOCITY_THRESH = float(os.getenv("VELOCITY_THRESH", 5.0))
HISTORY_LEN = int(os.getenv("HISTORY_LEN", 12))
ALERT_COOLDOWN = int(os.getenv("ALERT_COOLDOWN", 30))
ALERT_SAVE_DIR = os.getenv("ALERT_SAVE_DIR", "alerts")
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "")
SHOW_DISPLAY = os.getenv("SHOW_DISPLAY", "0") == "1"

os.makedirs(ALERT_SAVE_DIR, exist_ok=True)

def centroid_from_xyxy(xyxy):
    x1, y1, x2, y2 = xyxy
    cx = int((x1 + x2) / 2)
    cy = int((y1 + y2) / 2)
    return (cx, cy)

def save_alert_crop(frame, xyxy, track_id, ts):
    x1, y1, x2, y2 = map(int, xyxy)
    h, w = frame.shape[:2]
    x1 = max(0, min(x1, w-1))
    y1 = max(0, min(y1, h-1))
    x2 = max(0, min(x2, w-1))
    y2 = max(0, min(y2, h-1))
    crop = frame[y1:y2, x1:x2].copy() if y2 > y1 and x2 > x1 else frame.copy()
    filename = f"{ts:.0f}_track{track_id}.jpg"
    path = os.path.join(ALERT_SAVE_DIR, filename)
    cv2.imwrite(path, crop)
    return path

def loiter_logic(det_q, stop_event, loiter_seconds):
    tracker = DeepSort(max_age=30)
    pos_hist = defaultdict(lambda: deque(maxlen=HISTORY_LEN))
    first_seen = {}
    last_alert_ts = {}

    while not stop_event.is_set():
        try:
            ts, frame, dets = det_q.get(timeout=1)
        except:
            continue

        ds_dets = []
        for d in dets:
            x1, y1, x2, y2 = d["xyxy"]
            w = x2 - x1
            h = y2 - y1
            ds_dets.append(([x1, y1, w, h], d["conf"], "person"))

        tracks = tracker.update_tracks(ds_dets, frame=frame)
        now = time.time()

        for t in tracks:
            if not t.is_confirmed():
                continue
            tid = t.track_id
            l, top, w, h = t.to_ltwh()
            xyxy = (int(l), int(top), int(l + w), int(top + h))
            cx, cy = centroid_from_xyxy(xyxy)

            pos_hist[tid].append((now, (cx, cy)))
            if tid not in first_seen:
                first_seen[tid] = now

            hist = pos_hist[tid]
            speed = 9999.0
            if len(hist) >= 2:
                dist = 0.0
                for i in range(1, len(hist)):
                    prev = hist[i - 1]
                    curr = hist[i]
                    dt = curr[0] - prev[0]
                    if dt < 1e-6:
                        dt = 1e-6
                    dx = curr[1][0] - prev[1][0]
                    dy = curr[1][1] - prev[1][1]
                    dist += (dx * dx + dy * dy) ** 0.5
                total_time = hist[-1][0] - hist[0][0]
                if total_time < 1e-6:
                    total_time = 1e-6
                speed = dist / total_time

            cxs = [p[1][0] for p in hist]
            cys = [p[1][1] for p in hist]
            radius = max(max(cxs) - min(cxs), max(cys) - min(cys)) if len(cxs) > 1 else 9999

            time_in_view = now - first_seen[tid]

            if speed < VELOCITY_THRESH and radius < 80 and time_in_view > loiter_seconds:
                last_alert = last_alert_ts.get(tid, 0)
                if now - last_alert > ALERT_COOLDOWN:
                    print(f"[ALERT] track {tid} loitering: speed={speed:.2f}px/s, radius={radius:.1f}, t={int(time_in_view)}s")
                    img_path = save_alert_crop(frame, xyxy, tid, now)
                    payload = {
                        "track_id": tid,
                        "timestamp": now,
                        "time_in_view": time_in_view,
                        "speed": speed,
                        "radius": radius,
                        "image_path": img_path
                    }
                    if WEBHOOK_URL:
                        try:
                            requests.post(WEBHOOK_URL, json=payload, timeout=2)
                        except Exception as e:
                            print("Webhook send err:", e)
                    last_alert_ts[tid] = now

            # Debug draw
            cv2.rectangle(frame, (xyxy[0], xyxy[1]), (xyxy[2], xyxy[3]), (0, 255, 0), 2)
            cv2.putText(frame, f"ID:{tid}", (xyxy[0], max(0, xyxy[1] - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)

        # Always show live feed with detection
        cv2.imshow("loiter", frame)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

def run_loitering_detection(rtsp_url, callback_url=None, stop_event=None, loiter_seconds=None):
    """
    Run the full detection pipeline with given RTSP stream.
    - rtsp_url: stream to read
    - callback_url: unused in this snippet but can be added for alerts
    - stop_event: threading.Event() to gracefully stop the pipeline
    - loiter_seconds: override the default loiter threshold
    """

    from reader import start_reader_proc
    from detector import start_detector_proc

    if stop_event is None:
        stop_event = threading.Event()

    if loiter_seconds is None:
        loiter_seconds = DEFAULT_LOITER_SECONDS

    frame_q = Queue(maxsize=8)
    det_q = Queue(maxsize=16)

    rproc = start_reader_proc(rtsp_url, frame_q, read_fps=8)
    dproc = start_detector_proc(frame_q, det_q,
                                model_weights=os.getenv("YOLO_WEIGHTS", "yolov8n.pt"),
                                conf_thres=float(os.getenv("DETECTION_CONF", 0.35)))
    # Start loiter logic in a thread since it's blocking and we want to respect stop_event
    loiter_thread = threading.Thread(target=loiter_logic, args=(det_q, stop_event, loiter_seconds), daemon=True)
    loiter_thread.start()

    try:
        while not stop_event.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        # Clean up subprocesses
        rproc.terminate(); rproc.join()
        dproc.terminate(); dproc.join()
        # signal loiter thread to exit
        stop_event.set()
        loiter_thread.join()
        if SHOW_DISPLAY:
            cv2.destroyAllWindows()
