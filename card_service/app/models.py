import uuid
from datetime import datetime

from app.extensions import db


class CardOwner(db.Model):
    """Fictional cardholder linked to store user id."""
    __tablename__ = 'card_owners'

    id = db.Column(db.Integer, primary_key=True)
    external_user_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    email_verified = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    cards = db.relationship('VirtualCard', back_populates='owner', lazy='dynamic')


class VirtualCard(db.Model):
    __tablename__ = 'cards'

    id = db.Column(db.Integer, primary_key=True)
    uuid = db.Column(db.String(36), unique=True, nullable=False, default=lambda: str(uuid.uuid4()), index=True)
    card_number_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    pan_encrypted = db.Column(db.Text, nullable=True)
    last_four = db.Column(db.String(4), nullable=False, index=True)
    cvv_encrypted = db.Column(db.Text, nullable=False)
    exp_month = db.Column(db.Integer, nullable=False)
    exp_year = db.Column(db.Integer, nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('card_owners.id'), nullable=False, index=True)
    tier = db.Column(db.String(20), nullable=False, index=True)
    balance = db.Column(db.Float, nullable=False, default=0.0)
    initial_balance = db.Column(db.Float, nullable=False, default=0.0)
    is_frozen = db.Column(db.Boolean, default=False, index=True)
    failed_attempts = db.Column(db.Integer, default=0)
    fraud_score = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    owner = db.relationship('CardOwner', back_populates='cards')
    transactions = db.relationship('CardTransaction', back_populates='card', lazy='dynamic')


class CardTransaction(db.Model):
    __tablename__ = 'transactions'

    id = db.Column(db.Integer, primary_key=True)
    transaction_uuid = db.Column(db.String(36), unique=True, nullable=False, index=True)
    signature_hash = db.Column(db.String(64), nullable=False, index=True)
    card_id = db.Column(db.Integer, db.ForeignKey('cards.id'), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    balance_before = db.Column(db.Float, nullable=False)
    balance_after = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, index=True)
    merchant_ref = db.Column(db.String(120), nullable=True)
    description = db.Column(db.String(255), nullable=True)
    is_suspicious = db.Column(db.Boolean, default=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    card = db.relationship('VirtualCard', back_populates='transactions')


class FraudLog(db.Model):
    __tablename__ = 'fraud_logs'

    id = db.Column(db.Integer, primary_key=True)
    card_id = db.Column(db.Integer, db.ForeignKey('cards.id'), nullable=True, index=True)
    event_type = db.Column(db.String(50), nullable=False, index=True)
    severity = db.Column(db.String(20), nullable=False, default='medium')
    details = db.Column(db.Text, nullable=False)
    fraud_score_delta = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class ApiLog(db.Model):
    __tablename__ = 'api_logs'

    id = db.Column(db.Integer, primary_key=True)
    endpoint = db.Column(db.String(120), nullable=False, index=True)
    method = db.Column(db.String(10), nullable=False)
    client_ip = db.Column(db.String(45), nullable=True)
    status_code = db.Column(db.Integer, nullable=False)
    success = db.Column(db.Boolean, default=True, index=True)
    message = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    actor = db.Column(db.String(80), nullable=False, default='system')
    card_uuid = db.Column(db.String(36), nullable=True, index=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class UserSession(db.Model):
    """Optional session tracking for anti-fraud."""
    __tablename__ = 'sessions'

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    external_user_id = db.Column(db.String(64), nullable=True, index=True)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
