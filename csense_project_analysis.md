# 🔍 CSense — Full End-to-End Project Analysis Report

---

## 📌 Overview

**CSense** (C.SENSE) is a multi-tenant AI-powered video surveillance & analytics platform developed by **Airivu**. It provides real-time detection of security events via IP cameras, sends push notifications (FCM / Web Push), stores alerts in MongoDB, and exposes a web dashboard and CRM tool.

**Live Domain:** `https://csense.airivu.in`

---

## 🗂️ Project Root

**Location:** `/var/www/csense`

```
/var/www/csense/
├── backend/              ← Python FastAPI backend + all ML models
├── frontend/             ← React + Vite TypeScript dashboard
├── C_sense_CRM/          ← CRM sub-application (frontend + backend)
├── CsenseAgent/          ← Desktop agent app (Electron/EXE)
├── csense_dns/           ← DDNS service
├── Documentation/
├── ecosystem.config.js   ← PM2 process manager config
├── .env.template
└── requirements.txt
```

---

## ⚙️ Running Processes (PM2)

| PM2 ID | Name | Status | Memory |
|--------|------|--------|--------|
| **2** | `csense-backend` | 🟢 Online | 933 MB |
| **9** | `csense-detection-secure` | 🟢 Online | **1.4 GB** (100% CPU) |
| **8** | `crm-backend` | 🟢 Online | 17.5 MB |
| **10/11** | `crm-frontend` | 🔴 Stopped | — |

> The detection service uses the most resources (1.4 GB RAM, pegged at 100% CPU) running ML inference continuously.

---

## 🌐 Port Map

| Port | Service | Access |
|------|---------|--------|
| **8005** | CSense Backend (FastAPI/uvicorn) | Public (via nginx) |
| **8007** | Detection Service (unified detection endpoint) | Public |
| **8001** | CRM Backend (Python) | Public |
| **3000–3003** | Frontend (various Node/Next.js) | All interfaces |
| **80 / 443** | Nginx reverse proxy | Public |
| **27017** | MongoDB | localhost only |
| **6379** | Redis | Public (should be restricted) |
| **5432** | PostgreSQL | Public (should be restricted) |
| **11434** | Ollama LLM | localhost only |

---

## 🏗️ Architecture — End-to-End Flow

```
IP Camera (RTSP stream)
       │
       ▼
[CsenseAgent / Edge Device / Direct RTSP]
       │ frames (base64 JPG via WebSocket or HTTP)
       ▼
[Detection Service] ─── port 8007
  detection_models_fixed.py
       │
       ├── detects event (fall, fire, intrusion, etc.)
       ├── saves snapshot to /backend/snapshots/
       └── returns alert dict
       │
       ▼
[Backend API] ─── port 8005 (FastAPI)
  main.py (374,970 bytes — 8,787 lines)
       │
       ├── stores alert → MongoDB (csense_production_db)
       ├── sends WebSocket notification to browser
       ├── triggers FCM push notification (Firebase)
       └── triggers Web Push notification (VAPID)
       │
       ▼
[Frontend Dashboard] ─── React/Vite/TypeScript
  receives alert via WebSocket
  displays in Alerts tab
  shows snapshot image
       │
       ▼
[User (Mobile App / Web Browser)]
  receives FCM push notification
```

---

## 🤖 Detection Models — Full Breakdown

### Model Files (on disk)

| File | Size | Purpose |
|------|------|---------|
| `yolov8m-pose.pt` | **53.3 MB** | Fall detection (medium pose model) |
| `yolov8n-pose.pt` | **6.8 MB** | Fall detection (nano fallback) |
| `yolov8n.pt` | **6.5 MB** | Person detection (intrusion, crowd) |
| `optimized150.pt` | **52.0 MB** | Fire & smoke detection (custom YOLO) |
| `yolo-v9-t-384-license-plates-end2end.onnx` | **7.8 MB** | ANPR license plate detector |
| `cct_xs_v1_global.onnx` | **2.1 MB** | ANPR OCR — plate text recognition |

### Detection Use Cases Registered

| ID | Name | Model | Category |
|----|------|-------|----------|
| `fire_smoke_detection` | Fire & Smoke Detection | `FireSmokeDetectionModel` | ALERTING |
| `intrusion_after_hours` | Intrusion After Hours | `IntrusionDetectionModel` | ALERTING |
| `loitering_detection` | Loitering Detection | `LoiteringDetectionModel` | ALERTING |
| `anpr` | License Plate Recognition | `ANPRModel` | ANALYTICS |
| `fall_detection` | Fall Detection | `FallDetectionModel` | ALERTING |
| `crowd_detection` | Crowd Detection | `CrowdDetectionModel` | ALERTING |
| `parking_analysis` | Parking Analysis | `ParkingAnalysisModel` | ANALYTICS |
| `zone_intrusion_detection` | Zone Intrusion | `ZoneIntrusionModel` | ALERTING |
| `restricted_area_ph` | Restricted Area PH | `RestrictedAreaPHModel` | ALERTING |
| `worker_time` | Worker Time Tracking | `WorkerTimeModel` | ANALYTICS |

