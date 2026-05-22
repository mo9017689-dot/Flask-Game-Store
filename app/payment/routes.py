import uuid

from flask import render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_required, current_user

from app.payment import payment_blue_print
from app.payment.forms import (
    CreateCardForm, CheckoutCardForm, WalletCardTopupForm, WalletTopupSimpleForm,
)
from app import db
from app.models import (
    UserVirtualCard, StorePaymentLog, Cart, CartItem, Game,
    Transaction, Key, User,
)
from app.services.card_client import CardServiceClient, CardServiceError as ClientError
from app.utils.money import (
    round_money, purchase_block_reason, purchase_allowed,
    apply_purchase_to_wallets, split_purchase_amount,
)


def _log(action, details=None):
    db.session.add(StorePaymentLog(
        user_id=current_user.id, action=action, details=details
    ))


def _user_cards():
    return UserVirtualCard.query.filter_by(user_id=current_user.id).all()


def _format_pan(pan: str) -> str:
    digits = ''.join(c for c in str(pan) if c.isdigit())
    if len(digits) != 16:
        return pan
    return ' '.join(digits[i:i + 4] for i in range(0, 16, 4))


@payment_blue_print.route('/dashboard')
@login_required
def dashboard():
    client = CardServiceClient()
    cards_data = []
    for link in _user_cards():
        try:
            bal = client.get_balance(link.card_uuid)
            card = bal['card']
            last_four = card.get('last_four') or link.last_four
            masked_pan = card.get('masked_pan') or f'**** **** **** {last_four}'
            cards_data.append({
                **card,
                'nickname': link.nickname,
                'uuid': link.card_uuid,
                'last_four': last_four,
                'masked_pan': masked_pan,
            })
        except ClientError:
            last_four = link.last_four
            cards_data.append({
                'uuid': link.card_uuid,
                'masked_pan': f'**** **** **** {last_four}',
                'tier': link.tier,
                'balance': '?',
                'is_frozen': False,
                'last_four': last_four,
            })
    create_form = CreateCardForm()
    topup_form = WalletTopupSimpleForm()
    topup_form.card_uuid.choices = [
        (c.card_uuid, f'****{c.last_four} ({c.tier})')
        for c in _user_cards()
    ]
    return render_template(
        'payment/dashboard.html',
        cards=cards_data,
        create_form=create_form,
        topup_form=topup_form,
        one_time_card=session.pop('one_time_card', None),
    )


@payment_blue_print.route('/cards/create', methods=['POST'])
@login_required
def create_card():
    form = CreateCardForm()
    if not form.validate_on_submit():
        flash('Invalid form.', 'danger')
        return redirect(url_for('payment.dashboard'))

    client = CardServiceClient()
    try:
        result = client.create_card(
            current_user.id,
            current_user.username,
            form.tier.data,
            current_user.email,
        )
        card = result['card']
        link = UserVirtualCard(
            user_id=current_user.id,
            card_uuid=card['uuid'],
            tier=card['tier'],
            last_four=card['last_four'],
        )
        db.session.add(link)
        _log('virtual_card_created', f"tier={card['tier']} uuid={card['uuid']}")
        db.session.commit()
        pan = card.get('card_number', '')
        session['one_time_card'] = {
            'masked_pan': card.get('masked_pan'),
            'card_number': pan,
            'card_number_formatted': card.get('card_number_formatted') or _format_pan(pan),
            'last_four': card.get('last_four') or (pan[-4:] if len(pan) >= 4 else ''),
            'cvv': card.get('cvv'),
            'exp_month': card.get('exp_month'),
            'exp_year': card.get('exp_year'),
            'tier': card['tier'],
            'requested_by': card.get('requested_by') or current_user.username,
            'requester_email': card.get('requester_email') or current_user.email,
            'external_user_id': card.get('external_user_id') or str(current_user.id),
        }
        flash('Fictional card created! Save your details from the alert on dashboard.', 'success')
    except ClientError as e:
        flash(e.message, 'danger')
    return redirect(url_for('payment.dashboard'))


