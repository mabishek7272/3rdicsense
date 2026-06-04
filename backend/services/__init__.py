# services package
from .shared import (
    active_detections,
    active_http_streams,
    user_stopped_streams,
    UNIFIED_DETECTION_ENDPOINT,
    SNAPSHOT_DIR,
    FRONTEND_URL,
    get_mongo_db,
    _get_primary_usecase,
    mask_rtsp_password,
    send_alert_to_authorized_users,
    send_real_time_alert,
    send_fcm_alert,
    notify_edge_device_camera_deletion,
    restore_active_detections,
    check_and_restore_missing_detections,
    update_camera_status_safe,
)

__all__ = [
    "active_detections", "active_http_streams", "user_stopped_streams",
    "UNIFIED_DETECTION_ENDPOINT", "SNAPSHOT_DIR", "FRONTEND_URL",
    "get_mongo_db", "_get_primary_usecase", "mask_rtsp_password",
    "send_alert_to_authorized_users", "send_real_time_alert", "send_fcm_alert",
    "notify_edge_device_camera_deletion",
    "restore_active_detections", "check_and_restore_missing_detections",
    "update_camera_status_safe",
]
