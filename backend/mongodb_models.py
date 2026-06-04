from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime

class MongoUser(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    email: str
    password: str  # Plain text as requested
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone: Optional[str] = None
    organization_name: Optional[str] = None
    organization_type: Optional[str] = None
    address: Optional[str] = None
    provider: str = "email"
    is_active: bool = True
    onboarding_completed: bool = False
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

class MongoDevice(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    name: str
    device_type: str  # hikvision, dahua, etc.
    ddns_url: str
    http_port: int
    rtsp_port: int
    server_port: int
    username: str
    password: str
    camera_count: int
    status: str = "online"  # online, offline
    live_view: str = "opted"  # false, opted, true
    port_status: Dict[str, str] = {"http": "online", "rtsp": "online"}
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

class MongoCamera(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    name: str
    rtsp_url: Optional[str] = None
    detection_type: str = "none"
    assigned_usecase: str = "none"  # fire-detection, fall-detection, anpr, restricted-area, worker-time-tracking, crowd-detection
    detection_active: bool = False
    location: Optional[str] = None
    device_id: Optional[str] = None
    device_name: Optional[str] = None
    channel: Optional[int] = 1
    ddns_url: Optional[str] = None
    dvr_type: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    rtsp_port: Optional[int] = 554
    http_port: Optional[int] = 80
    general_port: Optional[int] = 8000
    brand: Optional[str] = "Generic"
    model: Optional[str] = "IP Camera"
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

class MongoAlert(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    camera_id: str
    usecase: str  # fire-detection, fall-detection, anpr, restricted-area, etc.
    alert_type: str  # fire, smoke, fall, license_plate, restricted_area_breach, etc.
    message: str
    confidence: Optional[float] = None
    priority: str = "medium"  # low, medium, high, critical
    status: str = "unread"  # unread, read, acknowledged, resolved
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    location: Optional[str] = None
    camera_name: Optional[str] = None
    image_base64: Optional[str] = None
    metadata: Dict[str, Any] = {}

    model_config = {"populate_by_name": True}

class MongoAgent(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    agent_id: str
    status: str = "connected"
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow)
    cameras: List[str] = []
    frames_received: int = 0
    connected_at: datetime = Field(default_factory=datetime.utcnow)
    disconnected_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}

class MongoAgentCamera(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    agent_id: str
    camera_id: str
    camera_name: str
    rtsp_url: Optional[str] = None
    ip_address: Optional[str] = None
    brand: Optional[str] = "Generic"
    model: Optional[str] = "IP Camera"
    resolution: Optional[str] = None
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}