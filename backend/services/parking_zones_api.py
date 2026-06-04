"""
Parking Zones API - Phase 2 Implementation
"""
from fastapi import APIRouter, HTTPException, Depends
from typing import List, Dict, Any
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/api/parking", tags=["parking"])

async def get_current_user():
    # Import here to avoid circular imports
    from main import get_current_active_user
    return get_current_active_user

@router.post("/zones")
async def create_parking_zone(zone_data: Dict[str, Any], current_user: dict = Depends(get_current_user)):
    """Create parking zone for camera"""
    try:
        from csense.backend.services.parking_database import parking_db
        from mongodb_connection import async_db
        
        camera_id = zone_data.get("camera_id")
        if not camera_id:
            raise HTTPException(status_code=400, detail="camera_id required")
        
        # Verify camera ownership
        camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        zone_doc = {
            "camera_id": camera_id,
            "zone_id": zone_data.get("zone_id", f"zone_{int(datetime.now().timestamp())}"),
            "name": zone_data.get("name", "Parking Zone"),
            "coordinates": zone_data.get("coordinates", []),
            "zone_type": zone_data.get("zone_type", "authorized"),
            "max_vehicles": zone_data.get("max_vehicles", 10),
            "created_at": datetime.now()
        }
        
        result = await async_db.parking_zones.insert_one(zone_doc)
        
        # Update parking model with new zones
        await update_parking_model_zones(camera_id)
        
        # Restart parking detection if active
        await restart_parking_detection_if_active(camera_id)
        
        return {
            "success": True,
            "zone_id": str(result.inserted_id),
            "message": "Parking zone created"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/zones/{camera_id}")
async def get_parking_zones(camera_id: str, current_user: dict = Depends(get_current_user)):
    """Get parking zones for camera"""
    try:
        from mongodb_connection import async_db
        
        # Verify camera access
        camera = await async_db.cameras.find_one({"_id": ObjectId(camera_id)})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
        zones = []
        async for zone in zones_cursor:
            zone["_id"] = str(zone["_id"])
            zones.append(zone)
        
        return {"zones": zones, "total": len(zones)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/zones/{zone_id}")
async def update_parking_zone(zone_id: str, zone_data: Dict[str, Any], current_user: dict = Depends(get_current_user)):
    """Update parking zone"""
    try:
        from mongodb_connection import async_db
        
        # Verify zone ownership
        zone = await async_db.parking_zones.find_one({"_id": ObjectId(zone_id)})
        if not zone:
            raise HTTPException(status_code=404, detail="Zone not found")
        
        camera = await async_db.cameras.find_one({"_id": ObjectId(zone["camera_id"])})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        update_data = {
            "name": zone_data.get("name", zone["name"]),
            "coordinates": zone_data.get("coordinates", zone["coordinates"]),
            "zone_type": zone_data.get("zone_type", zone["zone_type"]),
            "max_vehicles": zone_data.get("max_vehicles", zone["max_vehicles"]),
            "updated_at": datetime.now()
        }
        
        await async_db.parking_zones.update_one(
            {"_id": ObjectId(zone_id)},
            {"$set": update_data}
        )
        
        # Update parking model
        await update_parking_model_zones(zone["camera_id"])
        await restart_parking_detection_if_active(zone["camera_id"])
        
        return {"success": True, "message": "Zone updated"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/zones/{zone_id}")
async def delete_parking_zone(zone_id: str, current_user: dict = Depends(get_current_user)):
    """Delete parking zone"""
    try:
        from mongodb_connection import async_db
        
        zone = await async_db.parking_zones.find_one({"_id": ObjectId(zone_id)})
        if not zone:
            raise HTTPException(status_code=404, detail="Zone not found")
        
        camera = await async_db.cameras.find_one({"_id": ObjectId(zone["camera_id"])})
        if not camera or str(camera.get("user_id")) != str(current_user["_id"]):
            raise HTTPException(status_code=403, detail="Access denied")
        
        await async_db.parking_zones.delete_one({"_id": ObjectId(zone_id)})
        
        # Update parking model
        await update_parking_model_zones(zone["camera_id"])
        await restart_parking_detection_if_active(zone["camera_id"])
        
        return {"success": True, "message": "Zone deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

async def update_parking_model_zones(camera_id: str):
    """Update parking model with latest zones"""
    try:
        from detection_models_fixed import detection_manager
        from mongodb_connection import async_db
        
        if detection_manager and hasattr(detection_manager, 'models'):
            parking_model = detection_manager.models.get('parking_analysis')
            if parking_model:
                # Get zones for camera
                zones_cursor = async_db.parking_zones.find({"camera_id": camera_id})
                zones = []
                async for zone in zones_cursor:
                    zones.append({
                        "zone_id": zone["zone_id"],
                        "name": zone["name"],
                        "coordinates": zone["coordinates"],
                        "zone_type": zone["zone_type"],
                        "max_vehicles": zone["max_vehicles"]
                    })
                
                # Update model zones
                parking_model.set_parking_zones(camera_id, zones)
                print(f"✅ Updated parking zones for camera {camera_id}: {len(zones)} zones")
    except Exception as e:
        print(f"❌ Error updating parking model zones: {e}")