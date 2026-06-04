# Requirements Document

## Introduction

C.S.E.N.S.E (Cognitive Surveillance & Enterprise Neural Signal Engine) is a multi-tenant AI-powered video surveillance platform by Airivu. The platform currently ingests RTSP camera feeds, runs 10 ML detection models (YOLO-based) in real-time, stores alerts in MongoDB, and delivers push notifications via FCM and WebSocket to web and mobile clients.

This document defines the requirements for the **CSense Platform Upgrade** — a comprehensive overhaul addressing critical security vulnerabilities, architectural debt, performance bottlenecks, and feature gaps identified in the current production system. The upgrade spans the backend API, detection service, frontend dashboard, CRM module, notification pipeline, and authentication system.

**Current system state (identified issues driving this upgrade):**
- Monolithic 8,787-line `backend/main.py` with all API routes in a single file
- Detection service (`csense-detection-secure`) pegged at 100% CPU with 1.4 GB RAM usage
- Plaintext password storage (`verify_password` uses `==` comparison; bcrypt imported but unused)
- Redis (port 6379) and PostgreSQL (port 5432) publicly bound and internet-exposed
- CRM frontend stopped (PM2 IDs 10/11); CRM UI inaccessible
- Dual-mode alert storage causing data drift between `alerts` collection and embedded user arrays
- Alert polling every 5 seconds client-side, creating unnecessary backend load

---

## Requirements

### Requirement 1: Security — Password Hashing

**User Story:** As a platform administrator, I want all user passwords to be securely hashed using bcrypt, so that user credentials are protected against database breaches and plaintext exposure.

#### Acceptance Criteria

1. WHEN a new user registers THEN the system SHALL hash the password using bcrypt with a minimum cost factor of 12 before storing it in MongoDB.
2. WHEN a user attempts to log in THEN the system SHALL use `bcrypt.checkpw()` to verify the provided password against the stored hash.
3. WHEN the migration script runs THEN the system SHALL hash all existing plaintext passwords in the `users` collection without data loss.
4. IF a password comparison is attempted using the old plaintext method (`==`) THEN the system SHALL raise a runtime error to prevent accidental direct comparison.
5. WHEN the migration completes THEN the system SHALL log the count of successfully migrated user records.
6. WHERE the CRM backend also authenticates users THEN the CRM auth module SHALL use the same bcrypt verification.

---

### Requirement 2: Security — Port Binding Lockdown

**User Story:** As a DevOps engineer, I want Redis and PostgreSQL to be bound only to localhost (127.0.0.1), so that these services are not publicly accessible from the internet.

#### Acceptance Criteria

1. WHEN Redis is configured THEN the system SHALL bind only to `127.0.0.1:6379` and reject external TCP connections.
2. WHEN PostgreSQL is configured THEN the system SHALL bind only to `127.0.0.1:5432` and reject external TCP connections.
3. WHEN a connection attempt is made to Redis or PostgreSQL from an external IP THEN the system SHALL refuse the connection.
4. WHERE Nginx acts as reverse proxy THEN Nginx configuration SHALL NOT proxy any traffic to the Redis or PostgreSQL ports.
5. WHEN the application starts THEN a startup health check SHALL verify Redis and PostgreSQL are listening on `127.0.0.1` only and SHALL log a warning if they are not.

---

### Requirement 3: Security — Rate Limiting

**User Story:** As a security administrator, I want API rate limiting enforced on all endpoints, so that brute-force attacks and denial-of-service from excessive requests are prevented.

#### Acceptance Criteria

1. WHEN any authenticated API endpoint receives more than 100 requests per minute from a single user THEN the system SHALL return HTTP 429 with a `Retry-After` header.
2. WHEN the `/api/auth/login` or `/api/auth/signup` endpoints receive more than 10 requests per minute from a single IP THEN the system SHALL return HTTP 429.
3. WHEN the detection start/stop endpoints receive rapid repeated calls THEN the system SHALL enforce a minimum 5-second cooldown between toggle operations per camera.
4. IF a user's rate limit is exceeded THEN the system SHALL log the event with the user ID, endpoint, and timestamp.

---

### Requirement 4: Backend Modularisation

**User Story:** As a backend developer, I want the FastAPI backend decomposed into domain-specific router modules, so that the codebase is maintainable, testable, and new endpoints can be added without modifying a single giant file.

#### Acceptance Criteria

1. WHEN the backend is restructured THEN the system SHALL split `main.py` into a minimum of 12 domain-specific router files (e.g., `auth.py`, `cameras.py`, `detection.py`, `alerts.py`, `notifications.py`, `agents.py`, `edge.py`, `parking.py`, `users.py`, `usecases.py`, `subusers.py`, `crm_proxy.py`).
2. WHEN the refactoring is complete THEN `main.py` SHALL contain fewer than 500 lines and SHALL only contain application bootstrap, middleware registration, and router inclusion.
3. WHEN each router module is loaded THEN it SHALL have its own dependency injection for database, auth, and service dependencies.
4. WHEN any existing API endpoint is called THEN the system SHALL return the same response structure as before (backward compatibility).
5. WHERE middleware (CORS, subscription check, permission check) is applied THEN it SHALL remain globally applied via `main.py` app registration.

