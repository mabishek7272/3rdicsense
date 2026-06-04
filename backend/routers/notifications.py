import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import APIRouter, HTTPException, Depends, Request
from bson import ObjectId
from datetime import datetime

from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user
from permission_middleware import PermissionMiddleware
from services.shared import (
    active_detections, user_stopped_streams, UNIFIED_DETECTION_ENDPOINT,
    SNAPSHOT_DIR, _get_primary_usecase, mask_rtsp_password,
    send_alert_to_authorized_users, notify_edge_device_camera_deletion,
)

router = APIRouter(tags=["notifications"])
mongo_db = MongoDatabase()

@router.post("/api/alerts/{alert_id}/read")
async def mark_alert_read(alert_id: str, current_user: dict = Depends(get_current_active_user)):
    """Mark alert as read - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        
        # Update alert status in user_alerts collection
        from mongodb_connection import async_user_alerts
        
        result = await async_user_alerts.update_one(
            {
                "user_id": user_id,
                "alerts.alert_id": alert_id
            },
            {
                "$set": {
                    "alerts.$.status": "read",
                    "alerts.$.read": True
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {
            "success": True,
            "message": "Alert marked as read",
            "alert_id": alert_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Mark alert read error: {e}")
        raise HTTPException(status_code=500, detail="Failed to mark alert as read")



@router.post("/api/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: str, current_user: dict = Depends(get_current_active_user)):
    """Mark notification as read - frontend expects this endpoint"""
    try:
        user_id = str(current_user["_id"])
        
        # Update notification status
        from mongodb_connection import async_db
        
        result = await async_db.notifications.update_one(
            {
                "_id": ObjectId(notification_id),
                "user_id": user_id
            },
            {
                "$set": {
                    "read": True,
                    "read_at": datetime.now()
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        return {
            "success": True,
            "message": "Notification marked as read",
            "notification_id": notification_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ Mark notification read error: {e}")
        raise HTTPException(status_code=500, detail="Failed to mark notification as read")

# Removed duplicate endpoint - using the one below

# Add the missing test-fcm endpoint that the frontend is calling


@router.post("/api/notifications/test-fcm")
async def test_fcm_notification_endpoint(current_user: dict = Depends(get_current_active_user)):
    """Test FCM notification endpoint - sends to main user and all subusers"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import async_db
        from bson import ObjectId
        
        user_id = str(current_user["_id"])
        total_sent = 0
        
        # Test alert data
        test_alert = {
            "alert_id": f"test_{int(datetime.now().timestamp())}",
            "type": "test_alert",
            "message": "This is a test notification from C.SENSE system",
            "camera_name": "Test Camera",
            "location": "Test Location",
            "confidence": 95.0,
            "priority": "medium",
            "timestamp": datetime.now().isoformat() + 'Z'
        }
        
        # 1. Send to main user
        main_tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        main_tokens = []
        async for token_doc in main_tokens_cursor:
            main_tokens.append(token_doc["fcm_token"])
        
        if main_tokens:
            result = await fcm_service.send_alert_notification(main_tokens, test_alert, user_id)
            total_sent += result.get("success_count", 0)
            print(f"✅ Test alert sent to main user: {current_user['email']}")
        
        # 2. Send to all subusers - use parentUserId (correct field)
        subusers_cursor = async_db.users.find({
            "parentUserId": user_id,
            "accountType": "child",
            "isActive": True
        })
        
        subuser_count = 0
        async for subuser in subusers_cursor:
            subuser_id = str(subuser["_id"])
            
            # Get subuser's FCM tokens
            subuser_tokens_cursor = async_db.fcm_tokens.find({"user_id": subuser_id, "is_active": True})
            subuser_tokens = []
            async for token_doc in subuser_tokens_cursor:
                subuser_tokens.append(token_doc["fcm_token"])
            
            if subuser_tokens:
                result = await fcm_service.send_alert_notification(subuser_tokens, test_alert, subuser_id)
                total_sent += result.get("success_count", 0)
                subuser_count += 1
                print(f"✅ Test alert sent to subuser: {subuser['email']}")
            else:
                print(f"⚠️ No FCM tokens for subuser: {subuser['email']}")
        
        # 3. Also check user_permissions collection for additional subusers
        permissions_cursor = async_db.user_permissions.find({"organizationId": user_id})
        async for perm_doc in permissions_cursor:
            subuser_id = perm_doc["userId"]
            subuser = await async_db.users.find_one({"_id": ObjectId(subuser_id), "isActive": True})
            
            if subuser:
                # Get subuser's FCM tokens
                subuser_tokens_cursor = async_db.fcm_tokens.find({"user_id": subuser_id, "is_active": True})
                subuser_tokens = []
                async for token_doc in subuser_tokens_cursor:
                    subuser_tokens.append(token_doc["fcm_token"])
                
                if subuser_tokens:
                    result = await fcm_service.send_alert_notification(subuser_tokens, test_alert, subuser_id)
                    total_sent += result.get("success_count", 0)
                    subuser_count += 1
                    print(f"✅ Test alert sent to permission-based subuser: {subuser['email']}")
                else:
                    print(f"⚠️ No FCM tokens for permission-based subuser: {subuser['email']}")
        
        return {
            "message": "Test notification sent to all users",
            "success": True,
            "main_user_tokens": len(main_tokens),
            "subusers_notified": subuser_count,
            "total_notifications_sent": total_sent,
            "debug_info": {
                "main_user_id": user_id,
                "main_user_email": current_user["email"]
            }
        }
        
    except Exception as e:
        print(f"❌ Test FCM error: {e}")
        raise HTTPException(status_code=500, detail=str(e))



