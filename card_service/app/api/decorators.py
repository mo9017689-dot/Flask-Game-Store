from functools import wraps

from flask import request, jsonify, current_app

from app.security.hmac_auth import verify_hmac_request
from app.repositories.audit_repo import log_api
from app.extensions import db


def service_auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        ok, err = verify_hmac_request()
        if not ok:
            log_api(request.path, request.method, 401, False, err, request.remote_addr)
            db.session.commit()
            return jsonify({'success': False, 'error': err}), 401
        return f(*args, **kwargs)
    return decorated
