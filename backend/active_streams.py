from typing import Dict, List
from datetime import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/detection", tags=["detection"])

# Active stream management
active_streams: Dict[str, Dict] = {}

class ActiveStream(BaseModel):
    stream_id: str
    detection_type: str
    stream_url: str
    started_at: str
    status: str = "active"

@router.get("/active")
async def get_active_streams():
    """Get list of currently active detection streams"""
    try:
        streams = [
            {
                "id": stream_id,
                **stream_info
            }
            for stream_id, stream_info in active_streams.items()
        ]
        return {"streams": streams}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get active streams: {str(e)}")