@router.get("/api/stats")
async def get_stats(current_user: dict = Depends(get_current_active_user)):
    """Get system statistics with real data"""
    try:
        user_id = str(current_user["_id"])
        user_email = current_user["email"]
        
        cameras = await mongo_db.get_user_cameras(user_id)
        devices = await mongo_db.get_user_devices(user_id)
        
        # Get alert statistics
        from mongodb_connection import async_user_alerts
        user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
        total_alerts = user_alerts_doc.get("alert_count", 0) if user_alerts_doc else 0
        
        # Count active detections
        active_detections_count = len([c for c in cameras if c.get("detection_active", False)])
        
        # Get today's alerts count
        from datetime import datetime, timedelta
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_alerts = 0
        if user_alerts_doc and user_alerts_doc.get("alerts"):
            for alert in user_alerts_doc["alerts"]:
                alert_time = alert.get("timestamp")
                if alert_time:
                    try:
                        if isinstance(alert_time, str):
                            alert_date = datetime.fromisoformat(alert_time.replace('Z', '+00:00'))
                        else:
                            alert_date = alert_time
                        if alert_date.date() == today_start.date():
                            today_alerts += 1
                    except:
                        pass
        
        return {
            "total_cameras": len(cameras),
            "active_detections": active_detections_count,
            "alerts_sent_today": today_alerts,
            "total_alerts": total_alerts,
            "total_devices": len(devices),
            "user_email": user_email
        }
    except Exception as e:
        print(f"❌ Stats error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get stats")

# Parking management now handled through unified detection service
# Use assign_camera_detection() with detection_type: "parking-analysis"



