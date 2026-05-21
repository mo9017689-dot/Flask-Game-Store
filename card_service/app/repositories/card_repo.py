from app.extensions import db
from app.models import VirtualCard, CardOwner, CardTransaction, FraudLog


def get_owner_by_external_id(external_user_id: str):
    return CardOwner.query.filter_by(external_user_id=str(external_user_id)).first()


def get_card_by_uuid(card_uuid: str):
    return VirtualCard.query.filter_by(uuid=card_uuid).first()


def get_card_by_hash(card_number_hash: str):
    return VirtualCard.query.filter_by(card_number_hash=card_number_hash).first()


def recent_transactions(card_id: int, limit: int = 20):
    return (
        CardTransaction.query.filter_by(card_id=card_id)
        .order_by(CardTransaction.created_at.desc())
        .limit(limit)
        .all()
    )


def recent_charges_in_window(card_id: int, since):
    return CardTransaction.query.filter(
        CardTransaction.card_id == card_id,
        CardTransaction.status == 'success',
        CardTransaction.created_at >= since,
    ).count()
