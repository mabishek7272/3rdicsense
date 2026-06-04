# Multi-tenant Integration Guide

## Files Created:
- `auth_multitenant.py` - New authentication system
- `database_multitenant.py` - Multi-tenant database layer
- `main_multitenant.py` - Updated main application

## Integration Steps:

### 1. Update Login Endpoint
Replace the login logic in main.py with:

```python
from auth_multitenant import verify_password, create_access_token
from database_multitenant import multitenant_db

@app.post("/api/auth/login")
async def login(user_credentials: UserLogin):
    user = await multitenant_db.get_user_by_email(user_credentials.email)
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Use bcrypt verification instead of plaintext
    if not verify_password(user_credentials.password, user.get("hashed_password", "")):
        raise HTTPException(status_code=401, detail="Invalid password")
    
    # Create JWT with org_id and role
    token_data = {
        "sub": user["email"],
        "user_id": str(user["_id"]),
        "org_id": str(user.get("organization_id", "")),
        "role": user.get("role", "owner")
    }
    
    access_token = create_access_token(token_data)
    return {"access_token": access_token, "token_type": "bearer"}
```

### 2. Update Camera Endpoints
Add organization filtering:

```python
from auth_multitenant import get_current_user

@app.get("/api/cameras")
async def get_cameras(current_user: dict = Depends(get_current_user)):
    org_id = current_user.get("org_id")
    cameras = await multitenant_db.get_organization_cameras(org_id)
    return {"cameras": cameras}
```

### 3. Update Alert Endpoints
Add organization filtering:

```python
@app.get("/api/alerts")
async def get_alerts(current_user: dict = Depends(get_current_user)):
    org_id = current_user.get("org_id")
    alerts = await multitenant_db.get_organization_alerts(org_id)
    return {"alerts": alerts}
```

## Testing:
Run `python3 test_multitenant.py` to verify integration.

## Rollback:
If issues occur, restore from backup directory.
