import sys, re

file_path = "c:/Users/acer/Downloads/project/csense_source_code/csense/backend/detection_models_fixed.py"

with open(file_path, "r", encoding="utf-8") as f:
    text = f.read()

# I'll replace the DetectionModelManager again with a more robust version
pattern = re.compile(r"class DetectionModelManager:.*?return sorted\(list\(set\(available\)\)\)", re.DOTALL)

new_content = """class DetectionModelManager:
    def __init__(self):
        print("🔄 Initializing optimized detection model manager (True Lazy Loading)...")
        self.models = {}
        import torch
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.use_half_precision = torch.cuda.is_available()
        
        if torch.cuda.is_available():
            print(f"⚡ GPU acceleration enabled: {torch.cuda.get_device_name(0)}")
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
        
        # Restricted Area is special, it already exists as a global instance
        try:
            from restricted_area_ph_detection import restricted_area_ph_detector
            self.models["restricted_area_ph"] = restricted_area_ph_detector
        except Exception as e:
            print(f"⚠️ Restricted Area - PH registration error: {e}")

        # Start loading intrusion configs in background WITHOUT blocking __init__
        import threading
        threading.Thread(target=self._load_all_intrusion_configs, daemon=True).start()
        print("✅ Detection Manager ready (Models will load on first request)")

    def _get_model(self, detection_type: str):
        normalized_type = detection_type.replace("-", "_")
        
        if normalized_type in self.models:
            return self.models[normalized_type]
            
        if normalized_type in self._model_initializers:
            print(f"⏳ Lazy loading model for '{normalized_type}'...")
            import time
            start_time = time.time()
            try:
                model_instance = self._model_initializers[normalized_type]()
                self.models[normalized_type] = model_instance
                print(f"✅ Loaded '{normalized_type}' in {time.time() - start_time:.2f}s")
                return model_instance
            except Exception as e:
                print(f"❌ Error lazy loading '{normalized_type}': {e}")
                self.models[normalized_type] = None
                return None
        
        # Check if it was restricted-area-ph which might have been normalized
        if normalized_type == "restricted_area_ph" and "restricted_area_ph" in self.models:
            return self.models["restricted_area_ph"]

        print(f"⚠️ Unknown detection type requested: {normalized_type}")
        return None

    def _load_all_intrusion_configs(self):
        \"\"\"Load intrusion configurations in background to facilitate fast startup\"\"\"
        try:
            import asyncio
            import time
            from mongodb_database import mongo_db
            
            # Wait a few seconds for database initialization maybe?
            # Actually, mongo_db is a global instance, it should be fine but the loop might not be ready.
            # We'll use a local loop to fetch then apply.
            
            def run_load_all():
                new_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(new_loop)
                try:
                    return new_loop.run_until_complete(mongo_db.get_all_intrusion_configs())
                except:
                    return None
                finally:
                    new_loop.close()
            
            configs = run_load_all()
            if configs:
                # This will trigger lazy load of intrusion_detection if not yet loaded
                intrusion_model = self._get_model("intrusion_detection")
                if intrusion_model and hasattr(intrusion_model, '_apply_config_without_save'):
                    for config in configs:
                        camera_id = config.get("camera_id")
                        if camera_id:
                            intrusion_model._apply_config_without_save(camera_id, config)
                    print(f"✅ Applied {len(configs)} intrusion detection config(s) from DB (Async Background)")
        except Exception as e:
            # Silent fail for background init to keep it clean
            pass
            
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
        return sorted(list(set(available)))"""

if not pattern.search(text):
    print("Pattern not found!")
    sys.exit(1)

new_text = pattern.sub(new_content, text)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(new_text)

print("Replaced successfully (V2 - Truly Lazy)!")