@router.get("/api/dashboard/analytics")
async def get_dashboard_analytics(current_user: dict = Depends(get_current_active_user)):
    """Get dashboard analytics with usecase-wise detection counts"""
    try:
        user_id = str(current_user["_id"])
        
        # Get cameras and alerts
        cameras = await mongo_db.get_user_cameras(user_id)
        from mongodb_connection import async_user_alerts
        user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
        
        # Count detections by usecase
        usecase_counts = {
            "fire-detection": 0,
            "fall-detection": 0,
            "anpr": 0,
            "worker-time-tracking": 0,
            "crowd-detection": 0,
            "restricted-area": 0,
            "parking-analysis": 0
        }
        
        if user_alerts_doc and user_alerts_doc.get("alerts"):
            for alert in user_alerts_doc["alerts"]:
                alert_type = alert.get("type", "")
                usecase = alert.get("usecase", "")
                
                # Map based on actual demo data patterns
                alert_type_lower = alert_type.lower()
                usecase_lower = usecase.lower()
                
                if "ward_rounds_missing" in alert_type_lower or "worker" in usecase_lower or "worker-time-tracking" in usecase_lower:
                    usecase_counts["worker-time-tracking"] += 1
                elif "patient_loitering" in alert_type_lower or "crowd" in usecase_lower or "loitering" in alert_type_lower:
                    usecase_counts["crowd-detection"] += 1
                elif "ppe_violation" in alert_type_lower or "restricted" in usecase_lower or "ppe" in alert_type_lower:
                    usecase_counts["restricted-area"] += 1
                elif "fire" in alert_type_lower or "smoke" in alert_type_lower or "fire-detection" in usecase_lower:
                    usecase_counts["fire-detection"] += 1
                elif "fall" in alert_type_lower or "fall-detection" in usecase_lower:
                    usecase_counts["fall-detection"] += 1
                elif "plate" in alert_type_lower or "license" in alert_type_lower or "anpr" in usecase_lower:
                    usecase_counts["anpr"] += 1
                elif "parking" in alert_type_lower or "vehicle" in alert_type_lower or "parking-analysis" in usecase_lower or "no_parking_violation" in alert_type_lower:
                    usecase_counts["parking-analysis"] += 1
        
        # Get today's alerts for hourly breakdown
        from datetime import datetime, timedelta
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        hourly_data = [0] * 24  # 24 hours
        
        if user_alerts_doc and user_alerts_doc.get("alerts"):
            for alert in user_alerts_doc["alerts"]:
                alert_time = alert.get("timestamp")
                if alert_time:
                    try:
                        if isinstance(alert_time, str):
                            alert_date = datetime.fromisoformat(alert_time.replace('Z', '+00:00'))
                        else:
                            alert_date = alert_time
                        if alert_date.date() == today_start.date():
                            hour = alert_date.hour
                            hourly_data[hour] += 1
                    except:
                        pass
        
        return {
            "usecase_detections": usecase_counts,
            "hourly_detections": hourly_data,
            "total_cameras": len(cameras),
            "active_detections": len([c for c in cameras if c.get("detection_active", False)]),
            "total_detections": sum(usecase_counts.values())
        }
        
    except Exception as e:
        print(f"❌ Dashboard analytics error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get dashboard analytics")



@router.get("/api/alerts/usecases")
async def get_alert_usecases(current_user: dict = Depends(get_current_active_user)):
    """Get available alert use cases for filtering"""
    return {
        "usecases": [
            {"id": "fire-detection", "name": "Fire Detection", "count": 0},
            {"id": "fall-detection", "name": "Fall Detection", "count": 0},
            {"id": "worker-time-tracking", "name": "Worker Time Tracking", "count": 0},
            {"id": "crowd-detection", "name": "Crowd Detection", "count": 0},
            {"id": "anpr", "name": "License Plate Recognition", "count": 0},
            {"id": "restricted-area", "name": "Restricted Area", "count": 0},
            {"id": "parking-analysis", "name": "Parking Management", "count": 0}
        ]
    }



