import sys, re

file_path = "c:/Users/acer/Downloads/project/csense_source_code/csense/backend/detection_models_fixed.py"

with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

pattern = re.compile(r"class DetectionModelManager:.*?def get_available_models\(self\) -> List\[str\]:\s+.*?\s+return available\n", re.DOTALL)

new_content = """class DetectionModelManager:
    def __init__(self):
        print("🔄 Initializing optimized detection model manager (Lazy Loading)...")
        self.models = {}
        import torch
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.use_half_precision = torch.cuda.is_available()
        
        if torch.cuda.is_available():
            print(f"⚡ GPU acceleration enabled: {torch.cuda.get_device_name(0)}")
            print(f"💾 GPU Memory: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f}GB")
        else:
            print("💻 Using CPU processing")
            
        self._model_initializers = {
            "anpr": lambda: ANPRModel(),
            "worker_time_tracking": lambda: WorkerTimeModel(),
            "fall_detection": lambda: FallDetectionModel(),
            "fire_detection": lambda: FireDetectionModel(),
            "crowd_detection": lambda: CrowdDetectionModel(),
            "parking_analysis": lambda: ParkingAnalysisModel(),
            "loitering_detection": lambda: LoiteringDetectionModel(),
            "theft_detection": lambda: TheftDetectionModel(),
            "enhanced_loitering": lambda: EnhancedLoiteringDetectionModel(),
            "intrusion_detection": lambda: GeneralIntrusionDetectionModel(),
            "zone_intrusion_detection": lambda: IntrusionDetectionModel(),
        }
        
        try:
            from restricted_area_ph_detection import restricted_area_ph_detector
            self._restricted_area_ph_detector = restricted_area_ph_detector
        except Exception as e:
            self._restricted_area_ph_detector = None
            print(f"⚠️ Restricted Area - PH init error: {e}")

        self._load_all_intrusion_configs()
        print("✅ Detection Manager ready (Models will load on first request)")

    def _get_model(self, detection_type: str):
        if detection_type == "restricted_area_ph":
            return self._restricted_area_ph_detector
            
        if detection_type in self.models:
            return self.models[detection_type]
            
        if detection_type in self._model_initializers:
            print(f"⏳ Lazy loading model for '{detection_type}'...")
            import time
            start_time = time.time()
            try:
                model_instance = self._model_initializers[detection_type]()
                self.models[detection_type] = model_instance
                print(f"✅ Loaded '{detection_type}' in {time.time() - start_time:.2f}s")
                return model_instance
            except Exception as e:
                print(f"❌ Error lazy loading '{detection_type}': {e}")
                self.models[detection_type] = None
                return None
        
        print(f"⚠️ Unknown detection type requested: {detection_type}")
        return None

    def _load_all_intrusion_configs(self):
        try:
            import asyncio
            import threading
            from mongodb_database import mongo_db
            
            def run_load_all():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(mongo_db.get_all_intrusion_configs())
                finally:
                    new_loop.close()
            
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(run_load_all)
                configs = future.result(timeout=10)
                
                if configs:
                    intrusion_model = self._get_model("intrusion_detection")
                    if intrusion_model and hasattr(intrusion_model, '_apply_config_without_save'):
                        for config in configs:
                            camera_id = config.get("camera_id")
                            if camera_id:
                                intrusion_model._apply_config_without_save(camera_id, config)
                        print(f"✅ Applied {len(configs)} intrusion detection config(s) from DB")
        except Exception as e:
            print(f"⚠️ Error loading intrusion configurations on startup: {e}")
            
    def detect_batch(self, detection_type: str, frame_batch: list, camera_id: str = "default"):
        from typing import List, Optional, Dict
        normalized_type = detection_type.replace("-", "_")
        model = self._get_model(normalized_type)
        if not model:
            return [None] * len(frame_batch)
        if not getattr(model, 'enabled', True):
            return [None] * len(frame_batch)
            
        if normalized_type == "restricted_area_ph":
            results = []
            for frame_data in frame_batch:
                result = model.detect(frame_data, camera_id)
                results.append(result)
            return results
        
        max_batch_size = self._get_optimal_batch_size(normalized_type)
        if len(frame_batch) > max_batch_size:
            results = []
            for i in range(0, len(frame_batch), max_batch_size):
                chunk = frame_batch[i:i + max_batch_size]
                if hasattr(model, 'detect_batch'):
                    chunk_results = model.detect_batch(chunk, camera_id)
                else:
                    chunk_results = [model.detect(frame) for frame in chunk]
                results.extend(chunk_results)
            return results
        else:
            if hasattr(model, 'detect_batch'):
                return model.detect_batch(frame_batch, camera_id)
            else:
                return [model.detect(frame) for frame in frame_batch]

    def _get_optimal_batch_size(self, model_type: str) -> int:
        import torch
        if not torch.cuda.is_available():
            return 8
        gpu_memory_gb = torch.cuda.get_device_properties(0).total_memory / 1024**3
        batch_sizes = {
            'fall_detection': min(32, int(gpu_memory_gb * 4)),
            'fire_detection': min(64, int(gpu_memory_gb * 8)),
            'crowd_detection': min(48, int(gpu_memory_gb * 6)),
            'anpr': min(24, int(gpu_memory_gb * 3)),
            'worker_time_tracking': min(24, int(gpu_memory_gb * 3))
        }
        return batch_sizes.get(model_type, min(16, int(gpu_memory_gb * 2)))

    def get_available_models(self) -> list:
        from typing import List
        available = []
        for name, model in self.models.items():
            if model and getattr(model, 'enabled', True):
                available.append(name)
        for name in self._model_initializers.keys():
            if name not in self.models:
                available.append(name)
        if getattr(self, '_restricted_area_ph_detector', None) and getattr(self._restricted_area_ph_detector, 'enabled', True):
            if "restricted_area_ph" not in available:
                available.append("restricted_area_ph")
        return sorted(list(set(available)))
"""

if not pattern.search(text):
    print("Pattern not found!")
    sys.exit(1)

new_text = pattern.sub(new_content, text)

# double check it actually replaced
if len(new_text) == len(text):
    # Might be same length theoretically, but highly unlikely
    pass

with open(file_path, "w", encoding="utf-8") as f:
    f.write(new_text)

print("Replaced successfully!")
