# reader.py
import time
import cv2
import argparse
from multiprocessing import Process, Queue
import signal
import sys

def reader_loop(rtsp_url, frame_q, max_queue_size=5, read_fps=10):
    cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
    if not cap.isOpened():
        print("ERROR: could not open RTSP stream:", rtsp_url)
        return

    # Increase FPS for faster reading
    read_fps = 20  # Increased from 10
    max_queue_size = 4  # Reduced from 5
    read_interval = 1.0 / read_fps
    last_read = 0
    try:
        while True:
            now = time.time()
            if now - last_read < read_interval:
                time.sleep(0.002)
                continue
            last_read = now

            ret, frame = cap.read()
            if not ret or frame is None:
                print("Frame not received, waiting...")
                time.sleep(0.2)
                continue

            # If queue is full, skip (do not add frame)
            if frame_q.qsize() >= max_queue_size:
                continue
            frame_q.put((time.time(), frame))
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        print("Reader exiting")

def start_reader_proc(rtsp_url, frame_q, **kwargs):
    p = Process(target=reader_loop, args=(rtsp_url, frame_q), kwargs=kwargs, daemon=True)
    p.start()
    return p

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rtsp", required=True)
    parser.add_argument("--fps", type=int, default=8)
    args = parser.parse_args()
    q = Queue(maxsize=8)
    p = start_reader_proc(args.rtsp, q, read_fps=args.fps)
    try:
        while True:
            # just print queue size
            print("Queue size:", q.qsize())
            time.sleep(2)
    except KeyboardInterrupt:
        print("Main exiting")
        p.terminate()
        p.join()
        sys.exit(0)
