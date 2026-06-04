from pydantic import BaseModel, EmailStr
from typing import Optional, List, Any
from datetime import datetime

# Customer Models
class CustomerBase(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = ""
    organization: Optional[str] = ""
    address: Optional[str] = ""
    city: Optional[str] = ""
    state: Optional[str] = ""
    country: Optional[str] = ""
    postal_code: Optional[str] = ""
    industry: Optional[str] = ""
    region: Optional[str] = ""

class CustomerCreate(CustomerBase):
    password: Optional[str] = ""

class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    organization: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    industry: Optional[str] = None
    region: Optional[str] = None
    subscription_status: Optional[str] = None
    subscription_plan: Optional[str] = None

class Customer(CustomerBase):
    id: str
    subscription_status: str = "trial"
    subscription_plan: str = "small"
    device_count: int = 0
    total_alerts: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Device Models
class DeviceBase(BaseModel):
    name: str
    type: str
    status: str = "online"
    location: Optional[str] = ""

class DeviceCreate(DeviceBase):
    customer_id: str

class DeviceUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    location: Optional[str] = None

class Device(DeviceBase):
    id: str
    customer_id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

# Alert Models
class AlertBase(BaseModel):
    type: str
    message: str
    severity: str = "medium"
    status: str = "unread"

class AlertCreate(AlertBase):
    customer_id: str
    device_id: str

class AlertUpdate(BaseModel):
    type: Optional[str] = None
    message: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None

class Alert(AlertBase):
    id: str
    customer_id: str
    device_id: str
    timestamp: Optional[str] = None

# Subscription Models
class SubscriptionBase(BaseModel):
    plan_name: str
    status: str = "active"
    price: float = 0.0

class SubscriptionCreate(SubscriptionBase):
    customer_id: str

class SubscriptionUpdate(BaseModel):
    plan_name: Optional[str] = None
    status: Optional[str] = None
    price: Optional[float] = None

class Subscription(SubscriptionBase):
    id: str
    customer_id: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None

# User Models
class UserBase(BaseModel):
    email: EmailStr
    role: str = "user"

class UserCreate(UserBase):
    password: str

class User(UserBase):
    id: str
    is_active: bool = True
    created_at: Optional[str] = None

# Response Models
class PaginatedResponse(BaseModel):
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenData(BaseModel):
    email: Optional[str] = None

# Additional Auth Models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None