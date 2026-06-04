from typing import List, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from bson import ObjectId

from app.models import Alert, AlertCreate, PaginatedResponse, AlertType, AlertSeverity, User
from app.database import get_database
from app.routers.auth import get_current_user

router = APIRouter(prefix="/api/alerts", tags=["Alerts"])

# Helper function to check admin permissions
async def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

# Alert service functions
async def create_alert_in_db(alert_data: AlertCreate) -> Alert:
    """Create a new alert in database"""
    db = get_database()
    
    # Get device information to find customer_id
    device = await db.devices.find_one({"device_id": alert_data.device_id})
    if not device:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Device not found"
        )
    
    # Create alert document
    alert_dict = alert_data.model_dump()
    alert_dict["customer_id"] = device["customer_id"]
    alert_dict["created_at"] = datetime.utcnow()
    alert_dict["updated_at"] = datetime.utcnow()
    alert_dict["acknowledged"] = False
    alert_dict["resolved"] = False
    
    # Set timestamp if not provided
    if not alert_dict.get("timestamp"):
        alert_dict["timestamp"] = datetime.utcnow()
    
    # Insert alert
    result = await db.alerts.insert_one(alert_dict)
    alert_dict["_id"] = str(result.inserted_id)
    
    # Update device alert count
    await db.devices.update_one(
        {"device_id": alert_data.device_id},
        {"$inc": {"alert_count": 1}}
    )
    
    return Alert(**alert_dict)

async def get_alerts_list(skip: int = 0, limit: int = 20, filters: dict = None) -> List[Alert]:
    """Get list of alerts with filters"""
    db = get_database()
    
    query = filters or {}
    cursor = db.alerts.find(query).skip(skip).limit(limit).sort("timestamp", -1)
    alerts = []
    
    async for alert_data in cursor:
        alerts.append(Alert(**alert_data))
    
    return alerts

async def get_alerts_count(filters: dict = None) -> int:
    """Get total count of alerts"""
    db = get_database()
    query = filters or {}
    return await db.alerts.count_documents(query)

async def get_alert_by_id(alert_id: str) -> Optional[Alert]:
    """Get alert by MongoDB _id"""
    db = get_database()
    
    alert_data = await db.alerts.find_one({"_id": alert_id})
    if alert_data:
        return Alert(**alert_data)
    return None

# Routes
@router.post("/", response_model=Alert, status_code=status.HTTP_201_CREATED)
async def create_alert(
    alert_data: AlertCreate,
    current_user: User = Depends(get_current_user)
):
    """Create a new alert (typically called by Csense system)."""
    return await create_alert_in_db(alert_data)

@router.get("/", response_model=PaginatedResponse)
async def get_alerts(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    device_id: Optional[str] = Query(None),
    customer_id: Optional[str] = Query(None),
    severity: Optional[AlertSeverity] = Query(None),
    alert_type: Optional[AlertType] = Query(None),
    resolved: Optional[bool] = Query(None),
    acknowledged: Optional[bool] = Query(None),
    current_user: User = Depends(get_current_user)
):
    """Get list of alerts with optional filters."""
    
    # Build filters
    filters = {}
    if device_id:
        filters["device_id"] = device_id
    if customer_id:
        filters["customer_id"] = customer_id
    if severity:
        filters["severity"] = severity.value
    if alert_type:
        filters["type"] = alert_type.value
    if resolved is not None:
        filters["resolved"] = resolved
    if acknowledged is not None:
        filters["acknowledged"] = acknowledged
    
    alerts = await get_alerts_list(skip, limit, filters)
    total = await get_alerts_count(filters)
    
    return PaginatedResponse(
        items=alerts,
        total=total,
        page=skip // limit + 1,
        size=limit,
        pages=(total + limit - 1) // limit
    )

@router.get("/{alert_id}", response_model=Alert)
async def get_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user)
):
    """Get alert by ID."""
    alert = await get_alert_by_id(alert_id)
    
    if not alert:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found"
        )
    
    return alert
