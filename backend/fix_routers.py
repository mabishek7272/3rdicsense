"""Fix common name/import mismatches across all routers."""
import os, re

router_dir = 'routers'
files = [f for f in os.listdir(router_dir) if f.endswith('.py') and f != '__init__.py']

FIXES = {
    'Depends(get_current_user)': 'Depends(get_current_active_user)',
    'from mongodb_auth import get_current_active_user\n': 'from mongodb_auth import get_current_active_user\n',  # keep existing
}

# Simple string replacements
STR_FIXES = [
    # Wrong function name
    ('get_current_user)', 'get_current_active_user)'),
    # Wrong import that pulls get_current_user alone
    ('from mongodb_auth import get_current_user', 'from mongodb_auth import get_current_active_user'),
    # Cameras router: mask_rtsp_password used but not imported
    ('from permission_middleware import PermissionMiddleware', 
     'from permission_middleware import PermissionMiddleware\nfrom services.shared import mask_rtsp_password, notify_edge_device_camera_deletion, active_detections, user_stopped_streams, UNIFIED_DETECTION_ENDPOINT, SNAPSHOT_DIR, _get_primary_usecase, send_alert_to_authorized_users'),
    # Avoid double-applying the services import
]

for fname in sorted(files):
    fpath = os.path.join(router_dir, fname)
    with open(fpath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content

    # Fix 1: wrong get_current_user name (not inside a string like 'get_current_active_user')
    content = re.sub(r'\bget_current_user\b(?!_active)', 'get_current_active_user', content)
    
    # Fix 2: ensure services.shared is imported in routers that need shared state
    # (skip auth.py and users.py which don't need it heavily)
    if fname not in ('auth.py', 'users.py', '__init__.py'):
        if 'services.shared' not in content and 'from services' not in content:
            # Add a minimal shared import after the permission_middleware import
            content = content.replace(
                'from permission_middleware import PermissionMiddleware\n',
                'from permission_middleware import PermissionMiddleware\nfrom services.shared import (\n    active_detections, user_stopped_streams, UNIFIED_DETECTION_ENDPOINT,\n    SNAPSHOT_DIR, _get_primary_usecase, mask_rtsp_password,\n    send_alert_to_authorized_users, notify_edge_device_camera_deletion,\n)\n',
                1  # only first occurrence
            )

    if content != original:
        with open(fpath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'Fixed: {fname}')
    else:
        print(f'No change: {fname}')
