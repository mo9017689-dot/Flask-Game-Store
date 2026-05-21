from flask import Blueprint, render_template, request, jsonify, current_app
from flask_jwt_extended import create_access_token, jwt_required

from app.extensions import db
from app.models import VirtualCard, CardOwner, CardTransaction, FraudLog, ApiLog, AuditLog
from app.services.card_service import freeze_card, CardServiceError
from app.security.crypto import decrypt_pan, format_pan

admin_bp = Blueprint('admin', __name__, url_prefix='/admin', template_folder='../templates')


@admin_bp.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        data = request.get_json(silent=True) or {}
        username = data.get('username') or request.form.get('username')
        password = data.get('password') or request.form.get('password')
        if username == 'admin' and password == current_app.config.get('ADMIN_PASSWORD', 'admin123'):
            token = create_access_token(identity='card_admin')
            return jsonify({'success': True, 'access_token': token})
        return jsonify({'success': False, 'error': 'Invalid credentials'}), 401
    return render_template('admin/login.html')


@admin_bp.route('/dashboard')
def dashboard():
    return render_template('admin/dashboard.html')


@admin_bp.route('/api/stats', methods=['GET'])
@jwt_required()
def stats():
    return jsonify({
        'cards': VirtualCard.query.count(),
        'owners': CardOwner.query.count(),
        'transactions': CardTransaction.query.count(),
        'frozen_cards': VirtualCard.query.filter_by(is_frozen=True).count(),
        'fraud_events': FraudLog.query.count(),
        'suspicious_txns': CardTransaction.query.filter_by(is_suspicious=True).count(),
    })


@admin_bp.route('/api/cards', methods=['GET'])
@jwt_required()
def list_cards():
    cards = (
        VirtualCard.query
        .order_by(VirtualCard.created_at.desc())
        .limit(100)
        .all()
    )
    enc_key = current_app.config['ENCRYPTION_KEY']
    out = []
    for c in cards:
        pan_full = ''
        pan_formatted = f'**** **** **** {c.last_four}'
        if c.pan_encrypted:
            pan_full = decrypt_pan(c.pan_encrypted, enc_key)
            if len(pan_full) == 16:
                pan_formatted = format_pan(pan_full)
        owner = c.owner
        out.append({
            'uuid': c.uuid,
            'masked_pan': f'**** **** **** {c.last_four}',
            'card_number': pan_full,
            'card_number_formatted': pan_formatted,
            'last_four': c.last_four,
            'tier': c.tier,
            'balance': c.balance,
            'is_frozen': c.is_frozen,
            'fraud_score': c.fraud_score,
            'requested_by': owner.display_name if owner else 'Unknown',
            'requester_email': owner.email if owner else None,
            'external_user_id': owner.external_user_id if owner else None,
        })
    return jsonify({'cards': out})


@admin_bp.route('/api/fraud-logs', methods=['GET'])
@jwt_required()
def fraud_logs():
    logs = FraudLog.query.order_by(FraudLog.created_at.desc()).limit(50).all()
    return jsonify({
        'logs': [
            {
                'id': l.id,
                'event_type': l.event_type,
                'severity': l.severity,
                'details': l.details,
                'created_at': l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ]
    })


@admin_bp.route('/api/audit-logs', methods=['GET'])
@jwt_required()
def audit_logs():
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(80).all()
    return jsonify({
        'logs': [
            {
                'action': l.action,
                'actor': l.actor,
                'card_uuid': l.card_uuid,
                'details': l.details,
                'created_at': l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ]
    })


@admin_bp.route('/api/freeze', methods=['POST'])
@jwt_required()
def admin_freeze():
    data = request.get_json() or {}
    try:
        card = freeze_card(data['card_uuid'], data.get('freeze', True), actor='admin')
        return jsonify({'success': True, 'card': card})
    except CardServiceError as e:
        return jsonify({'success': False, 'error': e.message}), e.code
