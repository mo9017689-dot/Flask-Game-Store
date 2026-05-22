from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.cart import cart_blue_print
from app import db
from app.models import Cart, CartItem, Game, StorePaymentLog
from app.utils.money import round_money, purchase_allowed


def _get_or_create_cart():
    cart = Cart.query.filter_by(user_id=current_user.id).first()
    if not cart:
        cart = Cart(user_id=current_user.id)
        db.session.add(cart)
        db.session.commit()
    return cart


@cart_blue_print.route('/')
@login_required
def view_cart():
    cart = _get_or_create_cart()
    total = round_money(
        sum(item.game.price for item in cart.items if item.game.status == 'active')
    )
    return render_template('cart/view.html', cart=cart, total=total)


@cart_blue_print.route('/add/<int:game_id>', methods=['POST'])
@login_required
def add_to_cart(game_id):
    game = Game.query.get_or_404(game_id)
    blocked = purchase_allowed(current_user, game)
    if blocked:
        flash(blocked, 'warning')
        return redirect(request.referrer or url_for('buyer.browse'))

    cart = _get_or_create_cart()
    existing = CartItem.query.filter_by(cart_id=cart.id, game_id=game.id).first()
    if not existing:
        db.session.add(CartItem(cart_id=cart.id, game_id=game.id))
        db.session.add(StorePaymentLog(
            user_id=current_user.id, action='cart_add', details=game.title
        ))
        db.session.commit()
        flash(f'"{game.title}" added to cart.', 'success')
    else:
        flash('Already in cart.', 'info')
    return redirect(request.referrer or url_for('buyer.browse'))


@cart_blue_print.route('/remove/<int:item_id>', methods=['POST'])
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.get_or_404(item_id)
    cart = _get_or_create_cart()
    if item.cart_id != cart.id:
        flash('Invalid cart item.', 'danger')
        return redirect(url_for('cart.view_cart'))
    db.session.delete(item)
    db.session.commit()
    flash('Item removed.', 'info')
    return redirect(url_for('cart.view_cart'))
