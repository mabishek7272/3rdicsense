"""
Multi-tenant Authentication System
- JWT with org_id and role
- Bcrypt password verification
- Organization-level permissions
"""
import os
from datetime import datetime, timedelta
from typing import Optional
from fastapi import HTTPException, Depends, Request
from jose import JWTError, jwt
from passlib.hash import bcrypt
from bson import ObjectId

# JWT Configuration
JWT_SECRET = os.getenv("JWT_SECRET", "r9GDQF8veWoVbq9m93L8n1DAda8PlxmALY48QUj9rhM=")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify password using bcrypt"""
    return bcrypt.verify(plain_password, hashed_password)

def create_access_token(user_data: dict, expires_delta: Optional[timedelta] = None):
    """Create JWT token with org_id and role"""
    to_encode = user_data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)
    return encoded_jwt

def get_current_user(request: Request):
    """Extract and validate JWT token"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")
    
    token = auth_header.split(" ")[1]
    
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def require_role(required_roles: list):
    """Decorator to require specific roles"""
    def role_checker(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", "")
        if user_role not in required_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker

def get_user_organization(current_user: dict = Depends(get_current_user)):
    """Get user's organization ID"""
    org_id = current_user.get("org_id")
    if not org_id:
        raise HTTPException(status_code=400, detail="No organization associated with user")
    return org_id