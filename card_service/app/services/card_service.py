import uuid
from datetime import datetime, timedelta

from flask import current_app

from app.extensions import db
from app.models import CardOwner, VirtualCard, CardTransaction, FraudLog
from app.repositories import card_repo, audit_repo
from app.security.crypto import (
    hash_card_number,
    encrypt_cvv,
    decrypt_cvv,
    encrypt_pan,
    decrypt_pan,
    format_pan,
    generate_card_number,
    generate_cvv,
    generate_expiry,
    transaction_signature,
)


class CardServiceError(Exception):
    def __init__(self, message, code=400):
        self.message = message
        self.code = code


def _owner_info(card: VirtualCard):
    if not card.owner:
        return {}
    return {
        'requested_by': card.owner.display_name,
        'requester_email': card.owner.email,
        'external_user_id': card.owner.external_user_id,
    }


def _card_public(card: VirtualCard, mask=True, include_owner=False):
    data = {
        'uuid': card.uuid,
        'last_four': card.last_four,
        'masked_pan': f'**** **** **** {card.last_four}',
        'tier': card.tier,
        'balance': round(card.balance, 2),
        'initial_balance': round(card.initial_balance, 2),
        'exp_month': card.exp_month,
        'exp_year': card.exp_year,
        'is_frozen': card.is_frozen,
        'failed_attempts': card.failed_attempts,
        'fraud_score': round(card.fraud_score, 2),
        'created_at': card.created_at.isoformat() if card.created_at else None,
    }
    if include_owner:
        data.update(_owner_info(card))
    return data


def ensure_owner(external_user_id: str, display_name: str, email: str = None):
    owner = card_repo.get_owner_by_external_id(external_user_id)
    if not owner:
        owner = CardOwner(
            external_user_id=str(external_user_id),
            display_name=display_name,
            email=email,
        )
        db.session.add(owner)
        db.session.flush()
    return owner


def create_card(external_user_id: str, display_name: str, tier: str, email: str = None):
    tier = tier.lower()
    balances = current_app.config['TIER_BALANCES']
    if tier not in balances:
        raise CardServiceError('Invalid tier. Use blue, purple, gold, or black.')

    owner = ensure_owner(external_user_id, display_name, email)
    pan = generate_card_number()
    cvv = generate_cvv()
    month, year = generate_expiry()
    initial = balances[tier]

    enc_key = current_app.config['ENCRYPTION_KEY']
    card = VirtualCard(
        card_number_hash=hash_card_number(pan),
        pan_encrypted=encrypt_pan(pan, enc_key),
        last_four=pan[-4:],
        cvv_encrypted=encrypt_cvv(cvv, enc_key),
        exp_month=month,
        exp_year=year,
        owner_id=owner.id,
        tier=tier,
        balance=initial,
        initial_balance=initial,
    )
    db.session.add(card)
    db.session.flush()

    audit_repo.log_audit('card_created', actor='api', card_uuid=card.uuid,
                         details=f'tier={tier} balance={initial}')
    db.session.commit()
    card.owner = owner

    data = _card_public(card, include_owner=True)
    # Return full PAN/CVV once at creation for fictional sandbox display only
    data['card_number'] = pan
    data['card_number_formatted'] = format_pan(pan)
    data['cvv'] = cvv
    return data


def validate_card(card_uuid: str, last_four: str, cvv: str, exp_month: int, exp_year: int):
    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    if card.is_frozen:
        raise CardServiceError('Card is frozen')

    ok = (
        card.last_four == str(last_four)[-4:]
        and decrypt_cvv(card.cvv_encrypted, current_app.config['ENCRYPTION_KEY']) == str(cvv)
        and card.exp_month == int(exp_month)
        and card.exp_year == int(exp_year)
    )

    if not ok:
        card.failed_attempts += 1
        audit_repo.log_audit('validation_failed', card_uuid=card.uuid,
                             details=f'attempts={card.failed_attempts}')
        if card.failed_attempts >= current_app.config['MAX_FAILED_ATTEMPTS']:
            card.is_frozen = True
            db.session.add(FraudLog(
                card_id=card.id,
                event_type='card_frozen',
                severity='high',
                details='Too many failed validation attempts',
                fraud_score_delta=25,
            ))
            card.fraud_score = min(100, card.fraud_score + 25)
            audit_repo.log_audit('card_frozen', card_uuid=card.uuid, details='max failures')
        db.session.commit()
        raise CardServiceError('Invalid card credentials')

    card.failed_attempts = 0
    db.session.commit()
    return {'valid': True, 'card': _card_public(card)}


