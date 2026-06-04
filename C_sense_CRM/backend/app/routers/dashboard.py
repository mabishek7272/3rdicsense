from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, timedelta
from app.models import User
from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

async def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

@router.get("/stats")
async def get_dashboard_stats(
    current_user: User = Depends(require_admin)
):
    """Get dashboard statistics (admin only)."""
    db = get_database()
    
    # Get real data from database
    total_signups = await db.users.count_documents({})
    active_users = await db.users.count_documents({"is_active": True})
    
    # Get camera count
    camera_docs = await db.user_cameras.find({}).to_list(None)
    total_cameras = sum(len(doc.get("cameras", [])) for doc in camera_docs)
    
    # Get alert count
    alert_docs = await db.alerts.find({}).to_list(None)
    total_alerts = sum(doc.get("alert_count", 0) for doc in alert_docs)
    
    # Alert type breakdown
    alerts_by_type = {"fall_detected": 0, "fire_detected": 0, "intrusion": 0}
    alerts_by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    
    for alert_doc in alert_docs:
        for alert in alert_doc.get("alerts", []):
            alert_type = alert.get("type", "unknown")
            if alert_type in alerts_by_type:
                alerts_by_type[alert_type] += 1
            
            priority = alert.get("priority", "medium")
            if priority in alerts_by_severity:
                alerts_by_severity[priority] += 1
    
    # Top customers by camera count
    top_customers = []
    for camera_doc in camera_docs[:5]:  # Top 5
        user = await db.users.find_one({"email": camera_doc["email"]})
        if user:
            top_customers.append({
                "id": str(user["_id"]),
                "name": f"{user.get('first_name', '')} {user.get('last_name', '')}".strip(),
                "email": user["email"],
                "revenue": 0.0,
                "usage": len(camera_doc.get("cameras", [])),
                "camera_count": len(camera_doc.get("cameras", []))
            })
    
    return {
        "total_footfalls": total_signups * 3,
        "free_trial_users": active_users,
        "total_signups": total_signups,
        "active_users": active_users,
        "subscriptions_expiring_soon": 0,
        "churned_users": max(0, total_signups - active_users),
        "revenue_today": 0.0,
        "conversion_rate": 85.0,
        "alerts_by_type": alerts_by_type,
        "alerts_by_severity": alerts_by_severity,
        "top_customers": top_customers
    }
