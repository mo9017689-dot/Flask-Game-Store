import hashlib
import hmac
import time


def build_hmac_headers(body: str, api_key: str, hmac_secret: str) -> dict:
    ts = str(int(time.time()))
    message = f'{ts}.{body}'.encode()
    sig = hmac.new(hmac_secret.encode(), message, hashlib.sha256).hexdigest()
    return {
        'Content-Type': 'application/json',
        'X-API-KEY': api_key,
        'X-Timestamp': ts,
        'X-Signature': sig,
    }
