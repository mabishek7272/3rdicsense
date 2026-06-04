#!/usr/bin/env python3
"""
Debug authentication issues
"""

def debug_token_issue():
    """Debug what's happening with tokens"""
    
    # Check if multi-tenant files exist
    import os
    files_to_check = [
        "auth_multitenant.py",
        "database_multitenant.py", 
        "main.py"
    ]
    
    print("🔍 Debugging Authentication Issues")
    print("=" * 40)
    
    for file in files_to_check:
        if os.path.exists(file):
            print(f"✅ {file} exists")
        else:
            print(f"❌ {file} missing")
    
    # Check main.py for auth function
    try:
        with open("main.py", "r") as f:
            content = f.read()
            
        if "get_current_user" in content:
            print("✅ get_current_user function found")
            
            # Extract the function
            import re
            pattern = r'async def get_current_user.*?(?=async def|\Z)'
            match = re.search(pattern, content, re.DOTALL)
            if match:
                func_content = match.group(0)
                print("\n📋 Current get_current_user function:")
                print("-" * 40)
                print(func_content[:500] + "..." if len(func_content) > 500 else func_content)
        else:
            print("❌ get_current_user function not found")
            
    except Exception as e:
        print(f"❌ Error reading main.py: {e}")

def create_working_auth_patch():
    """Create a working auth patch that handles both token types"""
    
    patch_content = '''#!/usr/bin/env python3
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
    old_pattern = r'async def get_current_user\\(token: str = Depends\\(oauth2_scheme\\)\\):.*?(?=async def|\\Z)'
    
    new_function = """async def get_current_user(token: str = Depends(oauth2_scheme)):
    \"\"\"Enhanced authentication supporting both token formats\"\"\"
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
'''
    
    with open("fix_auth_final.py", "w") as f:
        f.write(patch_content)
    
    print("✅ Created fix_auth_final.py")

if __name__ == "__main__":
    debug_token_issue()
    create_working_auth_patch()