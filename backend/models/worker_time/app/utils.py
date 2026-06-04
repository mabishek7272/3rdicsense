# app/utils.py
import os
from datetime import datetime

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def timestamp_str(ts=None):
    if ts is None:
        ts = datetime.now()
    if isinstance(ts, (int, float)):
        ts = datetime.fromtimestamp(ts)
    return ts.strftime('%Y-%m-%d %H:%M:%S')


def format_duration(seconds: float) -> str:
    seconds = int(round(seconds))
    hrs = seconds // 3600
    mins = (seconds % 3600) // 60
    secs = seconds % 60
    if hrs:
        return f"{hrs}h {mins}m {secs}s"
    if mins:
        return f"{mins}m {secs}s"
    return f"{secs}s"


def save_snapshot_bytes(directory: str, plate: str, image_bytes: bytes):
    ensure_dir(directory)
    ts = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    filename = f"plate_{plate}_{ts}.jpg"
    path = os.path.join(directory, filename)
    with open(path, 'wb') as f:
        f.write(image_bytes)
    return path