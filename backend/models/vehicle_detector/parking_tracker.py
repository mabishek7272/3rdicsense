"""
Parking Tracker - Based on YOLOv8 Vehicle Detection Model
"""
import math

class ParkingTracker:
    def __init__(self):
        self.center_points = {}
        self.id_count = 0
        self.parked_vehicles = {}  # id -> {start_time, zone_id, vehicle_type}
        self.movement_threshold = 25  # pixels
        self.stationary_frames = {}  # id -> frame_count
        self.min_stationary_frames = 10  # frames to consider parked

    def update(self, objects_rect, vehicle_types=None):
        objects_bbs_ids = []
        current_frame_ids = set()

        for i, rect in enumerate(objects_rect):
            x, y, w, h = rect
            cx = (x + x + w) // 2
            cy = (y + y + h) // 2
            vehicle_type = vehicle_types[i] if vehicle_types and i < len(vehicle_types) else 'car'

            same_object_detected = False
            for obj_id, pt in self.center_points.items():
                dist = math.hypot(cx - pt[0], cy - pt[1])

                if dist < 35:
                    # Update position
                    old_cx, old_cy = pt
                    movement = math.hypot(cx - old_cx, cy - old_cy)
                    
                    self.center_points[obj_id] = (cx, cy)
                    objects_bbs_ids.append([x, y, w, h, obj_id, vehicle_type])
                    current_frame_ids.add(obj_id)
                    
                    # Check if vehicle is stationary (parked)
                    if movement < self.movement_threshold:
                        self.stationary_frames[obj_id] = self.stationary_frames.get(obj_id, 0) + 1
                    else:
                        self.stationary_frames[obj_id] = 0
                        # Vehicle moved, remove from parked if it was parked
                        if obj_id in self.parked_vehicles:
                            del self.parked_vehicles[obj_id]
                    
                    same_object_detected = True
                    break

            if not same_object_detected:
                self.center_points[self.id_count] = (cx, cy)
                objects_bbs_ids.append([x, y, w, h, self.id_count, vehicle_type])
                current_frame_ids.add(self.id_count)
                self.stationary_frames[self.id_count] = 0
                self.id_count += 1

        # Clean up old tracking data
        new_center_points = {}
        new_stationary_frames = {}
        for obj_bb_id in objects_bbs_ids:
            _, _, _, _, object_id, _ = obj_bb_id
            if object_id in self.center_points:
                new_center_points[object_id] = self.center_points[object_id]
                new_stationary_frames[object_id] = self.stationary_frames.get(object_id, 0)

        self.center_points = new_center_points
        self.stationary_frames = new_stationary_frames

        # Remove parked vehicles that are no longer detected
        parked_to_remove = []
        for parked_id in self.parked_vehicles:
            if parked_id not in current_frame_ids:
                parked_to_remove.append(parked_id)
        
        for parked_id in parked_to_remove:
            del self.parked_vehicles[parked_id]

        return objects_bbs_ids

    def get_parked_vehicles(self):
        """Get currently parked vehicles"""
        parked = []
        for obj_id, frames in self.stationary_frames.items():
            if frames >= self.min_stationary_frames and obj_id in self.center_points:
                if obj_id not in self.parked_vehicles:
                    # Mark as newly parked
                    import time
                    self.parked_vehicles[obj_id] = {
                        'start_time': time.time(),
                        'position': self.center_points[obj_id]
                    }
                parked.append(obj_id)
        return parked