"""Money rounding and purchase eligibility helpers."""
from flask import current_app


def round_money(value):
    """Round to 2 decimal places for all wallet amounts."""
    return round(float(value or 0), 2)


def get_site_owner():
    """Platform owner wallet receives commission (moCrow)."""
    from app import db
    from app.models import User

    email = current_app.config.get('SITE_OWNER_EMAIL', 'moCrow@test.com').lower()
    return User.query.filter(
        db.func.lower(User.email) == email
    ).first()


def purchase_block_reason(user):
    """
    Return a flash-friendly reason if user cannot buy, else None.
    Blocks: non-buyer role, pending seller/admin application, pending refund review.
    """
    from app.models import SellerRequest, AdminRequest, RefundRequest

    if user.role != 'buyer':
        return (
            'Only buyer accounts can purchase games. '
            'Sellers and admins cannot buy from the store.'
        )

    if SellerRequest.query.filter_by(user_id=user.id, status='pending').first():
        return (
            'You cannot buy games while your seller application is pending. '
            'Wait for admin approval or rejection.'
        )
    if AdminRequest.query.filter_by(user_id=user.id, status='pending').first():
        return (
            'You cannot buy games while your admin application is pending. '
            'Wait for admin approval or rejection.'
        )
    if RefundRequest.query.filter_by(user_id=user.id, status='pending').first():
        return (
            'You cannot buy games while a refund request is under review. '
            'If admin rejects the refund, you can buy again.'
        )
    return None


def purchase_allowed(user, game):
    """
    Return a flash-friendly reason if this user cannot buy this game, else None.
    """
    blocked = purchase_block_reason(user)
    if blocked:
        return blocked

    if game.seller_id == user.id:
        return 'You cannot buy your own game.'

    if game.status != 'active':
        return 'Game is not available.'

    return None


def seller_net_from_transaction(transaction):
    """Amount credited to seller after platform commission."""
    amount = round_money(transaction.amount)
    commission = round_money(transaction.commission_amount or 0)
    return round_money(amount - commission)


def split_purchase_amount(price):
    """10% platform commission; seller receives the rest."""
    amount = round_money(price)
    rate = current_app.config.get('PLATFORM_COMMISSION', 0.10)
    commission = round_money(amount * rate)
    seller_income = round_money(amount - commission)
    return amount, commission, seller_income


def apply_purchase_to_wallets(buyer, seller, price):
    """
    Deduct buyer, pay seller net share, credit site owner commission.
    Returns (amount, commission, seller_income).
    """
    if buyer.id == seller.id:
        raise ValueError('Cannot purchase your own game.')

    if buyer.role != 'buyer':
        raise ValueError('Only buyer accounts can purchase games.')

    amount, commission, seller_income = split_purchase_amount(price)
    owner = get_site_owner()

    buyer.wallet_balance = round_money(buyer.wallet_balance - amount)
    seller.wallet_balance = round_money(seller.wallet_balance + seller_income)
    if owner:
        owner.wallet_balance = round_money(owner.wallet_balance + commission)

    return amount, commission, seller_income


def reverse_purchase_refund(transaction, db_session):
    """Refund buyer; claw back seller share and platform commission."""
    from app.models import Key

    buyer = transaction.buyer
    seller = transaction.seller
    amount = round_money(transaction.amount)
    commission = round_money(transaction.commission_amount or 0)
    seller_part = round_money(amount - commission)
    owner = get_site_owner()

    if buyer:
        buyer.wallet_balance = round_money(buyer.wallet_balance + amount)
    if seller:
        seller.wallet_balance = round_money(max(0, seller.wallet_balance - seller_part))
    if owner:
        owner.wallet_balance = round_money(max(0, owner.wallet_balance - commission))

    key = Key.query.filter_by(
        user_id=transaction.user_id,
        game_id=transaction.game_id,
    ).first()
    if key:
        db_session.delete(key)

    transaction.status = 'refunded'
