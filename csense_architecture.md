# CSense — Full System Architecture & End-to-End Analysis

> **Platform:** CSense (C.SENSE) — Multi-tenant AI-powered Video Surveillance & Analytics  
> **Developer:** Airivu  
> **Live URL:** https://csense.airivu.in  
> **Source Root:** `c:\Users\acer\Downloads\project\csense_source_code\csense`

---

## 1. Repository Layout

```
csense/
├── backend/                 ← Python FastAPI backend + all ML models (101 files)
│   ├── main.py              ← 8,787 lines — monolith API entry point
│   ├── detection_models_fixed.py  ← 2,515 lines — all 10 ML detectors
│   ├── mongodb_database.py  ← 1,332 lines — all DB operations (ORM-style)
│   ├── notification_system.py
│   ├── fcm_notification_service.py
│   ├── usecase_registry.py
│   ├── permission_middleware.py
│   ├── edge_api.py / edge_proxy_handler.py / edge_device_management.py
│   ├── services/            ← Parking analytics, DB, zones, reports (5 files)
│   ├── models/              ← Crowd, loitering, theft, vehicle, worker_time
│   ├── *.pt / *.onnx        ← Pre-trained YOLO & ONNX model weights
│   └── snapshots/           ← Runtime alert screenshot storage
│
├── frontend/                ← React 18 + TypeScript + Vite dashboard
│   └── src/
│       ├── components/      ← 80 components
│       ├── services/api.ts  ← Unified API client (652 lines)
│       ├── pages/           ← ParkingManagement, ParkingReports, CameraSetup
│       ├── contexts/        ← Auth, Theme, Notification context providers
│       ├── hooks/           ← Custom React hooks
│       └── types/           ← TypeScript type definitions
│
├── C_sense_CRM/             ← CRM sub-application
│   ├── backend/app/
│   │   └── routers/         ← auth, customers, alerts, devices, subscriptions,
│   │                           usecases, resellers, dashboard (10 files)
│   └── frontend/src/        ← React CRM UI
│
├── CsenseAgent/             ← Desktop agent (Electron EXE — 30 MB)
├── csense_dns/              ← DDNS service (SQLite DB)
├── ecosystem.config.js      ← PM2 process config (port 8054 RTSP manager)
├── ssl/                     ← TLS certificates
└── validate_env.py          ← Environment validation utility
```

---

## 2. Process Map (PM2)

| PM2 ID | Name | Port | Resource | Role |
|--------|------|------|----------|------|
| 2 | `csense-backend` | 8005 | 933 MB | Main FastAPI API |
| 9 | `csense-detection-secure` | 8007 | **1.4 GB / 100% CPU** | Unified ML detection loop |
| 8 | `crm-backend` | 8001 | 17.5 MB | CRM FastAPI |
| 10/11 | `crm-frontend` | 3000–3003 | 🔴 Stopped | CRM React UI |

> ⚠️ Detection service pegs CPU at 100% due to continuous YOLO inference without GPU or throttling.

---

## 3. Port Map

| Port | Service | Exposure |
|------|---------|---------|
| **80 / 443** | Nginx reverse proxy | Public |
| **8005** | CSense Backend (FastAPI/uvicorn) | Via Nginx |
| **8007** | Detection Service (unified endpoint) | Via Nginx |
| **8001** | CRM Backend | Via Nginx |
| **3000–3003** | Frontend (Node/Vite dev server) | Local |
| **8054** | RTSP Stream Manager | Internal |
| **27017** | MongoDB | Localhost only ✅ |
| **11434** | Ollama LLM | Localhost only ✅ |
| **6379** | Redis | ⚠️ Publicly bound |
| **5432** | PostgreSQL | ⚠️ Publicly bound |

---

