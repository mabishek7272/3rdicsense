# detector.py
import time
from multiprocessing import Process, Queue
from ultralytics import YOLO
import numpy as np
import argparse
import signal
import sys

def detector_loop(frame_q, det_q, model_weights="yolov8n.pt", conf_thres=0.35, imgsz=640):
    print("Loading model:", model_weights)
    import torch
    torch.serialization.add_safe_globals([__import__('ultralytics.nn.tasks').nn.tasks.DetectionModel])
    torch.serialization.add_safe_globals([torch.nn.modules.container.Sequential])
    model = YOLO(model_weights)

    try:
        while True:
            ts, frame = frame_q.get()  # blocks
            # run inference
            # ultralytics can accept numpy frames
            results = model.predict(frame, imgsz=imgsz, conf=conf_thres, verbose=False)
            dets = []
            for r in results:
                if r.boxes is None:
                    continue
                boxes = r.boxes.xyxy.cpu().numpy()
                confs = r.boxes.conf.cpu().numpy()
                clss = r.boxes.cls.cpu().numpy()
                for (bb, conf, cls) in zip(boxes, confs, clss):
                    if int(cls) != 0:  # keep only person class (COCO 0)
                        continue
                    x1, y1, x2, y2 = map(int, bb)
                    dets.append({
                        "xyxy": [x1, y1, x2, y2],
                        "conf": float(conf)
                    })
            det_q.put((ts, frame, dets))
    except KeyboardInterrupt:
        pass
    finally:
        print("Detector exiting")

def start_detector_proc(frame_q, det_q, **kwargs):
    p = Process(target=detector_loop, args=(frame_q, det_q), kwargs=kwargs, daemon=True)
    p.start()
    return p

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", default="yolov8n.pt")
    args = parser.parse_args()
    fq = Queue(maxsize=8)
    dq = Queue(maxsize=16)
    p = start_detector_proc(fq, dq, model_weights=args.weights)
    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        p.terminate()
        p.join()
        sys.exit(0)