@router.get("/api/alerts")
async def get_alerts(
    current_user: dict = Depends(get_current_active_user),
    limit: int = 20,
    skip: int = 0,
    page: int = 1,
    camera_id: str = None,
    usecase: str = None,
    priority: str = None,
    camera: str = None,
    status: str = None
):
    """Get paginated alerts with filtering support"""
    try:
        user_id = str(current_user["_id"])
        print(f"📱 Fetching alerts for user: {user_id} with filters: usecase={usecase}, camera={camera or camera_id}, priority={priority}, status={status}")
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Check if user has alert view permission
        if user_permissions.get("is_subuser") and not user_permissions.get("permissions", {}).get("alerts", {}).get("canViewHistory", False):
            return {
                "alerts": [],
                "total": 0,
                "page": page,
                "limit": limit,
                "totalPages": 0,
                "message": "No alert view permission"
            }
        
        # Get user alerts from user_alerts collection
        from mongodb_connection import async_user_alerts, async_db
        
        # Check if user is a subuser and get appropriate alerts
        if user_permissions.get("is_subuser"):
            # Subuser - get parent's alerts using organizationId
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                print(f"🔍 Getting alerts for organization: {organization_id}")
                user_alerts_doc = await async_user_alerts.find_one({"user_id": organization_id})
            else:
                # Fallback to old method
                subuser = await async_db.users.find_one({"_id": ObjectId(user_id), "accountType": "child"})
                if subuser and subuser.get("parentUserId"):
                    parent_user_id = subuser["parentUserId"]
                    user_alerts_doc = await async_user_alerts.find_one({"user_id": parent_user_id})
                else:
                    user_alerts_doc = None
        else:
            # Main user - get their own alerts
            user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
        
        if not user_alerts_doc or not user_alerts_doc.get("alerts"):
            print("📭 No alerts found for user")
            return {
                "alerts": [],
                "total": 0,
                "page": page,
                "limit": limit,
                "totalPages": 0
            }
        
        all_alerts = user_alerts_doc.get("alerts", [])
        print(f"📊 Found {len(all_alerts)} total alerts for user")
        
        # CRITICAL SECURITY FIX: Filter alerts by permissions for subusers
        all_alerts = await PermissionMiddleware.filter_alerts_by_permissions(all_alerts, user_permissions)
        print(f"🔒 After permission filtering: {len(all_alerts)} alerts allowed")
        
        # Update the document with filtered alerts for subusers
        if user_permissions.get("is_subuser") and user_alerts_doc:
            user_alerts_doc["alerts"] = all_alerts
        
        # Apply filters
        filtered_alerts = []
        for alert in all_alerts:
            # Filter by usecase if specified
            if usecase and usecase != "all":
                alert_usecase = alert.get("usecase", "")
                alert_type = alert.get("type", "")
                
                # Map frontend usecase to alert types - updated for demo data
                usecase_match = False
                if usecase == "fire-detection" and (alert_type in ["fire", "smoke", "fire_detected", "smoke_detected"] or alert_usecase == "fire-detection"):
                    usecase_match = True
                elif usecase == "fall-detection" and (alert_type in ["fall", "fall_detected"] or alert_usecase == "fall-detection"):
                    usecase_match = True
                elif usecase == "worker-time-tracking" and (alert_type in ["ward_rounds_missing", "worker_entry", "worker_exit", "mobile_usage"] or alert_usecase == "worker-time-tracking"):
                    usecase_match = True
                elif usecase == "crowd-detection" and (alert_type in ["patient_loitering", "crowd_detected", "crowd"] or alert_usecase == "crowd-detection"):
                    usecase_match = True
                elif usecase == "anpr" and (alert_type in ["license_plate", "license_plate_detected", "plate_detected"] or alert_usecase == "anpr"):
                    usecase_match = True
                elif usecase == "restricted-area" and (alert_type in ["ppe_violation", "restricted_area_breach", "restricted_area_violation"] or alert_usecase == "restricted-area"):
                    usecase_match = True
                elif usecase == "parking-analysis" and (alert_type in ["vehicle_parked", "parking_violation", "zone_occupied", "vehicle_detected", "no_parking_violation"] or alert_usecase == "parking-analysis"):
                    usecase_match = True
                
                if not usecase_match:
                    continue
            
            # Filter by priority if specified
            if priority and priority != "all" and alert.get("priority") != priority:
                continue
                
            # Filter by status if specified
            if status and status != "all" and alert.get("status") != status:
                continue
                
            # Filter by camera if specified
            if (camera_id and camera_id != "all" and alert.get("camera_id") != camera_id) or \
               (camera and camera != "all" and alert.get("camera_id") != camera):
                continue
                
            filtered_alerts.append(alert)
        
        print(f"🔍 After filtering: {len(filtered_alerts)} alerts match criteria")
        
        # Calculate pagination
        total_count = len(filtered_alerts)
        actual_skip = (page - 1) * limit
        paginated_alerts = filtered_alerts[actual_skip:actual_skip + limit]
        
        print(f"📊 Returning {len(paginated_alerts)} alerts for page {page}")
        
        # Format alerts for frontend
        formatted_alerts = []
        for alert in paginated_alerts:
            
            # Handle different alert document structures with safe string conversion
            def safe_str(value, default=""):
                if value is None:
                    return default
                if isinstance(value, (str, int, float, bool)):
                    return str(value)
                return default
            
            # Handle image URL properly - fix malformed URLs
            image_url = alert.get("image_url", "")
            original_url = image_url  # Keep track of original for debugging
            
            # Fix malformed URLs that have double domain concatenation
            if image_url and "csense.airivu.inhttps" in image_url:
                # Extract the filename from the malformed URL
                if "/snapshots/" in image_url:
                    filename = image_url.split("/snapshots/")[-1]
                    image_url = f"https://csense.airivu.in/snapshots/{filename}"
                    print(f"🔧 Fixed malformed URL: {original_url} -> {image_url}")
            elif image_url and not image_url.startswith("http"):
                # Convert to backend API endpoint to serve images directly
                if image_url.startswith("/snapshots/"):
                    filename = image_url.split("/snapshots/")[-1]
                    image_url = f"/api/image/{filename}"
                elif not image_url.startswith("/"):
                    image_url = f"/api/image/{image_url}"
                else:
                    image_url = f"/api/image/{image_url}"
                print(f"🔗 Converted to API endpoint: {original_url} -> {image_url}")
            # If it's already a proper full URL, use as-is
            
            # Debug: Log all image URLs being processed (only for first few alerts to avoid spam)
            if len(formatted_alerts) < 3:  # Only log first 3 alerts
                if image_url and original_url != image_url:
                    print(f"📸 URL processed: {original_url} -> {image_url}")
                elif image_url:
                    print(f"📸 URL unchanged: {image_url}")
                print(f"📏 URL length: {len(image_url) if image_url else 0}")
            
            alert_data = {
                "id": safe_str(alert.get("alert_id") or alert.get("_id"), "unknown"),
                "cameraId": safe_str(alert.get("camera_id"), "unknown"),
                "cameraName": safe_str(alert.get("camera_name"), "Unknown Camera"),
                "type": safe_str(alert.get("type"), "unknown"),
                "message": safe_str(alert.get("message"), "No message"),
                "confidence": float(alert.get("confidence", 0)),
                "timestamp": safe_str(alert.get("timestamp") or alert.get("created_at"), ""),
                "location": safe_str(alert.get("location") or alert.get("metadata", {}).get("location"), "Unknown"),
                "status": safe_str(alert.get("status"), "unread"),
                "priority": safe_str(alert.get("priority"), "medium"),
                "image_url": safe_str(image_url, ""),
                "image_url_debug": len(image_url) if image_url else 0,
                "has_image": bool(image_url),
                "usecase": safe_str(alert.get("usecase"), "general"),
                "active": True
            }
            
            # Convert timestamp to string if it's a datetime object
            if hasattr(alert_data["timestamp"], "isoformat"):
                alert_data["timestamp"] = alert_data["timestamp"].isoformat()
            else:
                alert_data["timestamp"] = safe_str(alert_data["timestamp"])
            
            # Ensure all values are JSON serializable strings
            for key, value in alert_data.items():
                if value is None:
                    alert_data[key] = ""
                elif not isinstance(value, (str, int, float, bool)):
                    alert_data[key] = safe_str(value)
            
            formatted_alerts.append(alert_data)
        
        # Calculate stats from filtered alerts
        stats = {
            "total": len(filtered_alerts),
            "unread": len([a for a in filtered_alerts if a.get("status") == "unread"]),
            "critical": len([a for a in filtered_alerts if a.get("priority") == "critical"]),
            "high": len([a for a in filtered_alerts if a.get("priority") == "high"])
        }
        
        # Debug: Check for any remaining malformed URLs
        malformed_count = 0
        fixed_count = 0
        for alert in formatted_alerts:
            image_url = alert.get("image_url", "")
            if image_url and "csense.airivu.inhttps" in image_url:
                malformed_count += 1
                print(f"⚠️ STILL MALFORMED: {image_url}")
            elif image_url and image_url.startswith("https://csense.airivu.in/snapshots/"):
                fixed_count += 1
        
        if malformed_count > 0:
            print(f"❌ Found {malformed_count} alerts with malformed URLs still present!")
        if fixed_count > 0:
            print(f"✅ Fixed {fixed_count} URLs successfully")
        
        # Debug: Log first few complete URLs being sent to frontend
        for i, alert in enumerate(formatted_alerts[:3]):
            if alert.get("image_url"):
                print(f"🔍 Alert {i+1} URL length: {len(alert['image_url'])}, URL: {alert['image_url']}")
        
        print(f"✅ Returning {len(formatted_alerts)} alerts with stats: {stats}")
        
        # Final safety check - convert ALL values to JSON-safe types
        for alert in formatted_alerts:
            for key, value in alert.items():
                if isinstance(value, ObjectId):
                    alert[key] = str(value)
                elif value is None:
                    alert[key] = ""
                elif not isinstance(value, (str, int, float, bool, list, dict)):
                    alert[key] = str(value)
        
        # Ensure all response data is JSON serializable
        response_data = {
            "alerts": formatted_alerts,
            "total": int(total_count),
            "stats": {
                "total": int(stats.get("total", 0)),
                "unread": int(stats.get("unread", 0)),
                "critical": int(stats.get("critical", 0)),
                "high": int(stats.get("high", 0))
            },
            "page": int(page),
            "limit": int(limit),
            "total_pages": int((total_count + limit - 1) // limit if total_count > 0 else 1),
            "has_next": bool(actual_skip + limit < total_count),
            "has_prev": bool(page > 1),
            "filters": {
                "usecase": str(usecase) if usecase else None,
                "camera": str(camera or camera_id) if (camera or camera_id) else None,
                "priority": str(priority) if priority else None,
                "status": str(status) if status else None
            },
            "user": {
                "name": str(f"{current_user.get('first_name', '')} {current_user.get('last_name', '')}".strip()) or "User",
                "email": str(current_user["email"])
            }
        }
        
        return response_data
        
    except Exception as e:
        print(f"❌ Alerts fetch error: {e}")
        import traceback
        traceback.print_exc()
        return {"alerts": [], "error": str(e), "total": 0}



@router.get("/api/notifications")
async def get_notifications(
    current_user: dict = Depends(get_current_active_user),
    limit: int = 50,
    page: int = 1,
    category: str = None,
    unread_only: bool = False
):
    """Get user notifications with enhanced filtering"""
    try:
        user_id = str(current_user["_id"])
        
        # Get notifications from notification system with error handling
        try:
            notifications = await notification_system.get_user_notifications(
                user_id=user_id,
                limit=limit * 2,
                category=category,
                unread_only=unread_only
            )
        except Exception as notif_error:
            print(f"⚠️ Notification system error: {notif_error}")
            notifications = []
        
        # Serialize notifications to handle ObjectId
        serialized_notifications = []
        for notification in notifications:
            if isinstance(notification, dict):
                serialized_notif = {}
                for key, value in notification.items():
                    if isinstance(value, ObjectId):
                        serialized_notif[key] = str(value)
                    elif hasattr(value, 'isoformat'):  # datetime objects
                        serialized_notif[key] = value.isoformat()
                    else:
                        serialized_notif[key] = value
                serialized_notifications.append(serialized_notif)
            else:
                serialized_notifications.append(notification)
        
        # Apply pagination
        skip = (page - 1) * limit
        paginated_notifications = serialized_notifications[skip:skip + limit]
        
        # Get notification stats with fallback
        try:
            stats = await notification_system.get_notification_stats(user_id)
        except Exception as stats_error:
            print(f"⚠️ Stats error: {stats_error}")
            stats = {"total": 0, "unread": 0, "critical": 0, "high": 0}
        
        return {
            "notifications": paginated_notifications,
            "total": len(serialized_notifications),
            "page": page,
            "limit": limit,
            "total_pages": max(1, (len(serialized_notifications) + limit - 1) // limit),
            "stats": stats
        }
    except Exception as e:
        print(f"❌ Get notifications error: {e}")
        # Return empty response instead of error to prevent hanging
        return {
            "notifications": [],
            "total": 0,
            "page": 1,
            "limit": limit,
            "total_pages": 1,
            "stats": {"total": 0, "unread": 0, "critical": 0, "high": 0}
        }



@router.get("/api/histories")
async def get_histories(
    current_user: dict = Depends(get_current_active_user),
    limit: int = 100
):
    """Get user histories (notifications)"""
    try:
        user_id = str(current_user["_id"])
        histories = await mongo_db.get_user_notifications(user_id, limit)
        
        return {
            "histories": histories,
            "total": len(histories)
        }
    except Exception as e:
        print(f"❌ Get histories error: {e}")
        raise HTTPException(status_code=500, detail="Failed to get histories")



@router.post("/api/notifications/cleanup-tokens")
async def cleanup_invalid_fcm_tokens(current_user: dict = Depends(get_current_active_user)):
    """Clean up invalid FCM tokens for current user"""
    try:
        from fcm_notification_service import fcm_service
        from mongodb_connection import async_db
        
        user_id = str(current_user["_id"])
        
        # Get all tokens for user
        tokens_cursor = async_db.fcm_tokens.find({"user_id": user_id, "is_active": True})
        all_tokens = []
        async for token_doc in tokens_cursor:
            all_tokens.append(token_doc["fcm_token"])
        
        # Find invalid tokens
        invalid_tokens = []
        for token in all_tokens:
            if not token or len(token) < 50 or not token.startswith(('c', 'd', 'e', 'f')):
                invalid_tokens.append(token)
        
        # Clean up invalid tokens
        if invalid_tokens:
            await fcm_service.cleanup_invalid_tokens(invalid_tokens, user_id)
        
        # Get remaining active tokens
        remaining_count = await async_db.fcm_tokens.count_documents({"user_id": user_id, "is_active": True})
        
        return {
            "success": True,
            "message": "Token cleanup completed",
            "total_tokens_before": len(all_tokens),
            "invalid_tokens_removed": len(invalid_tokens),
            "active_tokens_remaining": remaining_count
        }
        
    except Exception as e:
        return {"success": False, "message": str(e)}



@router.post("/api/notifications/camera-health")
async def camera_health_notification(request: Request):
    """Receive camera health notifications from detection service"""
    try:
        health_data = await request.json()
        camera_id = health_data.get("camera_id")
        status = health_data.get("status")
        message = health_data.get("message")
        
        # Get camera info
        camera = await mongo_db.get_camera_by_id(camera_id)
        if not camera:
            return {"status": "ignored", "reason": "Camera not found"}
        
        user_id = str(camera.get("user_id"))
        camera_name = camera.get("name", "Unknown Camera")
        
        # Use notification system to log camera health
        await notification_system.log_camera_status(
            camera_id=camera_id,
            camera_name=camera_name,
            status=status,
            message=message,
            user_id=user_id
        )
        
        return {"status": "success", "message": "Health notification stored"}
        
    except Exception as e:
        print(f"❌ Camera health notification error: {e}")
        return {"status": "error", "message": str(e)}



@router.post("/api/notifications/mark-all-read")
async def mark_all_notifications_read(current_user: dict = Depends(get_current_active_user)):
    """Mark all notifications as read"""
    try:
        user_id = str(current_user["_id"])
        
        from notification_system import notification_system
        count = await notification_system.mark_all_notifications_read(user_id)
        
        return {
            "status": "success",
            "message": f"Marked {count} notifications as read"
        }
        
    except Exception as e:
        print(f"Mark all read error: {e}")
        raise HTTPException(status_code=500, detail="Failed to mark notifications as read")



@router.delete("/api/notifications/clear")
async def clear_all_notifications(current_user: dict = Depends(get_current_active_user)):
    """Clear all notifications"""
    try:
        user_id = str(current_user["_id"])
        
        from notification_system import notification_system
        count = await notification_system.clear_all_notifications(user_id)
        
        return {
            "status": "success",
            "message": f"Cleared {count} notifications"
        }
        
    except Exception as e:
        print(f"Clear notifications error: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear notifications")

