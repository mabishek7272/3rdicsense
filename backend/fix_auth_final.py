#!/usr/bin/env python3
import re

def fix_auth():
    """Fix authentication to handle both old and new tokens"""
    
    with open("main.py", "r") as f:
        content = f.read()
    
    # Add imports at the top if not present
    if "MULTITENANT_AVAILABLE = " not in content:
        # Find the imports section
        import_pos = content.find("from fastapi import")
        if import_pos != -1:
            before_imports = content[:import_pos]
            after_imports = content[import_pos:]
            
            multitenant_imports = """# Multi-tenant auth support
try:
    from auth_multitenant import verify_multitenant_token
    from database_multitenant import multitenant_db
    MULTITENANT_AVAILABLE = True
    print("✅ Multi-tenant auth modules loaded")
except ImportError as e:
    MULTITENANT_AVAILABLE = False
    print(f"⚠️ Multi-tenant auth not available: {e}")

"""
            content = before_imports + multitenant_imports + after_imports
    
    # Replace get_current_user function
    old_pattern = r'async def get_current_user\(token: str = Depends\(oauth2_scheme\)\):.*?(?=async def|\Z)'
    
    new_function = """async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Enhanced authentication supporting both token formats"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # First try multi-tenant token validation
        if MULTITENANT_AVAILABLE:
            try:
                payload = verify_multitenant_token(token)
                if payload and payload.get("user_id"):
                    user_id = payload.get("user_id")
                    user = await multitenant_db.get_user_by_id(user_id)
                    if user:
                        # Add multi-tenant fields
                        user["role"] = payload.get("role", "owner")
                        user["organization_id"] = payload.get("org_id", "")
                        print(f"✅ Multi-tenant auth success for user: {user.get('email')}")
                        return user
            except Exception as e:
                print(f"⚠️ Multi-tenant auth failed: {e}")
                # Continue to old token validation
        
        # Fallback to original token validation
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
            
        user = await mongo_db.get_user_by_email(email)
        if user is None:
            raise credentials_exception
            
        print(f"✅ Legacy auth success for user: {email}")
        return user
        
    except JWTError as e:
        print(f"❌ JWT validation failed: {e}")
        raise credentials_exception
    except Exception as e:
        print(f"❌ Auth error: {e}")
        raise credentials_exception

"""
    
    # Replace the function
    content = re.sub(old_pattern, new_function, content, flags=re.DOTALL)
    
    # Write back
    with open("main.py", "w") as f:
        f.write(content)
    
    print("✅ Authentication fixed - supports both token types")

if __name__ == "__main__":
    fix_auth()
