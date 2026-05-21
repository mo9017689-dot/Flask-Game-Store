"""REST client for fictional Virtual Card Service (localhost:4000)."""
import json
import requests
from flask import current_app

from app.services.hmac_util import build_hmac_headers


class CardServiceError(Exception):
    def __init__(self, message, status_code=400):
        self.message = message
        self.status_code = status_code


class CardServiceClient:
    def __init__(self, base_url=None, api_key=None, hmac_secret=None):
        self.base_url = (base_url or current_app.config['CARD_SERVICE_URL']).rstrip('/')
        self.api_key = api_key or current_app.config['CARD_SERVICE_API_KEY']
        self.hmac_secret = hmac_secret or current_app.config['CARD_SERVICE_HMAC_SECRET']

    def _call(self, method, path, payload=None, params=None):
        body = json.dumps(payload) if payload is not None else ''
        headers = build_hmac_headers(body, self.api_key, self.hmac_secret)
        url = f'{self.base_url}{path}'
        try:
            resp = requests.request(
                method, url, data=body if payload is not None else None,
                params=params, headers=headers, timeout=15,
            )
        except requests.RequestException as e:
            raise CardServiceError(f'Card service unreachable: {e}', 503)
        data = resp.json() if resp.content else {}
        if not resp.ok or not data.get('success', False):
            raise CardServiceError(data.get('error', 'Card service error'), resp.status_code)
        return data

    def create_card(self, external_user_id, display_name, tier, email=None):
        return self._call('POST', '/create-card', {
            'external_user_id': str(external_user_id),
            'display_name': display_name,
            'tier': tier,
            'email': email,
        })

    def validate_card(self, card_uuid, last_four, cvv, exp_month, exp_year):
        return self._call('POST', '/validate-card', {
            'card_uuid': card_uuid,
            'last_four': last_four,
            'cvv': cvv,
            'exp_month': int(exp_month),
            'exp_year': int(exp_year),
        })

    def charge_card(self, card_uuid, amount, merchant_ref=None, description=None, session_id=None):
        return self._call('POST', '/charge-card', {
            'card_uuid': card_uuid,
            'amount': round(float(amount), 2),
            'merchant_ref': merchant_ref,
            'description': description,
            'session_id': session_id,
        })

    def freeze_card(self, card_uuid, freeze=True):
        return self._call('POST', '/freeze-card', {
            'card_uuid': card_uuid,
            'freeze': freeze,
            'actor': 'store',
        })

    def get_balance(self, card_uuid):
        return self._call('GET', '/card-balance', params={'card_uuid': card_uuid})

    def get_card_full(self, card_uuid):
        return self._call('GET', '/card-full', params={'card_uuid': card_uuid})

    def transaction_history(self, card_uuid, limit=50):
        return self._call('GET', '/transaction-history', params={
            'card_uuid': card_uuid,
            'limit': limit,
        })
