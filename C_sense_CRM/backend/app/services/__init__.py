from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from bson import ObjectId
from pymongo import ASCENDING, DESCENDING
from app.database import get_database
from app.models import (
    User, UserCreate, UserUpdate,
    Customer, CustomerCreate, CustomerUpdate,
    Device, DeviceCreate, DeviceUpdate,
    Alert, AlertCreate,
    Subscription, SubscriptionCreate, SubscriptionUpdate,
    UserRole, DeviceStatus, AlertType, AlertSeverity
)
from app.utils.auth import get_password_hash, verify_password

class UserService:
    def __init__(self):
        self.db = get_database()
        self.collection = self.db.users

    async def create_user(self, user_data: UserCreate) -> User:
        """Create a new user."""
        # Check if user already exists
        existing_user = await self.collection.find_one({"email": user_data.email})
        if existing_user:
            raise ValueError("User with this email already exists")
        
        # Hash password and create user
        hashed_password = get_password_hash(user_data.password)
        user_dict = user_data.dict(exclude={"password"})
        user_dict["hashed_password"] = hashed_password
        user_dict["created_at"] = datetime.utcnow()
        user_dict["updated_at"] = datetime.utcnow()
        
        result = await self.collection.insert_one(user_dict)
        user_dict["_id"] = result.inserted_id
        return User(**user_dict)

    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        user_data = await self.collection.find_one({"email": email})
        return User(**user_data) if user_data else None

    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        user_data = await self.collection.find_one({"_id": ObjectId(user_id)})
        return User(**user_data) if user_data else None

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate user with email and password."""
        user = await self.get_user_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            return None
        
        # Update last login
        await self.collection.update_one(
            {"_id": user.id},
            {"$set": {"last_login": datetime.utcnow()}}
        )
        return user

    async def update_user(self, user_id: str, user_data: UserUpdate) -> Optional[User]:
        """Update user."""
        update_data = {k: v for k, v in user_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()
        
        result = await self.collection.update_one(
            {"_id": ObjectId(user_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            return await self.get_user_by_id(user_id)
        return None

    async def get_users(self, skip: int = 0, limit: int = 20) -> List[User]:
        """Get list of users."""
        cursor = self.collection.find().skip(skip).limit(limit)
        users = []
        async for user_data in cursor:
            users.append(User(**user_data))
        return users

class CustomerService:
    def __init__(self):
        self.db = get_database()
        self.collection = self.db.customers

    async def create_customer(self, customer_data: CustomerCreate) -> Customer:
        """Create a new customer."""
        customer_dict = customer_data.dict()
        customer_dict["created_at"] = datetime.utcnow()
        customer_dict["updated_at"] = datetime.utcnow()
        customer_dict["device_count"] = 0
        customer_dict["total_alerts"] = 0
        
        result = await self.collection.insert_one(customer_dict)
        customer_dict["_id"] = result.inserted_id
        return Customer(**customer_dict)

    async def get_customer_by_id(self, customer_id: str) -> Optional[Customer]:
        """Get customer by ID."""
        customer_data = await self.collection.find_one({"_id": ObjectId(customer_id)})
        return Customer(**customer_data) if customer_data else None

    async def get_customers(self, skip: int = 0, limit: int = 20, filters: Dict = None) -> List[Customer]:
        """Get list of customers with optional filters."""
        query = filters or {}
        cursor = self.collection.find(query).skip(skip).limit(limit)
        customers = []
        async for customer_data in cursor:
            customers.append(Customer(**customer_data))
        return customers

    async def update_customer(self, customer_id: str, customer_data: CustomerUpdate) -> Optional[Customer]:
        """Update customer."""
        update_data = {k: v for k, v in customer_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()
        
        result = await self.collection.update_one(
            {"_id": ObjectId(customer_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            return await self.get_customer_by_id(customer_id)
        return None

    async def delete_customer(self, customer_id: str) -> bool:
        """Delete customer."""
        result = await self.collection.delete_one({"_id": ObjectId(customer_id)})
        return result.deleted_count > 0

    async def get_customers_count(self, filters: Dict = None) -> int:
        """Get total count of customers."""
        query = filters or {}
        return await self.collection.count_documents(query)

class DeviceService:
    def __init__(self):
        self.db = get_database()
        self.collection = self.db.devices

    async def create_device(self, device_data: DeviceCreate) -> Device:
        """Create a new device."""
        # Check if device ID already exists
        existing_device = await self.collection.find_one({"device_id": device_data.device_id})
        if existing_device:
            raise ValueError("Device with this ID already exists")
        
        device_dict = device_data.dict()
        device_dict["created_at"] = datetime.utcnow()
        device_dict["updated_at"] = datetime.utcnow()
        device_dict["last_heartbeat"] = datetime.utcnow()
        device_dict["alert_count"] = 0
        
        result = await self.collection.insert_one(device_dict)
        device_dict["_id"] = result.inserted_id
        
        # Update customer device count
        await self.db.customers.update_one(
            {"_id": device_data.customer_id},
            {"$inc": {"device_count": 1}}
        )
        
        return Device(**device_dict)

    async def get_device_by_id(self, device_id: str) -> Optional[Device]:
        """Get device by ID."""
        device_data = await self.collection.find_one({"_id": ObjectId(device_id)})
        return Device(**device_data) if device_data else None

    async def get_device_by_device_id(self, device_id: str) -> Optional[Device]:
        """Get device by device_id field."""
        device_data = await self.collection.find_one({"device_id": device_id})
        return Device(**device_data) if device_data else None

    async def get_devices(self, skip: int = 0, limit: int = 20, filters: Dict = None) -> List[Device]:
        """Get list of devices with optional filters."""
        query = filters or {}
        cursor = self.collection.find(query).skip(skip).limit(limit)
        devices = []
        async for device_data in cursor:
            devices.append(Device(**device_data))
        return devices

    async def update_device(self, device_id: str, device_data: DeviceUpdate) -> Optional[Device]:
        """Update device."""
        update_data = {k: v for k, v in device_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()
        
        result = await self.collection.update_one(
            {"_id": ObjectId(device_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            return await self.get_device_by_id(device_id)
        return None

    async def update_device_heartbeat(self, device_id: str) -> bool:
        """Update device last heartbeat."""
        result = await self.collection.update_one(
            {"device_id": device_id},
            {"$set": {"last_heartbeat": datetime.utcnow(), "status": DeviceStatus.ACTIVE}}
        )
        return result.modified_count > 0

    async def get_devices_count(self, filters: Dict = None) -> int:
        """Get total count of devices."""
        query = filters or {}
        return await self.collection.count_documents(query)

class AlertService:
    def __init__(self):
        self.db = get_database()
        self.collection = self.db.alerts

    async def create_alert(self, alert_data: AlertCreate) -> Alert:
        """Create a new alert."""
        # Get device to find customer_id
        device = await self.db.devices.find_one({"device_id": alert_data.device_id})
        if not device:
            raise ValueError("Device not found")
        
        alert_dict = alert_data.dict()
        alert_dict["device_id"] = device["_id"]
        alert_dict["customer_id"] = device["customer_id"]
        alert_dict["created_at"] = datetime.utcnow()
        alert_dict["updated_at"] = datetime.utcnow()
        alert_dict["acknowledged"] = False
        alert_dict["resolved"] = False
        
        result = await self.collection.insert_one(alert_dict)
        alert_dict["_id"] = result.inserted_id
        
        # Update device and customer alert counts
        await self.db.devices.update_one(
            {"_id": device["_id"]},
            {"$inc": {"alert_count": 1}}
        )
        await self.db.customers.update_one(
            {"_id": device["customer_id"]},
            {"$inc": {"total_alerts": 1}}
        )
        
        return Alert(**alert_dict)

    async def get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        """Get alert by ID."""
        alert_data = await self.collection.find_one({"_id": ObjectId(alert_id)})
        return Alert(**alert_data) if alert_data else None

    async def get_alerts(self, skip: int = 0, limit: int = 20, filters: Dict = None) -> List[Alert]:
        """Get list of alerts with optional filters."""
        query = filters or {}
        cursor = self.collection.find(query).sort("timestamp", DESCENDING).skip(skip).limit(limit)
        alerts = []
        async for alert_data in cursor:
            alerts.append(Alert(**alert_data))
        return alerts

    async def acknowledge_alert(self, alert_id: str, user_id: str) -> Optional[Alert]:
        """Acknowledge an alert."""
        result = await self.collection.update_one(
            {"_id": ObjectId(alert_id)},
            {
                "$set": {
                    "acknowledged": True,
                    "acknowledged_by": ObjectId(user_id),
                    "acknowledged_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        if result.modified_count:
            return await self.get_alert_by_id(alert_id)
        return None

    async def resolve_alert(self, alert_id: str, user_id: str) -> Optional[Alert]:
        """Resolve an alert."""
        result = await self.collection.update_one(
            {"_id": ObjectId(alert_id)},
            {
                "$set": {
                    "resolved": True,
                    "resolved_by": ObjectId(user_id),
                    "resolved_at": datetime.utcnow(),
                    "updated_at": datetime.utcnow()
                }
            }
        )
        
        if result.modified_count:
            return await self.get_alert_by_id(alert_id)
        return None

    async def get_alerts_count(self, filters: Dict = None) -> int:
        """Get total count of alerts."""
        query = filters or {}
        return await self.collection.count_documents(query)

    async def get_dashboard_stats(self) -> Dict[str, Any]:
        """Get dashboard statistics."""
        # Get 24h alert count
        yesterday = datetime.utcnow() - timedelta(days=1)
        alerts_24h = await self.collection.count_documents({
            "timestamp": {"$gte": yesterday}
        })
        
        # Get alerts by type (last 7 days)
        week_ago = datetime.utcnow() - timedelta(days=7)
        pipeline = [
            {"$match": {"timestamp": {"$gte": week_ago}}},
            {"$group": {"_id": "$type", "count": {"$sum": 1}}}
        ]
        alerts_by_type = {}
        async for doc in self.collection.aggregate(pipeline):
            alerts_by_type[doc["_id"]] = doc["count"]
        
        # Get alerts by severity (last 7 days)
        pipeline = [
            {"$match": {"timestamp": {"$gte": week_ago}}},
            {"$group": {"_id": "$severity", "count": {"$sum": 1}}}
        ]
        alerts_by_severity = {}
        async for doc in self.collection.aggregate(pipeline):
            alerts_by_severity[doc["_id"]] = doc["count"]
        
        return {
            "total_alerts_24h": alerts_24h,
            "alerts_by_type": alerts_by_type,
            "alerts_by_severity": alerts_by_severity
        }

class SubscriptionService:
    def __init__(self):
        self.db = get_database()
        self.collection = self.db.subscriptions

    async def create_subscription(self, subscription_data: SubscriptionCreate) -> Subscription:
        """Create a new subscription."""
        subscription_dict = subscription_data.dict()
        subscription_dict["created_at"] = datetime.utcnow()
        subscription_dict["updated_at"] = datetime.utcnow()
        subscription_dict["current_device_count"] = 0
        subscription_dict["current_alert_count"] = 0
        
        result = await self.collection.insert_one(subscription_dict)
        subscription_dict["_id"] = result.inserted_id
        return Subscription(**subscription_dict)

    async def get_subscription_by_customer_id(self, customer_id: str) -> Optional[Subscription]:
        """Get subscription by customer ID."""
        subscription_data = await self.collection.find_one({"customer_id": ObjectId(customer_id)})
        return Subscription(**subscription_data) if subscription_data else None

    async def update_subscription(self, subscription_id: str, subscription_data: SubscriptionUpdate) -> Optional[Subscription]:
        """Update subscription."""
        update_data = {k: v for k, v in subscription_data.dict().items() if v is not None}
        update_data["updated_at"] = datetime.utcnow()
        
        result = await self.collection.update_one(
            {"_id": ObjectId(subscription_id)},
            {"$set": update_data}
        )
        
        if result.modified_count:
            subscription_data = await self.collection.find_one({"_id": ObjectId(subscription_id)})
            return Subscription(**subscription_data) if subscription_data else None
        return None
