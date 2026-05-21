import hashlib
import os
import secrets
from datetime import datetime, timedelta

from cryptography.fernet import Fernet, InvalidToken


def _get_fernet(encryption_key: str) -> Fernet:
    if encryption_key:
        key = encryption_key.encode() if isinstance(encryption_key, str) else encryption_key
        try:
            return Fernet(key)
        except Exception as e:
            # In production, this should not happen. The key must be valid.
            # For dev, if the key format is invalid, we've already generated a proper one in config.py
            raise ValueError(f"Invalid Fernet encryption key: {e}")
    raise ValueError("Encryption key not provided")


def hash_card_number(card_number: str) -> str:
    normalized = ''.join(c for c in card_number if c.isdigit())
    return hashlib.sha256(normalized.encode()).hexdigest()


def encrypt_cvv(cvv: str, encryption_key: str) -> str:
    f = _get_fernet(encryption_key)
    return f.encrypt(cvv.encode()).decode()


def decrypt_cvv(token: str, encryption_key: str) -> str:
    f = _get_fernet(encryption_key)
    try:
        return f.decrypt(token.encode()).decode()
    except InvalidToken:
        # Token is invalid - this means it was encrypted with a different key
        # Log this for debugging but don't silently return empty string
        import sys
        print(f"WARNING: Failed to decrypt CVV - token validation failed", file=sys.stderr)
        return ''
    except Exception as e:
        import sys
        print(f"WARNING: Decryption error: {e}", file=sys.stderr)
        return ''


def generate_card_number() -> str:
    """Fictional 16-digit PAN for sandbox only (always exactly 16 digits)."""
    return '4' + ''.join(secrets.choice('0123456789') for _ in range(15))


def format_pan(card_number: str) -> str:
    """Format 16 digits as XXXX XXXX XXXX XXXX."""
    digits = ''.join(c for c in str(card_number) if c.isdigit())
    if len(digits) != 16:
        return digits
    return ' '.join(digits[i:i + 4] for i in range(0, 16, 4))


def encrypt_pan(pan: str, encryption_key: str) -> str:
    return encrypt_cvv(pan, encryption_key)


def decrypt_pan(token: str, encryption_key: str) -> str:
    return decrypt_cvv(token, encryption_key)


def generate_cvv() -> str:
    return ''.join(secrets.choice('0123456789') for _ in range(3))


def generate_expiry():
    now = datetime.utcnow()
    return now.month, now.year + 3


def transaction_signature(transaction_uuid: str, card_uuid: str, amount: float) -> str:
    payload = f'{transaction_uuid}:{card_uuid}:{amount:.2f}'
    return hashlib.sha256(payload.encode()).hexdigest()