---

### 🔍 How Each Detector Works

#### 1. Fall Detection
- **Model:** YOLOv8m-Pose (`yolov8m-pose.pt`) → 17 COCO pose keypoints
- **Logic:** Body angle between shoulder center and hip center > **60°** = fall
- **Also checks:** Head below hip level (`head_y >= avg_hip_y - 30px`), body aspect ratio > 1.5
- **Confidence threshold:** 0.5 (keypoint visibility), alert at **0.85**
- **CPU/GPU:** Auto-detects CUDA; falls back to CPU

#### 2. Fire & Smoke Detection
- **Model:** Custom YOLO (`optimized150.pt` — trained 150 epochs)
- **Inference:** `conf=0.85`, `imgsz=640`, streaming batch
- **Fallback:** Roboflow API (currently **disabled** — NumPy compat issue)
- **Confidence threshold:** **0.85**

#### 3. ANPR (License Plate Recognition)
- **Framework:** `fast_alpr` library
- **Detector model:** `yolo-v9-t-384-license-plate-end2end`
- **OCR model:** `cct-xs-v1-global` (ONNX)
- **Confidence threshold:** **0.6**
- **Duplicate suppression:** 15-second cooldown per plate

#### 4. Worker Time Tracking
- **Same ANPR stack** as above
- **Entry:** First plate detection → logs `entry_time`
- **Exit:** No detection for **150 seconds** → calculates `time_on_premises`
- Stores entry/exit time, duration, snapshot

#### 5. Intrusion After Hours
- **Model:** YOLOv8n (`yolov8n.pt`) — person class (COCO class 0)
- **Confidence threshold:** **0.85**
- **Time logic:** Triggers only outside office hours (default 08:00–18:00)
- Supports weekends, custom holidays, full `pytz` timezone support (incl. `Australia/`)
- **Alert cooldown:** 30 seconds per camera

#### 6. Crowd Detection
- **Model:** YOLOv8n (`yolov8n.pt`)
- **Default crowd limit:** 3 people
- Frame resized to 320×240 for memory safety

---

## 🔔 Notification Pipeline — End-to-End

```
Detection Event Fires
        │
        ├──→ [Internal Alert Saved to MongoDB]
        │         collection: alerts
        │
        ├──→ [WebSocket Broadcast]
        │         notification_system.send_alert_notification()
        │         → send_real_time_alert() in main.py
        │         → all connected browser clients get instant update
        │
        └──→ [FCM Push Notification]
                  fcm_notification_service.py
                  firebase_admin SDK
                  
                  ┌─────────────────────────┐
                  │  Mobile token detected?  │
                  │  (len > 100, not 'BM')  │
                  └────────┬────────────────┘
                           │
              ┌────────────┴────────────────┐
              ▼                             ▼
        MOBILE FCM                    WEB FCM
    AndroidConfig(high)          WebpushConfig + VAPID
    APNSConfig(prio=10)         tag: csense_alert_{id}
    channel: csense_alerts      link: csense.airivu.in
    sound: default
```

### FCM Alert Message Format

```
Title: 🚨 Security Alert - {camera_name}
Body:  Detection: {detection_type} at {timestamp}

Data payload:
  - type: "security_alert"
  - alert_id, camera_id, detection_type, timestamp, confidence
  - click_action: "FLUTTER_NOTIFICATION_CLICK" (mobile)
```

### Invalid Token Cleanup
- Tokens returning `UnregisteredError` → marked `is_active=False`
- Short tokens (< 50 chars) → **deleted**
- TTL index on `fcm_tokens.expires_at` handles auto-expiry

---

## 💾 Database — MongoDB Schema

**DB Name:** `csense_production_db`  
**Connection:** `mongodb://csense_app@localhost:27017`

### Collections

