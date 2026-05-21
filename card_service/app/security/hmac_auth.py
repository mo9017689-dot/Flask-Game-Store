import hashlib
import hmac
import time

from flask import request, current_app, jsonify


def verify_hmac_request():
    """Validate X-API-KEY and HMAC signature on JSON body."""
    api_key = request.headers.get('X-API-KEY', '')
    if not api_key or api_key != current_app.config['INTERNAL_API_KEY']:
        return False, 'Invalid or missing API key'

    signature = request.headers.get('X-Signature', '')
    timestamp = request.headers.get('X-Timestamp', '')
    if not signature or not timestamp:
        return False, 'Missing HMAC signature or timestamp'

    try:
        ts = int(timestamp)
    except ValueError:
        return False, 'Invalid timestamp'

    if abs(time.time() - ts) > 300:
        return False, 'Request timestamp expired'

    body = request.get_data() or b''
    message = f'{timestamp}.{body.decode("utf-8")}'.encode()
    expected = hmac.new(
        current_app.config['HMAC_SECRET'].encode(),
        message,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        return False, 'Invalid HMAC signature'

    return True, None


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
