# Optimized Alert API for FCM + Polling Hybrid System
from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import datetime, timedelta
from typing import Optional, List
from mongodb_connection import get_async_collections
from mongodb_auth import get_current_active_user
from permission_middleware import PermissionMiddleware

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

@router.get("/new")
async def get_new_alerts(
    since: Optional[str] = Query(None, description="ISO timestamp to get alerts since"),
    limit: int = Query(20, description="Maximum number of alerts to return"),
    current_user: dict = Depends(get_current_active_user)
):
    """Get new alerts since timestamp - optimized for FCM polling"""
    try:
        user_id = str(current_user["_id"])
        
        # Parse since timestamp
        since_dt = None
        if since:
            try:
                since_dt = datetime.fromisoformat(since.replace('Z', '+00:00'))
            except:
                since_dt = datetime.now() - timedelta(hours=1)  # Default to 1 hour ago
        else:
            since_dt = datetime.now() - timedelta(hours=1)
        
        # Get user permissions for filtering
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Get user alerts
        collections = get_async_collections()
        async_user_alerts = collections.get('async_user_alerts')
        
        if user_permissions.get("is_subuser"):
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                user_alerts_doc = await async_user_alerts.find_one({"user_id": organization_id})
            else:
                user_alerts_doc = None
        else:
            user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
        
        if not user_alerts_doc:
            return {"alerts": [], "count": 0, "has_more": False}
        
        all_alerts = user_alerts_doc.get("alerts", [])
        
        # Filter alerts since timestamp
        new_alerts = []
        for alert in all_alerts:
            alert_time = alert.get("timestamp")
            if alert_time:
                try:
                    if isinstance(alert_time, str):
                        alert_dt = datetime.fromisoformat(alert_time.replace('Z', '+00:00'))
                    else:
                        alert_dt = alert_time
                    
                    if alert_dt > since_dt:
                        new_alerts.append(alert)
                except:
                    continue
        
        # Apply permissions filtering
        new_alerts = await PermissionMiddleware.filter_alerts_by_permissions(new_alerts, user_permissions)
        
        # Limit results
        limited_alerts = new_alerts[:limit]
        
        return {
            "alerts": limited_alerts,
            "count": len(limited_alerts),
            "has_more": len(new_alerts) > limit,
            "server_time": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get new alerts: {str(e)}")

@router.get("/count/unread")
async def get_unread_count(current_user: dict = Depends(get_current_active_user)):
    """Get count of unread alerts - optimized for badge updates"""
    try:
        user_id = str(current_user["_id"])
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        # Get user alerts
        collections = get_async_collections()
        async_user_alerts = collections.get('async_user_alerts')
        
        if user_permissions.get("is_subuser"):
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                user_alerts_doc = await async_user_alerts.find_one({"user_id": organization_id})
            else:
                user_alerts_doc = None
        else:
            user_alerts_doc = await async_user_alerts.find_one({"user_id": user_id})
        
        if not user_alerts_doc:
            return {"unread_count": 0}
        
        all_alerts = user_alerts_doc.get("alerts", [])
        
        # Apply permissions filtering
        filtered_alerts = await PermissionMiddleware.filter_alerts_by_permissions(all_alerts, user_permissions)
        
        # Count unread
        unread_count = len([alert for alert in filtered_alerts if not alert.get("read", False)])
        
        return {"unread_count": unread_count}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get unread count: {str(e)}")

@router.post("/{alert_id}/mark-read")
async def mark_alert_read_optimized(alert_id: str, current_user: dict = Depends(get_current_active_user)):
    """Mark alert as read - optimized version"""
    try:
        user_id = str(current_user["_id"])
        
        # Get user permissions
        user_permissions = await PermissionMiddleware.get_user_permissions(user_id)
        
        collections = get_async_collections()
        async_user_alerts = collections.get('async_user_alerts')
        
        # Determine which user's alerts to update
        target_user_id = user_id
        if user_permissions.get("is_subuser"):
            organization_id = user_permissions.get("organizationId")
            if organization_id:
                target_user_id = organization_id
        
        # Update the specific alert
        result = await async_user_alerts.update_one(
            {
                "user_id": target_user_id,
                "alerts.alert_id": alert_id
            },
            {
                "$set": {
                    "alerts.$.read": True,
                    "alerts.$.status": "read"
                }
            }
        )
        
        if result.matched_count == 0:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return {"success": True, "message": "Alert marked as read"}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to mark alert as read: {str(e)}")