## 4. End-to-End Request & Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│              CAMERA INGESTION LAYER                             │
│                                                                 │
│  IP Camera (RTSP)                                               │
│       │                                                         │
│       ├── Direct RTSP URL (main user adds via frontend)         │
│       ├── via CsenseAgent (Windows EXE, ONVIF scan → pair code) │
│       └── via Edge Device / DVR (edge_api.py sync)             │
└──────────────────────┬──────────────────────────────────────────┘
                       │ base64 JPEG frames via WebSocket/HTTP
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│              DETECTION SERVICE  (port 8007)                     │
│              detection_models_fixed.py                          │
│                                                                 │
│  10 Detection Models loaded at startup:                         │
│  ┌─────────────────────────────────────────────────────┐        │
│  │ ANPRModel          → YOLOv9 ONNX + CCT OCR ONNX    │        │
│  │ WorkerTimeModel    → same ALPR stack                │        │
│  │ FallDetectionModel → YOLOv8m-Pose (17 keypoints)   │        │
│  │ FireDetectionModel → Custom YOLO (optimized150.pt)  │        │
│  │ IntrusionDetection → YOLOv8n + pytz timezone logic  │        │
│  │ CrowdDetection     → YOLOv8n (resize 320×240)       │        │
│  │ LoiteringDetection → YOLOv8n + dwell time tracking  │        │
│  │ ParkingAnalysis    → YOLOv8n + zone polygon match   │        │
│  │ ZoneIntrusion      → polygon-based person detection  │        │
│  │ RestrictedAreaPH   → polygon + person detection      │        │
│  └─────────────────────────────────────────────────────┘        │
│                                                                 │
│  Each detector:                                                 │
│    1. Decodes base64 frame → OpenCV numpy array                 │
│    2. Runs YOLO inference                                       │
│    3. Saves snapshot → /backend/snapshots/{usecase}_{cam}_{ts}.jpg │
│    4. Returns alert dict with base64 image + image_url          │
└──────────────────────┬──────────────────────────────────────────┘
                       │ alert dict (JSON)
                       ▼
┌─────────────────────────────────────────────────────────────────┐
│              BACKEND API  (port 8005)                           │
│              main.py  — 8,787 lines (FastAPI monolith)          │
│                                                                 │
│  On receiving a detection alert:                                │
│   ① mongo_db.create_alert() → saves to alerts collection       │
│   ② notification_system.send_alert_notification()              │
│      └─→ send_real_time_alert() → WebSocket broadcast          │
│   ③ fcm_notification_service.send_alert_notification()         │
│      ├─→ Mobile FCM (AndroidConfig high + APNSConfig prio 10)  │
│      └─→ Web FCM (WebpushConfig + VAPID + csense.airivu.in)    │
│                                                                 │
│  Key Router includes inside main.py:                           │
│   • edge_router        (/api/edge/...)                          │
│   • usecase_router     (/api/usecases/...)                      │
│   • crm_router         (/api/crm/...)                          │
│   • notification_router(/api/notifications/...)                 │
│   • alert_api_router   (/api/alerts/...)                        │
│   • parking_analytics  (/api/parking/...)                       │
│   • Static mount       (/snapshots/...)                         │
│                                                                 │
│  Middleware stack:                                              │
│   → subscription_middleware (suspension check per request)      │
│   → CORSMiddleware (allowlist: csense.airivu.in + localhost)   │
│   → PermissionMiddleware (camera view/modify per user)         │
│                                                                 │
│  Auth: JWT HS256, 1440min expiry, via OAuth2PasswordBearer     │
│  Startup tasks: Mongo init, FCM TTL index, edge device tables, │
│                 parking DB, use case seeding                    │
└──────────────────────┬──────────────────────────────────────────┘
                       │
          ┌────────────┼─────────────────┐
          ▼            ▼                 ▼
   MongoDB        WebSocket          FCM Push
  (alerts,       broadcast to      (Mobile + Web)
  cameras,        browser
  users...)
          │
          ▼