@payment_blue_print.route('/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    blocked = purchase_block_reason(current_user)
    if blocked:
        flash(blocked, 'warning')
        return redirect(url_for('buyer.browse'))

    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart or not cart.items:
        flash('Cart is empty.', 'info')
        return redirect(url_for('buyer.browse'))

    items = [i for i in cart.items if i.game.status == 'active']
    for item in items:
        blocked = purchase_allowed(current_user, item.game)
        if blocked:
            flash(blocked, 'warning')
            return redirect(url_for('cart.view_cart'))

    total = sum(i.game.price for i in items)
    cards = _user_cards()
    if not cards:
        flash('Issue a virtual card first.', 'warning')
        return redirect(url_for('payment.dashboard'))

    form = CheckoutCardForm()
    form.card_uuid.choices = [(c.card_uuid, f'****{c.last_four} ({c.tier})') for c in cards]

    if form.validate_on_submit():
        client = CardServiceClient()
        try:
            client.validate_card(
                form.card_uuid.data,
                form.last_four.data,
                form.cvv.data,
                form.exp_month.data,
                form.exp_year.data,
            )
            charge = client.charge_card(
                form.card_uuid.data,
                total,
                merchant_ref=f'cart-{current_user.id}',
                description='Game store checkout',
                session_id=session.get('session_id'),
            )
            for item in items:
                _fulfill_purchase(item.game)
            for item in list(cart.items):
                db.session.delete(item)
            _log('checkout_card', f'amount={total} txn={charge.get("transaction_id")}')
            db.session.commit()
            flash(f'Checkout complete! Charged ${total:.2f} (fictional).', 'success')
            if charge.get('is_suspicious'):
                flash('Transaction flagged for review (fraud simulation).', 'warning')
            return redirect(url_for('buyer.library'))
        except ClientError as e:
            flash(e.message, 'danger')

    return render_template('payment/checkout.html', form=form, items=items, total=total)


def _fulfill_purchase(game):
    if purchase_allowed(current_user, game):
        return
    if Key.query.filter_by(user_id=current_user.id, game_id=game.id).first():
        return
    buyer = db.session.get(User, current_user.id)
    seller = db.session.get(User, game.seller_id)
    if not seller:
        return
    price = round_money(game.price)
    if round_money(buyer.wallet_balance) < price:
        return
    amount, commission, _ = apply_purchase_to_wallets(buyer, seller, price)
    txn = Transaction(
        user_id=buyer.id, seller_id=seller.id, game_id=game.id,
        amount=amount, commission_amount=commission,
        type='purchase', status='success',
    )
    db.session.add(txn)
    db.session.flush()
    db.session.add(Key(
        user_id=buyer.id, game_id=game.id,
        license_key=str(uuid.uuid4()), transaction_id=txn.id,
    ))
    game.downloads_count += 1


@payment_blue_print.route('/wallet-topup-card', methods=['GET', 'POST'])
@login_required
def wallet_topup_card():
    return redirect(url_for('payment.dashboard'))


@payment_blue_print.route('/wallet/charge', methods=['POST'])
@login_required
def charge_wallet_from_card():
    """Deduct from virtual card (card service) then add to store wallet."""
    form = WalletTopupSimpleForm()
    form.card_uuid.choices = [(c.card_uuid, c.tier) for c in _user_cards()]

    if not form.validate_on_submit():
        flash('Invalid wallet charge request.', 'danger')
        return redirect(url_for('payment.dashboard'))

    owned = UserVirtualCard.query.filter_by(
        user_id=current_user.id,
        card_uuid=form.card_uuid.data,
    ).first()
    if not owned:
        flash('That card does not belong to your account.', 'danger')
        return redirect(url_for('payment.dashboard'))

    amount = round(float(form.amount.data), 2)
    client = CardServiceClient()
    try:
        charge = client.charge_card(
            form.card_uuid.data,
            amount,
            merchant_ref=f'wallet-topup-{current_user.id}',
            description='Wallet top-up',
            session_id=session.get('session_id'),
        )
        user = db.session.get(User, current_user.id)
        user.wallet_balance = round(float(user.wallet_balance) + amount, 2)
        balance_after = charge.get('balance_after', '?')
        _log('wallet_topup_card', f'amount={amount} card_balance_after={balance_after}')
        db.session.commit()
        flash(
            f'Wallet +${amount:.2f}. Card balance now ${balance_after}.',
            'success',
        )
    except ClientError as e:
        flash(e.message, 'danger')

    return redirect(url_for('payment.dashboard'))


@payment_blue_print.route('/otp/send', methods=['POST'])
@login_required
def otp_send():
    code = '842901'
    session['otp_code'] = code
    session['otp_verified'] = False
    _log('otp_sent', 'simulated')
    db.session.commit()
    return jsonify({'success': True, 'message': f'Simulated OTP sent: {code} (demo only)'})


@payment_blue_print.route('/otp/verify', methods=['POST'])
@login_required
def otp_verify():
    data = request.get_json() or {}
    if data.get('code') == session.get('otp_code'):
        session['otp_verified'] = True
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Invalid OTP'}), 400


@payment_blue_print.route('/qr/simulate', methods=['POST'])
@login_required
def qr_simulate():
    """QR demo: must charge a real virtual card (same rules as wallet top-up)."""
    data = request.get_json() or {}
    card_uuid = data.get('card_uuid')
    amount = round(float(data.get('amount', 0) or 0), 2)

    if not card_uuid or amount <= 0:
        return jsonify({
            'success': False,
            'error': 'Select a card and enter a valid amount.',
        }), 400

    owned = UserVirtualCard.query.filter_by(
        user_id=current_user.id,
        card_uuid=card_uuid,
    ).first()
    if not owned:
        return jsonify({'success': False, 'error': 'Card not found.'}), 404

    client = CardServiceClient()
    try:
        charge = client.charge_card(
            card_uuid,
            amount,
            merchant_ref=f'qr-{current_user.id}',
            description='QR wallet top-up (simulated)',
        )
        user = db.session.get(User, current_user.id)
        user.wallet_balance = round(float(user.wallet_balance) + amount, 2)
        _log('qr_wallet_topup', f'amount={amount}')
        db.session.commit()
        return jsonify({
            'success': True,
            'qr_id': str(uuid.uuid4()),
            'message': (
                f'Charged ${amount:.2f} from card. '
                f'Card balance: ${charge.get("balance_after"):.2f}. '
                f'Wallet: ${user.wallet_balance:.2f}.'
            ),
            'balance_after': charge.get('balance_after'),
            'wallet_balance': user.wallet_balance,
        })
    except ClientError as e:
        return jsonify({'success': False, 'error': e.message}), 400


@payment_blue_print.route('/card/<card_uuid>/reveal', methods=['GET'])
@login_required
def reveal_card(card_uuid):
    """Fetch full card details for display (fictional sandbox only)."""
    link = UserVirtualCard.query.filter_by(user_id=current_user.id, card_uuid=card_uuid).first_or_404()
    client = CardServiceClient()
    try:
        result = client.get_card_full(card_uuid)
        card = result['card']
        return jsonify({
            'success': True,
            'card_number': card.get('card_number_formatted', ''),
            'last_four': card.get('last_four', ''),
            'cvv': card.get('cvv', ''),
            'exp_month': card.get('exp_month', ''),
            'exp_year': card.get('exp_year', ''),
        })
    except ClientError as e:
        return jsonify({'success': False, 'error': e.message}), 400


@payment_blue_print.route('/freeze/<card_uuid>', methods=['POST'])
@login_required
def freeze_own_card(card_uuid):
    link = UserVirtualCard.query.filter_by(user_id=current_user.id, card_uuid=card_uuid).first_or_404()
    client = CardServiceClient()
    freeze = request.form.get('freeze', 'true') == 'true'
    try:
        client.freeze_card(link.card_uuid, freeze=freeze)
        flash('Card status updated.', 'success')
    except ClientError as e:
        flash(e.message, 'danger')
    return redirect(url_for('payment.dashboard'))
