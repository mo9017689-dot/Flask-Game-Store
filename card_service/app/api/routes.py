from flask import Blueprint, request, jsonify, current_app

from app.extensions import db, limiter
from app.api.decorators import service_auth_required
from app.services.card_service import (
    create_card,
    validate_card,
    charge_card,
    freeze_card,
    get_balance,
    get_card_full,
    transaction_history,
    CardServiceError,
)
from app.repositories.audit_repo import log_api

api_bp = Blueprint('api', __name__)


def _handle(fn):
    try:
        return fn()
    except CardServiceError as e:
        log_api(request.path, request.method, e.code, False, e.message, request.remote_addr)
        db.session.commit()
        return jsonify({'success': False, 'error': e.message}), e.code
    except Exception as e:
        log_api(request.path, request.method, 500, False, str(e), request.remote_addr)
        db.session.commit()
        return jsonify({'success': False, 'error': 'Internal error'}), 500


@api_bp.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'service': 'virtual-card-sandbox'})


@api_bp.route('/create-card', methods=['POST'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_DEFAULT', '120 per minute'))
@service_auth_required
def api_create_card():
    def run():
        data = request.get_json(force=True) or {}
        required = ['external_user_id', 'display_name', 'tier']
        if not all(data.get(k) for k in required):
            return jsonify({'success': False, 'error': 'Missing fields'}), 400
        card = create_card(
            data['external_user_id'],
            data['display_name'],
            data['tier'],
            data.get('email'),
        )
        log_api(request.path, request.method, 201, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, 'card': card}), 201
    return _handle(run)


@api_bp.route('/validate-card', methods=['POST'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_VALIDATE', '20 per minute'))
@service_auth_required
def api_validate_card():
    def run():
        data = request.get_json(force=True) or {}
        for k in ('card_uuid', 'last_four', 'cvv', 'exp_month', 'exp_year'):
            if k not in data:
                return jsonify({'success': False, 'error': f'Missing {k}'}), 400
        result = validate_card(
            data['card_uuid'], data['last_four'], data['cvv'],
            data['exp_month'], data['exp_year'],
        )
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, **result})
    return _handle(run)


@api_bp.route('/charge-card', methods=['POST'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_CHARGE', '30 per minute'))
@service_auth_required
def api_charge_card():
    def run():
        data = request.get_json(force=True) or {}
        if 'card_uuid' not in data or 'amount' not in data:
            return jsonify({'success': False, 'error': 'Missing card_uuid or amount'}), 400
        result = charge_card(
            data['card_uuid'],
            data['amount'],
            data.get('merchant_ref'),
            data.get('description'),
            data.get('session_id'),
        )
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, **result})
    return _handle(run)


@api_bp.route('/freeze-card', methods=['POST'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_DEFAULT', '120 per minute'))
@service_auth_required
def api_freeze_card():
    def run():
        data = request.get_json(force=True) or {}
        if 'card_uuid' not in data:
            return jsonify({'success': False, 'error': 'Missing card_uuid'}), 400
        card = freeze_card(data['card_uuid'], data.get('freeze', True), data.get('actor', 'api'))
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, 'card': card})
    return _handle(run)


@api_bp.route('/card-balance', methods=['GET'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_DEFAULT', '120 per minute'))
@service_auth_required
def api_card_balance():
    def run():
        card_uuid = request.args.get('card_uuid')
        if not card_uuid:
            return jsonify({'success': False, 'error': 'Missing card_uuid'}), 400
        card = get_balance(card_uuid)
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, 'card': card})
    return _handle(run)


@api_bp.route('/card-full', methods=['GET'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_DEFAULT', '120 per minute'))
@service_auth_required
def api_card_full():
    def run():
        card_uuid = request.args.get('card_uuid')
        if not card_uuid:
            return jsonify({'success': False, 'error': 'Missing card_uuid'}), 400
        card = get_card_full(card_uuid)
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, 'card': card})
    return _handle(run)


@api_bp.route('/transaction-history', methods=['GET'])
@limiter.limit(lambda: current_app.config.get('RATELIMIT_DEFAULT', '120 per minute'))
@service_auth_required
def api_transaction_history():
    def run():
        card_uuid = request.args.get('card_uuid')
        limit = request.args.get('limit', 50, type=int)
        if not card_uuid:
            return jsonify({'success': False, 'error': 'Missing card_uuid'}), 400
        result = transaction_history(card_uuid, limit)
        log_api(request.path, request.method, 200, True, None, request.remote_addr)
        db.session.commit()
        return jsonify({'success': True, **result})
    return _handle(run)
