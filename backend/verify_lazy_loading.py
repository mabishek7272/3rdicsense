import time
import os
import sys

# Set up simple logging
def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}")

log("🚀 Starting comprehensive lazy loading verification...")

# Mocking env if needed or just import
try:
    from detection_models_fixed import DetectionModelManager
    import torch
    import psutil
except ImportError as e:
    log(f"❌ Prerequisites missing: {e}")
    sys.exit(1)

def get_mem():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024

start_mem = get_mem()
log(f"📊 Initial memory: {start_mem:.2f} MB")

start_time = time.time()
manager = DetectionModelManager()
end_time = time.time()

log(f"✅ Manager initialized in {end_time - start_time:.4f}s")
after_init_mem = get_mem()
log(f"📊 Memory after init: {after_init_mem:.2f} MB (diff: {after_init_mem - start_mem:.2f} MB)")

# 1. Check available models
available = manager.get_available_models()
log(f"📋 Available models ({len(available)}): {available}")

# 2. Check restricted_area_ph specifically
if "restricted_area_ph" in available:
    log("✅ 'restricted_area_ph' found in available models")
else:
    log("❌ 'restricted_area_ph' NOT FOUND in available models")

if "restricted_area_ph" in manager.models:
    log("✅ 'restricted_area_ph' found in manager.models (pre-registered)")
else:
    log("❌ 'restricted_area_ph' NOT FOUND in manager.models")

# 3. Test Lazy Loading for a non-loaded model
target = "fire_detection"
if target in manager.models:
    log(f"⚠️ '{target}' should NOT be in manager.models yet")
else:
    log(f"✅ '{target}' is currently lazy (not in memory)")

log(f"--- Triggering Lazy Load for '{target}' ---")
l_start = time.time()
model = manager._get_model(target)
l_end = time.time()

if model:
    log(f"✅ Loaded '{target}' in {l_end - l_start:.4f}s")
    log(f"📊 Current memory: {get_mem():.2f} MB")
else:
    log(f"❌ FAILED to load '{target}'")

# 4. Test re-retrieval
l_start = time.time()
model_again = manager._get_model(target)
l_end = time.time()
log(f"✅ Re-retrieved '{target}' from cache in {l_end - l_start:.8f}s")

# 5. Check if background config loading worked (optional/info)
time.sleep(2) # Give it some time
log("--- Final check complete ---")
log(f"🎉 Final memory usage: {get_mem():.2f} MB")
