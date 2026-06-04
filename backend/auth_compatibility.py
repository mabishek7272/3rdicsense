
# Multi-tenant Authentication Compatibility Layer
from auth_multitenant import verify_multitenant_token
from database_multitenant import multitenant_db

async def get_current_user_multitenant(token: str = Depends(oauth2_scheme)):
    """Enhanced user authentication supporting both old and new JWT formats"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Try multi-tenant token first
        payload = verify_multitenant_token(token)
        if payload:
            user_id = payload.get("user_id")
            org_id = payload.get("org_id") 
            role = payload.get("role", "owner")
            
            if user_id:
                user = await multitenant_db.get_user_by_id(user_id)
                if user:
                    user["role"] = role
                    user["organization_id"] = org_id
                    return user
        
        # Fallback to old token format
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
            
        user = await mongo_db.get_user_by_email(email)
        if user is None:
            raise credentials_exception
            
        return user
        
    except JWTError:
        raise credentials_exception

# Replace the existing get_current_user dependency
get_current_user = get_current_user_multitenant
