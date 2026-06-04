import os

with open('extracted_users_auth.py', 'r', encoding='utf-8') as f:
    text = f.read()

auth_additions = []
users_additions = []

parts = text.split('\n\n\n')
for part in parts:
    part = part.strip()
    if not part: continue
    if '@app.' in part:
        func_code = part.replace('@app.', '@router.')
        
        if 'auth/me' in func_code or 'auth/logout' in func_code or 'auth/refresh' in func_code:
            # Strip the prefix '/api/auth' for auth.py
            func_code = func_code.replace('/api/auth', '')
            auth_additions.append(func_code)
        else:
            users_additions.append(func_code)

users_py = '''from fastapi import APIRouter, HTTPException, Depends, Request
from datetime import datetime
from bson import ObjectId

from schemas import UserResponse
from mongodb_database import MongoDatabase
from mongodb_auth import get_current_active_user
from middleware import PermissionMiddleware
from mongodb_connection import async_db

router = APIRouter(tags=["users"])
mongo_db = MongoDatabase()

''' + '\n\n'.join(users_additions)

with open('routers/users.py', 'w', encoding='utf-8') as f:
    f.write(users_py)

with open('routers/auth.py', 'r', encoding='utf-8') as f:
    auth_py = f.read()

# Fix prefix and add missing imports
auth_py = auth_py.replace('router = APIRouter(tags=["auth"])', 'router = APIRouter(prefix="/api/auth", tags=["auth"])')

if 'UserResponse' not in auth_py:
    auth_py = auth_py.replace('UserCreate, UserLogin, Token', 'UserCreate, UserLogin, Token, UserResponse')
if 'get_current_active_user' not in auth_py:
    auth_py = auth_py.replace('from mongodb_auth import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES', 'from mongodb_auth import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_active_user')
if 'from bson import ObjectId' not in auth_py:
    auth_py = 'from bson import ObjectId\n' + auth_py

auth_py += '\n\n' + '\n\n'.join(auth_additions)

with open('routers/auth.py', 'w', encoding='utf-8') as f:
    f.write(auth_py)

print('Generated routers/users.py and updated routers/auth.py successfully!')