---

### Requirement 5: Detection Service — Frame Throttling & Adaptive Inference

**User Story:** As a system administrator, I want the detection service to operate below 60% CPU utilization, so that the server can handle concurrent operations without performance degradation.

#### Acceptance Criteria

1. WHEN a camera stream is being processed THEN the detection service SHALL cap inference to a maximum of 5 frames per second per camera (configurable per use case).
2. WHEN consecutive frames show pixel difference below a configurable motion threshold THEN the system SHALL reduce inference to 1 frame per second (adaptive throttling).
3. WHEN a detection use case is classified as "Alerting" (fire, intrusion, fall, crowd, loitering, zone, restricted area) THEN it SHALL NOT be throttled below 2 FPS regardless of motion level.
4. WHEN multiple cameras are active THEN the detection service SHALL use a priority queue, processing alerting use cases before analytics use cases.
5. WHEN the detection service CPU utilization exceeds 80% for more than 30 seconds THEN the system SHALL log a performance warning event.
6. WHILE frame throttling is active THEN the system SHALL track and expose the current effective FPS per camera via a health endpoint.

---

### Requirement 6: Detection Service — Lazy Model Loading

**User Story:** As a system administrator, I want ML models to be loaded on demand rather than all at startup, so that memory usage is reduced and startup time is improved.

#### Acceptance Criteria

1. WHEN the detection service starts THEN it SHALL NOT eagerly load all 10 YOLO models into memory.
2. WHEN a camera is assigned a specific use case THEN the system SHALL load only the model(s) required for that use case.
3. WHEN a use case model has not been used for more than 30 minutes and no cameras are actively using it THEN the system SHALL unload it from memory.
4. WHEN a model is requested that is not currently loaded THEN the system SHALL load it within 5 seconds before beginning inference.
5. WHEN lazy loading is active THEN peak memory SHALL be reduced to below 800 MB compared to the current 1.4 GB.

---

### Requirement 7: Alert Schema Unification

**User Story:** As a backend developer, I want all alerts stored only in the `alerts` collection (not also embedded in user documents), so that there is a single source of truth for alert data and queries are consistent.

#### Acceptance Criteria

1. WHEN a new alert is created THEN the system SHALL write it only to the `alerts` MongoDB collection.
2. WHEN the migration runs THEN the system SHALL extract all alerts embedded in user documents and insert them into the `alerts` collection (deduplicating by alert ID where possible).
3. WHEN the migration completes THEN the system SHALL remove the `alerts` embedded array field from all user documents.
4. WHEN any API endpoint queries alerts THEN it SHALL query only the `alerts` collection using indexed fields (`user_id`, `camera_id`, `timestamp`).
5. WHEN the `alerts` collection query runs THEN it SHALL use compound index `{user_id: 1, timestamp: -1}` for efficient paginated retrieval.
6. IF an alert query returns no results from the `alerts` collection THEN the system SHALL NOT fall back to the user document embedded array.

---

### Requirement 8: Real-Time Alert Delivery (WebSocket-Only)

**User Story:** As a frontend developer, I want all alert delivery to happen over WebSocket push, so that the 5-second polling interval is eliminated and alerts are received within 500ms of detection.

#### Acceptance Criteria

1. WHEN a detection alert fires THEN the backend SHALL push the alert to all connected WebSocket clients for that user within 500ms.
2. WHEN the frontend connects THEN it SHALL establish a WebSocket connection to receive alerts in real-time without polling `/api/alerts`.
3. WHEN the frontend loses WebSocket connection THEN it SHALL automatically reconnect with exponential backoff (starting at 1s, max 30s).
4. WHEN the WebSocket connection is re-established THEN the frontend SHALL fetch any missed alerts from the last disconnection timestamp.
5. WHERE client-side polling hooks (`useAlerts()`, 5s interval) exist THEN they SHALL be replaced with WebSocket event listeners.
6. WHILE a user has no active WebSocket connection THEN the system SHALL buffer alerts in memory for up to 60 seconds for delivery on reconnect.

---

### Requirement 9: Authentication Upgrade — JWT Refresh Token Rotation

**User Story:** As a security administrator, I want short-lived access tokens with rotating refresh tokens, so that stolen tokens have a minimal attack window.

#### Acceptance Criteria

1. WHEN a user logs in successfully THEN the system SHALL issue an access token with 15-minute expiry and a refresh token with 7-day expiry.
2. WHEN a refresh token is used to obtain a new access token THEN the system SHALL invalidate the old refresh token and issue a new one (rotation).
3. WHEN a refresh token is used more than once (replay attempt) THEN the system SHALL invalidate the entire token family and require re-login.
4. WHEN a refresh token is issued THEN it SHALL be stored as an HttpOnly cookie (not in localStorage).
5. WHEN an access token expires THEN the frontend SHALL silently refresh it using the refresh token cookie without user interaction.
6. IF a refresh token has expired THEN the system SHALL return HTTP 401 and redirect the user to login.

