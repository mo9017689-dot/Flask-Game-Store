import os
from datetime import timedelta
from cryptography.fernet import Fernet

# card_service/app -> parent is service root (/app in Docker)
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


def _sqlite_uri(db_path):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return 'sqlite:///' + db_path.replace('\\', '/')


def _get_default_encryption_key():
    """Generate a stable dev encryption key for sandbox."""
    # Use a fixed dev key for reproducible behavior
    # In production, this MUST be set via CARD_ENCRYPTION_KEY environment variable
    key = os.environ.get('CARD_ENCRYPTION_KEY', '')
    if not key:
        # Dev fallback: generate a key deterministically from the SECRET_KEY
        secret = os.environ.get('CARD_SECRET_KEY', 'card-dev-secret')
        # Generate a stable Fernet key from secret
        import hashlib
        import base64
        # Create a 32-byte seed from the secret
        seed = hashlib.sha256(secret.encode()).digest()
        # Fernet requires base64-encoded 32-byte key
        key = base64.urlsafe_b64encode(seed).decode()
        # Verify it's a valid Fernet key by testing it
        try:
            Fernet(key)
        except Exception as e:
            raise ValueError(f"Generated invalid Fernet key: {e}. Key: {key}")
    return key


class Config:
    SECRET_KEY = os.environ.get('CARD_SECRET_KEY', 'card-dev-secret')
    _default_db = os.path.join(BASE_DIR, 'instance', 'card_service.db')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'CARD_DATABASE_URL',
        _sqlite_uri(_default_db),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}

    INTERNAL_API_KEY = os.environ.get('CARD_INTERNAL_API_KEY', 'dev-store-api-key-change-in-production')
    HMAC_SECRET = os.environ.get('CARD_HMAC_SECRET', 'dev-hmac-secret-change-in-production')

    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', SECRET_KEY)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=1)

    ENCRYPTION_KEY = _get_default_encryption_key()

    RATELIMIT_STORAGE_URI = os.environ.get('RATELIMIT_STORAGE_URI', 'memory://')
    RATELIMIT_DEFAULT = os.environ.get('RATELIMIT_DEFAULT', '120 per minute')
    RATELIMIT_VALIDATE = os.environ.get('RATELIMIT_VALIDATE', '20 per minute')
    RATELIMIT_CHARGE = os.environ.get('RATELIMIT_CHARGE', '30 per minute')

    TIER_BALANCES = {
        'blue': 50.0,
        'purple': 100.0,
        'gold': 500.0,
        'black': 1000.0,
    }

    MAX_FAILED_ATTEMPTS = 5
    FRAUD_CHARGE_WINDOW_SEC = 300
    FRAUD_MAX_CHARGES_IN_WINDOW = 5
    FRAUD_MAX_SINGLE_CHARGE = 2500.0

    ADMIN_PASSWORD = os.environ.get('CARD_ADMIN_PASSWORD', 'admin123')
