import os
import base64

try:
    from cryptography.fernet import Fernet
    CRYPTO_AVAILABLE = True
except ImportError:
    print("⚠️ cryptography package not available, using base64 encoding")
    CRYPTO_AVAILABLE = False

# Master encryption key from migration script
MASTER_KEY = "4XuuG2NevA6zbcL1t3_fUSjXIGtZItZSonosxekpjCE="

def get_fernet():
    """Get Fernet cipher instance with master key"""
    if not CRYPTO_AVAILABLE:
        return None
    
    try:
        return Fernet(MASTER_KEY)
    except Exception as e:
        print(f"⚠️ Fernet initialization error: {e}")
        return None

def decrypt_rtsp_url(encrypted_url: str) -> str:
    """Decrypt RTSP URL using master key"""
    if not encrypted_url:
        return ""
    
    if not CRYPTO_AVAILABLE:
        return ""
    
    try:
        fernet = get_fernet()
        if fernet:
            decrypted = fernet.decrypt(encrypted_url.encode()).decode()
            return decrypted
    except Exception as e:
        print(f"❌ Decryption error: {e}")
    
    return ""



def encrypt_rtsp_url(rtsp_url: str) -> str:
    """Encrypt RTSP URL using master key"""
    if not rtsp_url:
        return ""
    
    if not CRYPTO_AVAILABLE:
        return rtsp_url
    
    try:
        fernet = get_fernet()
        if fernet:
            return fernet.encrypt(rtsp_url.encode()).decode()
    except Exception as e:
        print(f"❌ Encryption error: {e}")
    
    return rtsp_url