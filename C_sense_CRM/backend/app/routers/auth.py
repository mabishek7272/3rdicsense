from jose import jwt, JWTError
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from passlib.context import CryptContext
from typing import List, Optional
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models import User, UserCreate, UserUpdate, Token, LoginRequest
from app.database import get_database
from app.config import settings

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/token", auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return encoded_jwt

# User service functions
async def get_user_by_email(email: str) -> Optional[User]:
    """Get user by email from database"""
    db = get_database()
    user_data = await db.users.find_one({"email": email})
    if user_data:
        db_role = user_data.get("role", "user")
        print(f"DEBUG: Found user {email} with database role: {db_role}")
        # Convert to CRM User model format
        user_dict = {
            "id": str(user_data["_id"]),
            "email": user_data["email"],
            "role": db_role,
            "is_active": user_data.get("is_active", True),
            "created_at": str(user_data.get("created_at", ""))
        }
        print(f"DEBUG: Created user object with role: {user_dict['role']}")
        return User(**user_dict)
    return None

async def authenticate_user(email: str, password: str) -> Optional[User]:
    """Authenticate user with email and password"""
    db = get_database()
    user_data = await db.users.find_one({"email": email})
    if not user_data:
        return None
    
    # Main backend uses plain text passwords
    if user_data.get("password") != password:
        return None
    
    # Convert to CRM User model format
    user_dict = {
        "id": str(user_data["_id"]),
        "email": user_data["email"],
        "role": user_data.get("role", "user"),
        "is_active": user_data.get("is_active", True),
        "created_at": str(user_data.get("created_at", ""))
    }
    
    return User(**user_dict)

async def create_user(user_data: UserCreate) -> User:
    """Create a new user"""
    db = get_database()
    
    # Hash the password
    hashed_password = get_password_hash(user_data.password)
    
    # Create user document
    user_dict = user_data.model_dump()
    user_dict["hashed_password"] = hashed_password
    del user_dict["password"]  # Remove plain password
    user_dict["created_at"] = datetime.utcnow()
    user_dict["updated_at"] = datetime.utcnow()
    
    # Insert user
    result = await db.users.insert_one(user_dict)
    user_dict["id"] = str(result.inserted_id)
    
    return User(**user_dict)

async def get_users_list(skip: int = 0, limit: int = 100) -> List[User]:
    """Get list of users"""
    db = get_database()
    cursor = db.users.find().skip(skip).limit(limit)
    users = []
    async for user_data in cursor:
        users.append(User(**user_data))
    return users

async def get_current_user(token: Optional[str] = Depends(oauth2_scheme)) -> User:
    print(f"DEBUG: get_current_user called with token: {token[:20] if token else 'None'}...")
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials - no token provided",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if not token or token == "null":
        print(f"DEBUG: No token provided or token is null")
        raise credentials_exception
    
    try:
        print(f"DEBUG: Decoding JWT token...")
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        print(f"DEBUG: JWT decoded successfully, email: {email}")
        if email is None:
            print(f"DEBUG: No email in JWT payload")
            raise credentials_exception
    except JWTError as e:
        print(f"DEBUG: JWT decode error: {e}")
        raise credentials_exception
    except Exception as e:
        print(f"DEBUG: JWT decode unexpected error: {e}")
        raise credentials_exception
    
    try:
        print(f"DEBUG: Getting user by email: {email}")
        user = await get_user_by_email(email)
        if user is None:
            print(f"DEBUG: User not found for email: {email}")
            raise credentials_exception
        print(f"DEBUG: User found successfully: {user.email}, role: {user.role}")
        return user
    except Exception as e:
        print(f"DEBUG: Error getting user: {e}")
        import traceback
        traceback.print_exc()
        raise credentials_exception

@router.post("/login", response_model=Token)
async def login(login_data: LoginRequest):
    """Login and get access token."""
    user = await authenticate_user(login_data.email, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")

@router.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """OAuth2 compatible token endpoint."""
    user = await authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    
    return Token(access_token=access_token, token_type="bearer")

@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate):
    """Register a new user."""
    existing_user = await get_user_by_email(user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    user = await create_user(user_data)
    return user

@router.get("/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user information."""
    return current_user

@router.get("/users", response_model=List[User])
async def get_users(
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user)
):
    """Get list of users (admin/superadmin only)."""
    if current_user.role not in ["admin", "superadmin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    users = await get_users_list(skip=skip, limit=limit)
    return users