┌─────────────────────────────────────────────────────────────────┐
│              FRONTEND DASHBOARD  (React/Vite/TS)                │
│              frontend/src/                                      │
│                                                                 │
│  Key components:                                                │
│  • Dashboard.tsx       (82 KB) — live camera grid + stats       │
│  • Alerts.tsx          (67 KB) — alert feed with snapshots      │
│  • CamerasSimplified.tsx(70 KB) — camera add/manage flow       │
│  • WelcomeScreen.tsx   (99 KB) — onboarding + landing page     │
│  • Settings.tsx        (42 KB) — user/org/notification config  │
│  • Management.tsx      (47 KB) — usecase assignment UI         │
│  • EnhancedManagement.tsx(37 KB) — advanced camera controls    │
│  • AgentStatus.tsx     — CsenseAgent status + pairing          │
│  • ParkingManagement.jsx — zone drawing + occupancy             │
│  • ParkingReports.jsx  — Recharts analytics charts              │
│                                                                 │
│  API client (api.ts):                                           │
│   • authAPI    — login, signup, onboarding, profile            │
│   • apiService — detection start/stop, alerts, stats, edge     │
│   • zoneAPI    — set/get restricted zones, intrusion zones      │
│   • useApiHealth(), useDetectionStats(), useAlerts() — hooks   │
│                                                                 │
│  Auth token: localStorage('csense_auth_token') → JWT Bearer    │
│  WebSocket: connects to backend for real-time alert updates     │
│  FCM SDK: registers service worker for browser push notifs     │
└─────────────────────────────────────────────────────────────────┘
```

---

## 5. Authentication & Multi-Tenancy Flow

```
POST /api/auth/login
 → verify email + plaintext password (⚠️ bcrypt imported but unused)
 → create JWT (HS256, sub=email, 1440 min)
 → return { access_token, user }

JWT flow on every request:
 → OAuth2PasswordBearer(tokenUrl="api/auth/login")
 → get_current_user() decodes JWT → looks up user in MongoDB
 → get_current_active_user() → subscription_status check
 → subscription_middleware → blocks suspended accounts on /api/detection/

User types:
 • accountType = "main"   → owns cameras, has direct access
 • accountType = "child"  → subuser, shares parent's cameras
   └─ camera queries use parentUserId for DB fetch
   └─ camera creation re-routes to parent user

SubUser management: subuser_management.py + subuser_service.py
```

---

## 6. Database Schema — MongoDB (`csense_production_db`)

```
Connection: mongodb://csense_app@localhost:27017

