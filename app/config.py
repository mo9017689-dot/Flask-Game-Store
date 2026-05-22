import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

class Config:
    # Security: Use environment variables
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-key-change-in-production')
    APP_URL = os.environ.get('APP_URL', 'http://127.0.0.1:9999')
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'sqlite:///store.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Session
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    SESSION_COOKIE_SECURE = False  # Set True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Platform Settings (10% to site owner wallet)
    PLATFORM_COMMISSION = float(os.environ.get('PLATFORM_COMMISSION', '0.10'))
    SITE_OWNER_EMAIL = os.environ.get('SITE_OWNER_EMAIL', 'moCrow@test.com')
    
    # File Upload
    UPLOAD_FOLDER = os.environ.get(
        'UPLOAD_FOLDER',
        os.path.join(BASE_DIR, 'uploads', 'games')
    )
    COVER_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'covers')
    VIDEO_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'videos')
    ALLOWED_EXTENSIONS = {'exe', 'zip'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    ALLOWED_VIDEO_EXTENSIONS = {'mp4', 'webm', 'mov'}
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max file
    
    # Per-file-type size limits (in bytes)
    FILE_SIZE_LIMITS = {
        'exe': 200 * 1024 * 1024,      # Game files: 200MB max
        'zip': 200 * 1024 * 1024,      # Game files: 200MB max
        'png': 10 * 1024 * 1024,       # Images: 10MB max
        'jpg': 10 * 1024 * 1024,
        'jpeg': 10 * 1024 * 1024,
        'gif': 10 * 1024 * 1024,
        'webp': 10 * 1024 * 1024,
        'mp4': 500 * 1024 * 1024,      # Videos: 500MB max
        'webm': 500 * 1024 * 1024,
        'mov': 500 * 1024 * 1024,
    }
    
    # Email verification token expiration (24 hours in seconds)
    VERIFICATION_TOKEN_EXPIRY = 24 * 3600
    
    # Pagination
    ITEMS_PER_PAGE = 12

    # Virtual Card Service (fictional sandbox)
    CARD_SERVICE_URL = os.environ.get('CARD_SERVICE_URL', 'http://127.0.0.1:4000')
    CARD_SERVICE_API_KEY = os.environ.get(
        'CARD_SERVICE_API_KEY', 'dev-store-api-key-change-in-production'
    )
    CARD_SERVICE_HMAC_SECRET = os.environ.get(
        'CARD_SERVICE_HMAC_SECRET', 'dev-hmac-secret-change-in-production'
    )

