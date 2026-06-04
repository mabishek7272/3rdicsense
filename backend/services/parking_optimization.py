"""
Parking Optimization - Phase 5 Implementation
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
import json

class ParkingOptimizer:
    def __init__(self):
        self.camera_sync_data = {}
        self.performance_metrics = {}
        
    async def sync_multi_camera_detection(self, camera_ids: List[str]):
        """Coordinate parking detection across multiple cameras"""
        try:
            from mongodb_connection import async_db
            
            # Get all parking events from last hour across cameras
            one_hour_ago = datetime.now() - timedelta(hours=1)
            
            all_events = []
            for camera_id in camera_ids:
                events_cursor = async_db.parking_events.find({
                    "camera_id": camera_id,
                    "timestamp": {"$gte": one_hour_ago}
                })
                
                async for event in events_cursor:
                    event["camera_id"] = camera_id
                    all_events.append(event)
            
            # Detect cross-camera vehicle movements
            vehicle_movements = self._analyze_cross_camera_movements(all_events)
            
            # Update global parking state
            await self._update_global_parking_state(vehicle_movements)
            
            print(f"✅ Synced parking data across {len(camera_ids)} cameras")
            return {"synced_cameras": len(camera_ids), "movements_detected": len(vehicle_movements)}
            
        except Exception as e:
            print(f"❌ Multi-camera sync error: {e}")
            return {"error": str(e)}
    
    def _analyze_cross_camera_movements(self, events: List[Dict]) -> List[Dict]:
        """Analyze vehicle movements between cameras"""
        movements = []
        
        # Group events by license plate if available
        plate_events = {}
        for event in events:
            plate = event.get("metadata", {}).get("license_plate")
            if plate:
                if plate not in plate_events:
                    plate_events[plate] = []
                plate_events[plate].append(event)
        
        # Detect movements between cameras
        for plate, plate_event_list in plate_events.items():
            if len(plate_event_list) > 1:
                # Sort by timestamp
                sorted_events = sorted(plate_event_list, key=lambda x: x.get("timestamp", datetime.now()))
                
                for i in range(len(sorted_events) - 1):
                    current = sorted_events[i]
                    next_event = sorted_events[i + 1]
                    
                    if current["camera_id"] != next_event["camera_id"]:
                        movements.append({
                            "license_plate": plate,
                            "from_camera": current["camera_id"],
                            "to_camera": next_event["camera_id"],
                            "timestamp": next_event["timestamp"]
                        })
        
        return movements
    
    async def _update_global_parking_state(self, movements: List[Dict]):
        """Update global parking state based on movements"""
        try:
            from mongodb_connection import async_db
            
            # Store cross-camera movements
            if movements:
                await async_db.parking_movements.insert_many(movements)
                print(f"📊 Stored {len(movements)} cross-camera movements")
                
        except Exception as e:
            print(f"❌ Global state update error: {e}")
    
    async def analyze_historical_patterns(self, camera_id: str, days: int = 30):
        """Analyze historical parking patterns"""
        try:
            from mongodb_connection import async_db
            
            # Get historical data
            start_date = datetime.now() - timedelta(days=days)
            events_cursor = async_db.parking_events.find({
                "camera_id": camera_id,
                "timestamp": {"$gte": start_date}
            })
            
            events = []
            async for event in events_cursor:
                events.append(event)
            
            # Analyze patterns
            patterns = {
                "peak_hours": self._find_peak_hours(events),
                "avg_occupancy": self._calculate_avg_occupancy(events),
                "violation_trends": self._analyze_violation_trends(events),
                "duration_patterns": self._analyze_duration_patterns(events)
            }
            
            # Store analysis results
            await async_db.parking_analytics.update_one(
                {"camera_id": camera_id},
                {"$set": {
                    "historical_patterns": patterns,
                    "analyzed_at": datetime.now(),
                    "analysis_period_days": days
                }},
                upsert=True
            )
            
            return patterns
            
        except Exception as e:
            print(f"❌ Historical analysis error: {e}")
            return {}
    
    def _find_peak_hours(self, events: List[Dict]) -> List[int]:
        """Find peak parking hours"""
        hourly_counts = [0] * 24
        
        for event in events:
            if event.get("event_type") == "vehicle_parked" and event.get("timestamp"):
                hour = event["timestamp"].hour
                hourly_counts[hour] += 1
        
        # Find top 3 peak hours
        peak_hours = sorted(range(24), key=lambda x: hourly_counts[x], reverse=True)[:3]
        return peak_hours
    
    def _calculate_avg_occupancy(self, events: List[Dict]) -> float:
        """Calculate average occupancy rate"""
        parked_events = [e for e in events if e.get("event_type") == "vehicle_parked"]
        left_events = [e for e in events if e.get("event_type") == "vehicle_left"]
        
        if not parked_events:
            return 0.0
        
        # Simplified occupancy calculation
        avg_parked = len(parked_events)
        avg_left = len(left_events)
        avg_occupancy = max(0, avg_parked - avg_left)
        
        return round(avg_occupancy / max(1, len(parked_events)) * 100, 2)
    
    def _analyze_violation_trends(self, events: List[Dict]) -> Dict:
        """Analyze parking violation trends"""
        violations = [e for e in events if e.get("event_type") == "parking_violation"]
        
        # Group by day of week
        daily_violations = [0] * 7
        for violation in violations:
            if violation.get("timestamp"):
                day_of_week = violation["timestamp"].weekday()
                daily_violations[day_of_week] += 1
        
        return {
            "total_violations": len(violations),
            "violations_by_day": daily_violations,
            "peak_violation_day": daily_violations.index(max(daily_violations)) if violations else 0
        }
    
    def _analyze_duration_patterns(self, events: List[Dict]) -> Dict:
        """Analyze parking duration patterns"""
        durations = [e.get("duration_minutes", 0) for e in events if e.get("duration_minutes", 0) > 0]
        
        if not durations:
            return {"avg_duration": 0, "max_duration": 0, "short_term_percentage": 0}
        
        avg_duration = sum(durations) / len(durations)
        max_duration = max(durations)
        short_term = len([d for d in durations if d <= 60])  # <= 1 hour
        short_term_percentage = (short_term / len(durations)) * 100
        
        return {
            "avg_duration": round(avg_duration, 1),
            "max_duration": max_duration,
            "short_term_percentage": round(short_term_percentage, 1)
        }
    
    async def optimize_detection_intervals(self, camera_id: str):
        """Optimize detection intervals based on activity patterns"""
        try:
            patterns = await self.analyze_historical_patterns(camera_id, days=7)
            
            # Adjust intervals based on peak hours
            peak_hours = patterns.get("peak_hours", [])
            current_hour = datetime.now().hour
            
            if current_hour in peak_hours:
                # More frequent detection during peak hours
                optimal_interval = 60  # 1 minute
            else:
                # Standard interval during off-peak
                optimal_interval = 120  # 2 minutes
            
            # Update detection service
            await self._update_detection_interval(camera_id, optimal_interval)
            
            return {"optimal_interval": optimal_interval, "peak_hours": peak_hours}
            
        except Exception as e:
            print(f"❌ Interval optimization error: {e}")
            return {"error": str(e)}
    
    async def _update_detection_interval(self, camera_id: str, interval: int):
        """Update detection service interval"""
        try:
            import requests
            from main import create_access_token
            
            # This would update the detection service configuration
            # For now, just log the optimization
            print(f"🔧 Optimized detection interval for {camera_id}: {interval}s")
            
        except Exception as e:
            print(f"❌ Detection interval update error: {e}")

# Global optimizer instance
parking_optimizer = ParkingOptimizer()

async def run_optimization_tasks():
    """Background task for parking optimization"""
    while True:
        try:
            # Run optimization every 30 minutes
            await asyncio.sleep(1800)
            
            from mongodb_connection import async_db
            
            # Get all cameras with parking detection
            cameras_cursor = async_db.cameras.find({"detection_type": "parking-analysis"})
            camera_ids = []
            
            async for camera in cameras_cursor:
                camera_ids.append(str(camera["_id"]))
            
            if camera_ids:
                # Run multi-camera sync
                await parking_optimizer.sync_multi_camera_detection(camera_ids)
                
                # Optimize intervals for each camera
                for camera_id in camera_ids:
                    await parking_optimizer.optimize_detection_intervals(camera_id)
            
            print("✅ Parking optimization cycle completed")
            
        except Exception as e:
            print(f"❌ Optimization task error: {e}")
            await asyncio.sleep(300)  # Wait 5 minutes on error