---

### Requirement 10: CRM Frontend Restoration

**User Story:** As a CRM administrator, I want the CRM frontend web application to be running and accessible at crm.csense.airivu.in, so that customer lifecycle management can be performed through the web interface.

#### Acceptance Criteria

1. WHEN the CRM frontend is deployed THEN it SHALL be accessible at `https://crm.csense.airivu.in` without errors.
2. WHEN a CRM admin logs in THEN the system SHALL authenticate against the CRM backend (`/auth`) and return a valid session.
3. WHEN the CRM dashboard loads THEN it SHALL display customer list, subscription statuses, and alert summaries.
4. WHEN a CRM admin assigns a use case to a customer THEN the assignment SHALL be reflected in the `customer_usecase_assignments` MongoDB collection and take effect on the customer's next detection session.
5. WHEN the CRM frontend is deployed via PM2 THEN it SHALL be registered as a persistent process (auto-restart on crash).
6. WHERE the Nginx configuration defines `crm.csense.airivu.in` routing THEN it SHALL correctly proxy to the CRM React SPA build directory.

---

### Requirement 11: Frontend Performance — Alert History Pagination

**User Story:** As a dashboard user, I want the alerts page to load quickly with pagination, so that I can navigate large volumes of historical alerts without performance degradation.

#### Acceptance Criteria

1. WHEN the alerts page loads THEN the system SHALL display a maximum of 50 alerts per page.
2. WHEN a user navigates to the next page THEN the system SHALL fetch the next 50 alerts using cursor-based pagination (by `timestamp`).
3. WHEN alerts are filtered by camera, type, or date range THEN the system SHALL apply filters server-side and return paginated results.
4. WHEN an alert contains a snapshot image THEN the system SHALL load the image lazily (not block initial render).
5. WHEN the alert list is rendered THEN the initial page load SHALL complete within 2 seconds for up to 50 alerts.

---

### Requirement 12: Parking Analytics Module

**User Story:** As a facility manager, I want a dedicated parking analytics dashboard with zone occupancy tracking and violation reports, so that I can monitor parking usage in real-time.

#### Acceptance Criteria

1. WHEN a user draws a parking zone on the camera feed canvas THEN the system SHALL save the polygon coordinates to the `parking_zones` collection associated with the camera ID.
2. WHEN an occupancy event is detected THEN the system SHALL log an entry to `parking_events` with `camera_id`, `zone_id`, `status` (occupied/free), and `timestamp`.
3. WHEN the parking analytics dashboard loads THEN it SHALL display real-time occupancy count per zone.
4. WHEN a user selects a date range THEN the system SHALL query `parking_analytics` and return aggregated occupancy data suitable for Recharts rendering.
5. WHEN a parking violation is detected (unauthorized occupancy beyond threshold time) THEN the system SHALL create an alert in the `alerts` collection.

---

### Requirement 13: Audit Logging

**User Story:** As a compliance officer, I want all write operations (login, camera add/remove, detection start/stop, alert deletion, use case assignment) to be logged to an audit trail, so that all changes can be traced to a specific user and timestamp.

#### Acceptance Criteria

1. WHEN any user performs a write operation (POST, PUT, DELETE) on an API endpoint THEN the system SHALL log an audit record containing `user_id`, `action`, `resource_type`, `resource_id`, `timestamp`, and `ip_address`.
2. WHEN a user logs in or logs out THEN the system SHALL log a session event to the `user_login_logs` collection.
3. WHEN an audit record is written THEN it SHALL be appended to the `audit_logs` MongoDB collection.
4. WHERE audit logs exist THEN they SHALL be queryable by `user_id` and `timestamp` via the `/api/admin/audit-logs` endpoint (restricted to admin roles).
5. IF an audit log write fails THEN the system SHALL log the failure to the application log but SHALL NOT block the original request.

---

### Requirement 14: Health & Observability Endpoint

**User Story:** As a DevOps engineer, I want a comprehensive health endpoint that reports the status of all system components, so that monitoring tools can detect degradation before it impacts users.

#### Acceptance Criteria

1. WHEN `GET /api/health` is called THEN the system SHALL return status for: MongoDB connectivity, Detection service reachability, FCM configuration validity, Redis connectivity, and active WebSocket connection count.
2. WHEN any component check fails THEN the system SHALL return HTTP 503 with the failing component name and error detail.
3. WHEN `GET /api/health/detection` is called THEN the system SHALL return current CPU utilization, memory usage, active cameras count, and effective FPS per active camera.
4. WHEN `GET /api/health/models` is called THEN the system SHALL return which ML models are currently loaded in memory and their last-used timestamps.
5. WHILE the detection service CPU exceeds 80% THEN `GET /api/health` SHALL include a `warnings` array with a `high_cpu` entry.