Collections:
┌─────────────────────────────┬────────────────────────────────────────────────┐
│ Collection                  │ Key Fields                                     │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ users                       │ email, password (plaintext!), accountType,     │
│                             │ parentUserId, is_active, subscription_status,  │
│                             │ onboarding_completed, fcm_token, org_name      │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ cameras                     │ user_id(ObjectId), name, rtsp_url,             │
│                             │ rtsp_url_encrypted, assigned_usecase[],        │
│                             │ active_usecase[], detection_active, is_online, │
│                             │ source (agent|edge_device|direct),             │
│                             │ restricted_zone [[x,y]…]                       │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ alerts                      │ user_id, camera_id, type, message, confidence, │
│                             │ timestamp, image_url, metadata{image_base64}   │
│                             │ (also embedded alerts[] array per user doc)    │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ notifications               │ user_id, type, title, message, priority,       │
│                             │ category, read, timestamp, metadata            │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ fcm_tokens                  │ user_id, fcm_token, is_active, expires_at      │
│                             │ TTL index on expires_at → auto-expiry          │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ agents                      │ CsenseAgent instances                          │
│ pair_codes                  │ One-time pairing codes (1hr expiry)            │
│ agent_cameras               │ Cameras discovered via agents                  │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ devices                     │ DVR/NVR edge devices                           │
│ approved_devices            │ Approved edge device registry                  │
│ streams                     │ Active RTSP stream sessions                    │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ parking_zones               │ Defined zones per camera_id                    │
│ parking_events              │ Entry/exit/violation events                     │
│ parking_analytics           │ Aggregated daily stats                          │
├─────────────────────────────┼────────────────────────────────────────────────┤
│ user_login_logs             │ Login/logout audit trail                       │
│ usecase_registry            │ All available detection use cases               │
│ customer_usecase_assignments│ Per-customer use case access (CRM assigns)     │
│ organization_locations      │ Location labels per org                        │
└─────────────────────────────┴────────────────────────────────────────────────┘
```

---

## 7. ML Detection Models — Deep Dive

| Model | File | Algorithm | Confidence | Notes |
|-------|------|-----------|-----------|-------|
| **Fall Detection** | `yolov8m-pose.pt` | 17 COCO pose keypoints, body angle > 60°, head below hip | 0.85 | CUDA→CPU fallback |
| **Fire & Smoke** | `optimized150.pt` | Custom YOLO (150 epoch), batch inference, imgsz=640 | 0.85 | Roboflow disabled (NumPy compat issue) |
| **ANPR** | `yolo-v9-t-384-license-plates-end2end.onnx` + `cct_xs_v1_global.onnx` | fast_alpr library (YOLOv9 + CCT OCR) | 0.6 | 15s cooldown per plate |
| **Worker Time** | Same ALPR | ANPR entry/exit, 150s no-detection = exit | 0.6 | Tracks time_on_premises |
| **Intrusion After Hours** | `yolov8n.pt` | Person (class 0), time gate by pytz timezone | 0.85 | 30s cooldown; AU timezone support |
| **Crowd Detection** | `yolov8n.pt` | Person count > limit (default 3), resize 320×240 | 0.85 | Memory-safe single frame |
| **Loitering** | `yolov8n.pt` | Person dwell time tracking | 0.85 | models/loitering/ |
| **Parking Analysis** | `yolov8n.pt` | Zone polygon occupancy matching | — | services/parking_*.py |
| **Zone Intrusion** | `yolov8n.pt` | Polygon + person detection | 0.85 | zones_{cam_id}.json |
| **Restricted Area PH** | `yolov8n.pt` | Polygon gate, hard stop trigger | 0.85 | restricted_area_ph_detection.py |

**Frame input format:** base64 JPEG → `cv2.imdecode()` → numpy array → YOLO inference  
**Output format:** `{ type, message, confidence, metadata: { image_base64, image_url, ... } }`  
**Snapshot storage:** `backend/snapshots/{usecase}_{cam_id}_{YYYYMMDD_HHMMSS}.jpg`  
**FastAPI static mount:** `GET /snapshots/{filename}` → served as static file

---

## 8. FCM Notification Pipeline

```
Detection Alert Fired
        │
        ├─ 1. MongoDB: alerts.insert_one(alert_doc)
        │
        ├─ 2. WebSocket: notification_system.send_alert_notification(user_email, alert)
        │         └─→ main.send_real_time_alert() → broadcast to all active WS clients
        │
        └─ 3. FCM: fcm_notification_service.send_alert_notification(tokens, alert_data)
                   Title: "🚨 Security Alert - {camera_name}"
                   Body:  "Detection: {type} at {timestamp}"
                   │
                   ├─ Mobile token (len > 100, not 'BM'):
                   │   AndroidConfig(priority=high, channel=csense_alerts, sound=default)
                   │   APNSConfig(priority=10, badge=1)
                   │   data: { click_action: FLUTTER_NOTIFICATION_CLICK, alert_id, ... }
                   │
                   └─ Web token (starts with 'BM' or short):
                       WebpushConfig(tag=csense_alert_{id}, renotify=True)
                       WebpushFCMOptions(link=https://csense.airivu.in)

Token Lifecycle:
 • Stored in fcm_tokens collection with expires_at TTL index
 • UnregisteredError → marked is_active=False
 • Tokens < 50 chars → deleted immediately
 • TTL index = auto-expire without manual GC
```

---

## 9. CRM Sub-Application (`C_sense_CRM`)

**URL:** https://crm.csense.airivu.in  
**Backend:** Python FastAPI (`C_sense_CRM/backend/app/`) on port 8001  
**Frontend:** React + Vite + TailwindCSS (`C_sense_CRM/frontend/src/`)  
**Database:** Shares same `csense_production_db` MongoDB

### CRM API Routers

| Router File | Prefix | Key Functions |
|-------------|--------|---------------|
| `auth.py` | `/auth` | CRM admin login, JWT |
| `customers.py` | `/customers` | List, view, activate/suspend customers |
| `alerts.py` | `/alerts` | View all customer alerts |
| `devices.py` | `/devices` | Camera device management |
| `subscriptions.py` | `/subscriptions` | trial → active → suspended |
| `usecases.py` | `/usecases` | Assign/revoke use cases per customer |
| `resellers.py` | `/resellers` | Reseller management |
| `dashboard.py` | `/dashboard` | Metrics overview |

The `main.py` backend also exposes `/api/crm/customers` (via `crm_router` in `usecase_registry.py`) which the CRM frontend calls to list and manage all users.

---

## 10. CsenseAgent (Desktop App)

| Attribute | Detail |
|-----------|--------|
| **Package** | Windows EXE (`csense-agent-gui.exe` — 30 MB), Linux binary |
| **Framework** | Electron (packaged) |
| **Discovery** | ONVIF/RTSP scan of local network |
| **Pairing** | One-time pair code (backend: `/api/agent/generate-pair-code`, 1hr TTL) |
| **Streaming** | Captured frames → base64 JPEG → WebSocket to detection service |
| **Registry** | Agent stored in `agents` collection, cameras in `agent_cameras` |

---

## 11. DDNS Service (`csense_dns`)

| Attribute | Detail |
|-----------|--------|
| **DB** | SQLite (`csense_ddns.db`) |
| **Purpose** | Dynamic DNS — updates domain record when IP changes |
| **Process Config** | `csense_dns/ecosystem.config.js` |

---

## 12. Nginx Reverse Proxy Routing

```
https://csense.airivu.in
 ├── /api/*           → proxy_pass http://localhost:8005  (main backend)
 ├── /snapshots/*     → proxy_pass http://localhost:8005  (static images)
 ├── /detect/*        → proxy_pass http://localhost:8007  (detection service)
 └── /                → React SPA (built frontend dist/)

https://crm.csense.airivu.in
 ├── /api/*           → proxy_pass http://localhost:8001  (CRM backend)
 └── /                → CRM React SPA
```

---

## 13. Frontend Service Layer (`api.ts`)

```typescript
// Auth token management
setAuthToken(token)     → localStorage('csense_auth_token')
getAuthToken()          → reads from memory or localStorage
clearAuthToken()        → on 401 (non-login) endpoint

// API groups
authAPI.login()                        → POST /api/auth/login
authAPI.signup()                       → POST /api/auth/signup
authAPI.getUserCameras()               → GET  /api/user/cameras
authAPI.generatePairCode()             → POST /api/agent/generate-pair-code
authAPI.discoverCameras(config)        → POST /api/cameras/discover-advanced
apiService.startDetection()            → POST /api/detection/start
apiService.getAlerts()                 → GET  /api/alerts (poll every 5s)
apiService.getEdgeDevices()            → GET  /api/edge/devices
apiService.setRestrictedAreaZone()     → POST /api/restricted-area-ph/set-zone/{id}
zoneAPI.setIntrusionZone()             → POST /api/detection/zone-intrusion/set-zone/{id}

// React hooks (auto-polling)
useApiHealth()       → polls /api/health every 30s
useDetectionStats()  → polls /api/stats every 10s
useAlerts()          → polls /api/alerts every 5s
```

---

## 14. State Management (Frontend)

| Concern | Mechanism |
|---------|-----------|
| Auth state | React Context (`contexts/`) + localStorage JWT |
| Real-time alerts | WebSocket listener in `AppWithNotifications.tsx` |
| Camera list | Component-level useState + authAPI.getUserCameras() |
| Detection status | useDetectionStats() custom hook (10s poll) |
| FCM registration | Firebase SDK v12 service worker in index.html |
| Theme | ThemeToggle.tsx context |

---

## 15. Zone Configuration Flow

```
User draws polygon on frontend (canvas drag points)
        │
        ▼
apiService.setRestrictedAreaZone(cameraId, points)
 OR zoneAPI.setIntrusionZone(cameraId, points)
        │
        ▼
Backend endpoint (/api/restricted-area-ph/set-zone/{cameraId})
 1. Validates user has camera permission (PermissionMiddleware)
 2. Auto-stops camera stream
 3. Updates zone in detector model (in-memory)
 4. Saves to MongoDB (cameras.restricted_zone)
 5. Saves to zones_{cameraId}.json (file-based fallback)
 6. If detection active → stops & restarts detection with new zone
        │
        ▼
Detector uses polygon math to check if person is inside zone
```

---

## 16. Key Security Issues

> [!CAUTION]
> **Plaintext passwords** — `verify_password` does `password == stored_password`. `bcrypt` is imported but unused across the entire codebase.

> [!WARNING]
> **Redis (6379) and PostgreSQL (5432) are publicly exposed** — should be bound to `127.0.0.1` only via `bind 127.0.0.1` in configs.

> [!WARNING]
> **Detection CPU at 100%** — `csense-detection-secure` (PM2 ID 9) is pegged continuously. No GPU detected (CUDA not available on server). Needs throttling or GPU upgrade.

> [!NOTE]
> **crm-frontend stopped** — PM2 IDs 10 & 11 are stopped. CRM web UI is inaccessible at crm.csense.airivu.in.

> [!NOTE]
> **Roboflow API disabled** — Fire detection falls back to local YOLO only. Roboflow disabled due to NumPy incompatibility.

> [!NOTE]
> **Alert schema dual-mode** — Alerts are stored both as individual documents AND as embedded arrays in user documents. This creates data duplication and potential drift.

---

## 17. Technology Stack Summary

| Layer | Technology | Version / Notes |
|-------|-----------|-----------------|
| Backend API | Python FastAPI + uvicorn | Async, 8787-line monolith |
| ML Inference | Ultralytics YOLOv8, ONNX Runtime, OpenCV, PyTorch | CPU only in production |
| ANPR | fast_alpr (YOLOv9 + CCT OCR) | Requires GPU for performance |
| Database | MongoDB (primary), SQLite (DDNS) | Motor (async driver) |
| Auth | JWT HS256 (python-jose) | 24h tokens |
| Push Notifications | Firebase Admin SDK (FCM), VAPID (Web Push) | firebase-admin |
| Frontend | React 18, TypeScript, Vite, MUI, RadixUI, TailwindCSS, Recharts | Firebase SDK v12 |
| Process Manager | PM2 | ecosystem.config.js |
| Web Server | Nginx (reverse proxy, TLS termination) | Port 80/443 |
| State (Frontend) | React Context + useState | No Redux/Zustand |
| Desktop Agent | Electron (EXE + Linux binary) | ONVIF + WebSocket |
| DDNS | Custom Python service | SQLite-backed |
| Cloud Domain | csense.airivu.in | Let's Encrypt TLS |

---

## 18. Startup Sequence (main.py)

```
FastAPI app boots
 │
 ├─ 1. Load .env.production
 ├─ 2. Import detection_models_fixed → loads all 10 YOLO models into memory
 ├─ 3. Include routers (edge, usecases, crm, notification, alerts, parking)
 ├─ 4. Mount /snapshots static directory
 ├─ 5. Register CORSMiddleware + subscription_middleware
 │
 └─ @app.on_event("startup"):
     ├─ usecase_service.get_default_usecases() → seeds usecase_registry
     ├─ initialize_async_client() → Motor async MongoDB client
     ├─ test_async_connection()
     ├─ fcm_service init → create TTL index on fcm_tokens.expires_at
     ├─ mongo_db.create_edge_device_tables()
     └─ init_parking_database()
```

---

## 19. File Size Hotspots (Code Complexity Indicators)

| File | Size | Lines | Notes |
|------|------|-------|-------|
| `backend/main.py` | 375 KB | 8,787 | Monolith — all API routes in one file |
| `frontend/src/components/WelcomeScreen.tsx` | 99 KB | ~2,200 | Onboarding + landing |
| `frontend/src/components/Dashboard.tsx` | 82 KB | ~1,800 | Core dashboard |
| `frontend/src/components/CamerasSimplified.tsx` | 70 KB | ~1,500 | Camera management |
| `frontend/src/components/Alerts.tsx` | 67 KB | ~1,500 | Alert list UI |
| `backend/detection_models_fixed.py` | 117 KB | 2,515 | All 10 ML detector classes |
| `backend/mongodb_database.py` | 56 KB | 1,332 | DB access layer |
| `backend/edge_device_management.py` | 44 KB | ~950 | Edge device sync |
| `backend/multitenant_api.py` | 29 KB | ~650 | Multi-tenant endpoints |
