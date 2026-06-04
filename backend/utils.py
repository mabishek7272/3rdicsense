import csv
import time
import math
import json
import numpy as np
import cv2

def normalized_to_pixels(poly_norm, width, height):
    """Convert normalized polygon [(x,y) in 0..1] to pixel coords."""
    return np.array([[int(x * width), int(y * height)] for x, y in poly_norm], dtype=np.int32)

def point_in_polygon(point_xy, polygon_pts):
    """Return True if point is inside polygon (cv2 pointPolygonTest)."""
    x, y = point_xy
    return cv2.pointPolygonTest(polygon_pts, (float(x), float(y)), False) >= 0

def bottom_center(box):
    """Bottom-center (x, y) of a bbox [x1,y1,x2,y2]."""
    x1, y1, x2, y2 = box
    cx = int((x1 + x2) / 2)
    cy = int(y2)
    return cx, cy

def ensure_polygon(poly):
    if not poly or len(poly) < 3:
        raise ValueError("Restricted zone polygon needs at least 3 points. Use select_zone.py to create one.")

def load_zones(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    poly = data.get("polygon_norm", [])
    ensure_polygon(poly)
    return poly

def write_log_row(csv_path, data_row):
    header = ["timestamp_iso", "frame_idx", "x", "y", "conf", "bbox_x1", "bbox_y1", "bbox_x2", "bbox_y2"]
    write_header = False
    try:
        with open(csv_path, "r", newline="", encoding="utf-8") as _:
            pass
    except FileNotFoundError:
        write_header = True
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if write_header:
            writer.writerow(header)
        writer.writerow(data_row)