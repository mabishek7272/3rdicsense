from pydantic_settings import BaseSettings
from typing import List
from pydantic import field_validator
import os

class Settings(BaseSettings):
    # App Configuration
    app_name: str = "Csense CRM"
    version: str = "1.0.0"
    environment: str = "production"
    debug: bool = False
    
    # Database - Force localhost connection for CRM
    mongodb_url: str = 'mongodb://csense_app:AnotherSecurePassword456%21%40%23@localhost:27017/csense_production_db?authSource=csense_production_db'
    database_name: str = 'csense_production_db'
    
    # JWT Authentication
    secret_key: str = os.getenv('SECRET_KEY', 'your-secret-key-here-change-in-production')
    algorithm: str = "HS256"
    access_token_expire_minutes: int = int(os.getenv('ACCESS_TOKEN_EXPIRE_MINUTES', '1440'))
    
    # CORS
    allowed_origins: str = os.getenv('ALLOWED_ORIGINS', 'https://crm.csense.airivu.in,https://csense.airivu.in,http://localhost:3000,http://localhost:5173')
    
    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(',')]
    
    # Pagination
    default_page_size: int = 20
    max_page_size: int = 100
    
    # File Upload
    max_file_size: int = 5242880  # 5MB
    upload_dir: str = "uploads/"
    
    # External APIs
    csense_api_url: str = os.getenv('CSENSE_API_URL', 'http://localhost:8001')
    csense_api_key: str = os.getenv('CSENSE_API_KEY', 'your-csense-api-key')
    
    # Email
    smtp_host: str = os.getenv('SMTP_HOST', 'smtp.gmail.com')
    smtp_port: int = int(os.getenv('SMTP_PORT', '587'))
    smtp_username: str = os.getenv('SMTP_USERNAME', '')
    smtp_password: str = os.getenv('SMTP_PASSWORD', '')
    
    # Security
    secure_cookies: bool = os.getenv('SECURE_COOKIES', 'False').lower() == 'true'
    https_only: bool = os.getenv('HTTPS_ONLY', 'False').lower() == 'true'
    
    class Config:
        # env_file removed
        case_sensitive = False
        extra = "ignore"  # Allow extra fields in environment

settings = Settings()
