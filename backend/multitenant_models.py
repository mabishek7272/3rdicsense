"""
Multi-Tenant Models for C.SENSE System

This module contains the updated Pydantic models for the multi-tenant architecture.
"""

from pydantic import BaseModel, Field, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum

class AccountType(str, Enum):
    PARENT = "parent"
    CHILD = "child"

class AccessLevel(str, Enum):
    ORGANIZATION = "organization"
    LOCATION = "location"
    CAMERA = "camera"

class RequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class ActionType(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    CAMERA_ADDED = "camera_added"
    CAMERA_MODIFIED = "camera_modified"
    CAMERA_DELETED = "camera_deleted"
    LOCATION_ADDED = "location_added"
    LOCATION_MODIFIED = "location_modified"
    LOCATION_DELETED = "location_deleted"
    SUBUSER_CREATED = "subuser_created"
    SUBUSER_MODIFIED = "subuser_modified"
    PERMISSIONS_CHANGED = "permissions_changed"

# Organization Models
class OrganizationSettings(BaseModel):
    maxSubUsers: int = 50
    maxCameras: int = 100
    maxLocations: int = 20

class Organization(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    name: str
    domain: str
    parentUserId: str
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)
    settings: OrganizationSettings = Field(default_factory=OrganizationSettings)

    model_config = {"populate_by_name": True}

# User Models (Updated)
class UserProfile(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    avatar: Optional[str] = None

class MultiTenantUser(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    username: str  # Format: name@domain.svs.in for subusers
    email: str
    password: str
    accountType: AccountType = AccountType.PARENT
    organizationId: Optional[str] = None
    parentUserId: Optional[str] = None  # null for parent accounts
    profile: UserProfile = Field(default_factory=UserProfile)
    isActive: bool = True
    lastLogin: Optional[datetime] = None
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

# Permission Models
class CameraPermissions(BaseModel):
    canView: bool = False
    canAdd: bool = False
    canModify: bool = False
    canDelete: bool = False

class AlertPermissions(BaseModel):
    canViewLive: bool = False
    canViewHistory: bool = False
    receivePushNotifications: bool = False

class LocationPermissions(BaseModel):
    canView: bool = False
    canAdd: bool = False
    canModify: bool = False
    canDelete: bool = False

class ManagementPermissions(BaseModel):
    canManageSubUsers: bool = False
    canManageLocations: bool = False
    canManageCameras: bool = False

class UserPermissionSet(BaseModel):
    cameras: CameraPermissions = Field(default_factory=CameraPermissions)
    alerts: AlertPermissions = Field(default_factory=AlertPermissions)
    locations: LocationPermissions = Field(default_factory=LocationPermissions)
    management: Optional[ManagementPermissions] = None  # Only for parent users

class UserPermissions(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    userId: str
    organizationId: str
    permissions: UserPermissionSet
    accessLevel: AccessLevel = AccessLevel.ORGANIZATION
    allowedLocationIds: List[str] = Field(default_factory=list)
    allowedCameraIds: List[str] = Field(default_factory=list)
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

# Location Models
class LocationCoordinates(BaseModel):
    lat: float = 0.0
    lng: float = 0.0

class Location(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    name: str
    description: Optional[str] = ""
    organizationId: str
    parentUserId: str
    address: Optional[str] = ""
    coordinates: LocationCoordinates = Field(default_factory=LocationCoordinates)
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

# Access Request Models
class RequestedPermissions(BaseModel):
    cameras: CameraPermissions = Field(default_factory=CameraPermissions)
    alerts: AlertPermissions = Field(default_factory=AlertPermissions)

class AccessRequest(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    requesterId: str  # subuser requesting access
    parentUserId: str  # parent who will approve
    organizationId: str
    requestType: str  # "camera_access", "alert_access"
    requestedPermissions: RequestedPermissions
    message: Optional[str] = ""
    status: RequestStatus = RequestStatus.PENDING
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    respondedAt: Optional[datetime] = None

    model_config = {"populate_by_name": True}

# Activity Log Models
class ActivityDetails(BaseModel):
    entityType: Optional[str] = None  # "camera", "location", "user"
    entityId: Optional[str] = None
    entityName: Optional[str] = None
    changes: Dict[str, Any] = Field(default_factory=dict)
    ipAddress: Optional[str] = None
    userAgent: Optional[str] = None

class ActivityLog(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    userId: str  # who performed the action
    parentUserId: str  # parent account to notify
    organizationId: str
    actionType: ActionType
    details: ActivityDetails = Field(default_factory=ActivityDetails)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    isRead: bool = False

    model_config = {"populate_by_name": True}

# Notification Models
class NotificationType(str, Enum):
    ACCESS_REQUEST = "access_request"
    ACTIVITY_LOG = "activity_log"
    SYSTEM = "system"
    ALERT = "alert"

class Notification(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    recipientId: str  # parent user
    type: NotificationType
    title: str
    message: str
    data: Dict[str, Any] = Field(default_factory=dict)  # additional data
    isRead: bool = False
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    expiresAt: Optional[datetime] = None

    model_config = {"populate_by_name": True}

# Updated Camera Model
class MultiTenantCamera(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    name: str
    rtsp_url: Optional[str] = None
    detection_type: str = "none"
    assigned_usecase: str = "none"
    detection_active: bool = False
    locationId: Optional[str] = None  # Reference to location
    organizationId: str  # Reference to organization
    parentUserId: str  # Owner of the camera
    user_id: str  # For backward compatibility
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
    createdAt: datetime = Field(default_factory=datetime.utcnow)
    updatedAt: datetime = Field(default_factory=datetime.utcnow)

    model_config = {"populate_by_name": True}

# Updated Alert Model
class MultiTenantAlert(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    user_id: str
    camera_id: str
    locationId: str  # Derived from camera
    organizationId: str  # Derived from camera
    parentUserId: str  # Owner
    usecase: str
    alert_type: str
    message: str
    confidence: Optional[float] = None
    priority: str = "medium"
    status: str = "unread"
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    location: Optional[str] = None
    camera_name: Optional[str] = None
    image_base64: Optional[str] = None
    image_url: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    visibility: Dict[str, List[str]] = Field(default_factory=lambda: {"allowedUserIds": []})

    model_config = {"populate_by_name": True}

# Request/Response Models for API
class CreateSubUserRequest(BaseModel):
    username: str  # Will be formatted as name@domain.svs.in
    password: str
    profile: UserProfile
    permissions: UserPermissionSet
    accessLevel: AccessLevel = AccessLevel.LOCATION
    allowedLocationIds: List[str] = Field(default_factory=list)
    allowedCameraIds: List[str] = Field(default_factory=list)

class UpdatePermissionsRequest(BaseModel):
    permissions: UserPermissionSet
    accessLevel: Optional[AccessLevel] = None
    allowedLocationIds: Optional[List[str]] = None
    allowedCameraIds: Optional[List[str]] = None

class CreateLocationRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    address: Optional[str] = ""
    coordinates: Optional[LocationCoordinates] = None

class AccessRequestResponse(BaseModel):
    id: str
    requesterName: str
    requesterUsername: str
    requestType: str
    requestedPermissions: RequestedPermissions
    message: str
    status: RequestStatus
    createdAt: datetime

class SubUserResponse(BaseModel):
    id: str
    username: str
    profile: UserProfile
    permissions: UserPermissionSet
    accessLevel: AccessLevel
    allowedLocationIds: List[str]
    allowedCameraIds: List[str]
    isActive: bool
    lastLogin: Optional[datetime]
    createdAt: datetime

class LocationResponse(BaseModel):
    id: str
    name: str
    description: str
    address: str
    coordinates: LocationCoordinates
    cameraCount: int = 0
    createdAt: datetime

class ActivityLogResponse(BaseModel):
    id: str
    userName: str
    actionType: ActionType
    details: ActivityDetails
    timestamp: datetime
    isRead: bool

# Username validation
class UsernameCheckRequest(BaseModel):
    username: str

class UsernameCheckResponse(BaseModel):
    available: bool
    suggestedUsername: Optional[str] = None
    formattedUsername: str