def _fraud_check(card: VirtualCard, amount: float):
    suspicious = False
    reasons = []
    since = datetime.utcnow() - timedelta(seconds=current_app.config['FRAUD_CHARGE_WINDOW_SEC'])
    count = card_repo.recent_charges_in_window(card.id, since)
    if count >= current_app.config['FRAUD_MAX_CHARGES_IN_WINDOW']:
        suspicious = True
        reasons.append('velocity_limit')
    if amount > current_app.config['FRAUD_MAX_SINGLE_CHARGE']:
        suspicious = True
        reasons.append('abnormal_amount')
    if card.fraud_score >= 70:
        suspicious = True
        reasons.append('high_fraud_score')
    return suspicious, reasons


def charge_card(card_uuid: str, amount: float, merchant_ref: str = None,
                description: str = None, session_id: str = None):
    amount = round(float(amount), 2)
    if amount <= 0:
        raise CardServiceError('Amount must be positive')

    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    if card.is_frozen:
        raise CardServiceError('Card is frozen')
    if card.balance < amount:
        txn_uuid = str(uuid.uuid4())
        sig = transaction_signature(txn_uuid, card.uuid, amount)
        fail_txn = CardTransaction(
            transaction_uuid=txn_uuid,
            signature_hash=sig,
            card_id=card.id,
            amount=amount,
            balance_before=card.balance,
            balance_after=card.balance,
            status='failed',
            merchant_ref=merchant_ref,
            description=description or 'Insufficient balance',
        )
        db.session.add(fail_txn)
        audit_repo.log_audit('charge_failed', card_uuid=card.uuid, details='insufficient_balance')
        db.session.commit()
        raise CardServiceError('Insufficient fictional balance')

    suspicious, reasons = _fraud_check(card, amount)
    balance_before = card.balance
    card.balance = round(card.balance - amount, 2)
    txn_uuid = str(uuid.uuid4())
    sig = transaction_signature(txn_uuid, card.uuid, amount)

    txn = CardTransaction(
        transaction_uuid=txn_uuid,
        signature_hash=sig,
        card_id=card.id,
        amount=amount,
        balance_before=balance_before,
        balance_after=card.balance,
        status='success',
        merchant_ref=merchant_ref,
        description=description,
        is_suspicious=suspicious,
    )
    db.session.add(txn)

    if suspicious:
        card.fraud_score = min(100, card.fraud_score + 15)
        db.session.add(FraudLog(
            card_id=card.id,
            event_type='suspicious_charge',
            severity='medium',
            details=','.join(reasons),
            fraud_score_delta=15,
        ))
        audit_repo.log_audit('suspicious_activity', card_uuid=card.uuid, details=','.join(reasons))

    audit_repo.log_audit('charge_success', card_uuid=card.uuid, details=f'amount={amount}')
    db.session.commit()

    return {
        'transaction_id': txn_uuid,
        'signature_hash': sig,
        'amount': amount,
        'balance_before': balance_before,
        'balance_after': card.balance,
        'is_suspicious': suspicious,
        'card': _card_public(card),
    }


def freeze_card(card_uuid: str, freeze: bool = True, actor: str = 'api'):
    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    card.is_frozen = freeze
    audit_repo.log_audit('card_frozen' if freeze else 'card_unfrozen', actor=actor, card_uuid=card.uuid)
    db.session.commit()
    return _card_public(card)


def get_balance(card_uuid: str):
    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    return _card_public(card, include_owner=True)


def get_card_full(card_uuid: str):
    """Get card with full PAN for display (fictional sandbox only)."""
    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    enc_key = current_app.config['ENCRYPTION_KEY']
    pan = decrypt_pan(card.pan_encrypted, enc_key)
    cvv = decrypt_cvv(card.cvv_encrypted, enc_key)
    data = _card_public(card, include_owner=True)
    data['card_number'] = pan
    data['card_number_formatted'] = format_pan(pan)
    data['cvv'] = cvv
    return data


def transaction_history(card_uuid: str, limit: int = 50):
    card = card_repo.get_card_by_uuid(card_uuid)
    if not card:
        raise CardServiceError('Card not found', 404)
    txns = card_repo.recent_transactions(card.id, limit)
    return {
        'card': _card_public(card),
        'transactions': [
            {
                'transaction_id': t.transaction_uuid,
                'signature_hash': t.signature_hash,
                'amount': t.amount,
                'balance_before': t.balance_before,
                'balance_after': t.balance_after,
                'status': t.status,
                'merchant_ref': t.merchant_ref,
                'description': t.description,
                'is_suspicious': t.is_suspicious,
                'created_at': t.created_at.isoformat() if t.created_at else None,
            }
            for t in txns
        ],
    }