| Collection | Purpose |
|-----------|---------|
| `users` | All user accounts (main + subusers) |
| `cameras` | Camera configs, encrypted RTSP URLs, use case assignments |
| `alerts` | Detection events + alert history per user |
| `notifications` | In-app notification feed |
| `fcm_tokens` | Push notification tokens (mobile + web) with TTL |
| `agents` | CsenseAgent instances |
| `pair_codes` | Agent pairing one-time codes |
| `agent_cameras` | Cameras discovered via agents |
| `streams` | Active RTSP stream sessions |
| `devices` | Edge devices (DVR/NVR) |
| `approved_devices` | Approved edge device registry |
| `parking_zones` | Defined parking zones per camera |
| `parking_events` | Parking entry/exit/violation events |
| `parking_analytics` | Aggregated daily parking stats |
| `user_login_logs` | Login/logout audit trail |
| `usecase_registry` | All available detection use cases |
| `customer_usecase_assignments` | Per-customer use case access |
| `organization_locations` | Location labels per org |

### User Schema Highlights

```json
{
  "email": "...",
  "password": "plaintext",           
  "accountType": "main|child",
  "parentUserId": "...",
  "is_active": true,
  "subscription_status": "trial|active|suspended",
  "fcm_token": "...",
  "onboarding_completed": false,
  "organization_name": "..."
}
```

### Camera Schema Highlights

```json
{
  "user_id": ObjectId,
  "name": "Camera Name",
  "rtsp_url": "rtsp://...",
  "rtsp_url_encrypted": "...",
  "assigned_usecase": ["fall_detection"],
  "active_usecase": ["fall_detection"],
  "detection_active": true,
  "is_online": false,
  "source": "agent|edge_device|direct",
  "restricted_zone": [[x,y], ...]
}
```

---

## 🖼️ Snapshot / Image Storage

- **Location:** `/var/www/csense/backend/snapshots/`
- **Served via:** FastAPI static mount → `https://csense.airivu.in/snapshots/{filename}`
- **Naming:** `{usecase}_{camera_id}_{YYYYMMDD_HHMMSS}.jpg`
- Snapshot also embedded as base64 in MongoDB alert document

---

## 🖥️ Frontend — React Dashboard

**Location:** `/var/www/csense/frontend/`  
**Stack:** React 18 + TypeScript + Vite + MUI + RadixUI + TailwindCSS + Recharts + Firebase SDK v12  
**Served at:** `https://csense.airivu.in`

### Pages

| Page | Description |
|------|-------------|
| Dashboard | Live camera grid + alert summary |
| Camera Setup | Add cameras (RTSP / DVR pairing) |
| Alerts / Histories | Alert list with snapshots |
| Parking Management | Zone config + occupancy |
| Parking Reports | Analytics charts |

---

## 🏢 CRM (C_sense_CRM)

**Access:** `https://crm.csense.airivu.in`  

- Customer management (list, view cameras, subscription status)
- Use case assignment per customer
- Subscription activate/suspend
- Shares same MongoDB as main backend

---

## 🔌 CsenseAgent (Desktop App)

- Windows EXE + Linux binary (~30 MB)
- Runs on local machine, discovers cameras via ONVIF/RTSP scan
- Pairs to cloud with one-time pair code
- Streams frames to detection service via WebSocket

---

## 🔐 Authentication

| Mechanism | Detail |
|-----------|--------|
| JWT (HS256) | 1440 min (24 hr) expiry |
| Password storage | ⚠️ Plain text |
| CORS | Whitelisted to csense.airivu.in domains + localhost |
| SubUser | `accountType=child` shares parent cameras |

---

## 🚨 Key Issues / Observations

> [!CAUTION]
> **Plain-text passwords** — `verify_password` does `password == stored_password`. bcrypt is imported but unused.

> [!WARNING]
> **Detection CPU at 100%** — `csense-detection-secure` is pegged. May need GPU or throttling.

> [!WARNING]  
> **Redis (6379) and PostgreSQL (5432) are publicly bound** — should be restricted to 127.0.0.1.

> [!NOTE]
> **crm-frontend is stopped** — PM2 IDs 10 & 11 both stopped. CRM web UI is inaccessible.

> [!NOTE]
> **Roboflow API disabled** — Fire detection only uses local YOLO (Roboflow disabled due to NumPy compat).

---

## 📊 Technology Stack Summary

| Layer | Technology |
|-------|-----------|
| Backend API | Python 3, FastAPI, uvicorn |
| Detection ML | Ultralytics YOLOv8, ONNX Runtime, OpenCV, PyTorch |
| ANPR | fast_alpr (YOLOv9 + CCT OCR) |
| Database | MongoDB (primary), SQLite (DDNS) |
| Auth | JWT (jose) |
| Push Notifications | Firebase Admin SDK (FCM), VAPID (Web Push) |
| Frontend | React 18, TypeScript, Vite, MUI, RadixUI, TailwindCSS |
| Process Manager | PM2 |
| Web Server | Nginx (reverse proxy 80/443) |
| Desktop Agent | Electron (packaged EXE/Linux binary) |
| Cloud Domain | `csense.airivu.in` |
