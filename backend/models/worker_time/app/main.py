from datetime import datetime
import os
import shutil
from fastapi import FastAPI, Form, File, UploadFile

app = FastAPI()

# Directory to store snapshots (ensure it exists)
SNAPSHOT_DIR = os.path.join(os.path.dirname(__file__), "static", "snapshots")
os.makedirs(SNAPSHOT_DIR, exist_ok=True)

# Vehicle tracking
entry_times = {}       # plate -> first detection time
last_seen_times = {}   # plate -> last detection time
EXIT_THRESHOLD = 15   # seconds

@app.post("/alert")
async def receive_alert(
    label: str = Form(...),
    plate: str = Form(...),
    confidence: float = Form(...),
    timestamp: str = Form(...),
    image: UploadFile = File(...)
):
    plate = plate.strip()
    now = datetime.now()

    # --- Save snapshot image ---
    image_filename = f"{label}_{plate}_{timestamp.replace(':', '-').replace(' ', '_')}.jpg"
    image_path = os.path.join(SNAPSHOT_DIR, image_filename)
    with open(image_path, "wb") as buffer:
        shutil.copyfileobj(image.file, buffer)

    # --- Entry detection ---
    if plate not in entry_times:
        entry_times[plate] = now
        last_seen_times[plate] = now
        print(f"🚗 Vehicle entered: {plate} at {now}")
        return {"status": "vehicle_entered", "plate": plate}

    # --- Duplicate within threshold (no exit yet) ---
    if (now - last_seen_times[plate]).total_seconds() < EXIT_THRESHOLD:
        last_seen_times[plate] = now
        return {"status": "duplicate_ignored", "plate": plate}

    # --- Exit detection ---
    time_on_premises = (now - entry_times[plate]).total_seconds()
    print(f"🚪 Vehicle exited: {plate} | time_on_premises={time_on_premises:.0f}s")

    # Reset so a re-entry will be counted as new
    del entry_times[plate]
    del last_seen_times[plate]

    return {
        "status": "vehicle_exited",
        "plate": plate,
        "time_on_premises": time_on_premises
    }