"""
Configuration settings for unified notification system
"""

import os
from pathlib import Path

# Firebase Admin SDK Configuration
# You need to place your Firebase service account key file in the backend directory
FIREBASE_SERVICE_ACCOUNT_KEY = os.path.join(os.path.dirname(__file__), "firebase-service-account-key.json")

# Web Push Configuration (VAPID keys)
# Generated with generate_vapid_keys.py
VAPID_PRIVATE_KEY = os.getenv("VAPID_PRIVATE_KEY", """-----BEGIN PRIVATE KEY-----
MIGHAgEAMBMGByqGSM49AgEGCCqGSM49AwEHBG0wawIBAQQgwopilL2otiR9Vq1K
aYz45xu2f8NAp1UlNyYs381C51GhRANCAARzeabvFQa69FhKkjIsQFLVxg7j3cDC
EdL8ZRCKhKFia66XL1H7Ya9Pz/fJD77PRc+ViWjLTyIZEHiBWcGEw+H8
-----END PRIVATE KEY-----""")

VAPID_PUBLIC_KEY = os.getenv("VAPID_PUBLIC_KEY", "BFTg597-v2UvqoJJjUb_r3nO1EgBljttfLo4ygpXIkyVbVEt6I3oM1aUSbMdGktMjBifxEHl0fNkSkljDs_byQQ")
VAPID_CLAIMS = {
    "sub": "mailto:admin@csense.com"  # Replace with your actual email
}

# Database Configuration
DATABASE_PATH = os.path.join(os.path.dirname(__file__), "csense_users.db")

# Notification Settings
NOTIFICATION_SETTINGS = {
    "enable_websocket": True,
    "enable_fcm": True,
    "enable_web_push": True,
    "max_retries": 3,
    "batch_size": 100
}

# FCM Configuration
FCM_CONFIG = {
    "android": {
        "priority": "high",
        "ttl": 3600
    },
    "ios": {
        "priority": "10",
        "ttl": 3600
    }
}

# Web Push Configuration
WEB_PUSH_CONFIG = {
    "ttl": 3600,
    "timeout": 30
}