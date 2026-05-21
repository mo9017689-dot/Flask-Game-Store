from app.extensions import db
from app.models import AuditLog, ApiLog


def log_audit(action: str, actor: str = 'system', card_uuid: str = None, details: str = None):
    entry = AuditLog(action=action, actor=actor, card_uuid=card_uuid, details=details)
    db.session.add(entry)


def log_api(endpoint: str, method: str, status_code: int, success: bool,
            message: str = None, client_ip: str = None):
    entry = ApiLog(
        endpoint=endpoint,
        method=method,
        client_ip=client_ip,
        status_code=status_code,
        success=success,
        message=message,
    )
    db.session.add(entry)
