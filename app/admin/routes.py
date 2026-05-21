from app.admin import admin_blue_print

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    abort
)

from flask_login import current_user
from functools import wraps
from datetime import datetime

from app import db
from app.models import (
    User,
    Game,
    Transaction,
    SellerRequest
)


# ─────────────────────────────
# ADMIN REQUIRED DECORATOR
# ─────────────────────────────
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if (
            not current_user.is_authenticated
            or current_user.role != 'admin'
        ):
            abort(403)

        return f(*args, **kwargs)

    return decorated_function


# ─────────────────────────────
# ADMIN DASHBOARD
# ─────────────────────────────
@admin_blue_print.route('/dashboard')
@admin_required
def dashboard():

    total_users = User.query.count()

    total_games = Game.query.count()

    total_transactions = Transaction.query.count()

    pending_requests = SellerRequest.query.filter_by(
        status='pending'
    ).count()

    total_sales = db.session.query(
        db.func.sum(Transaction.amount)
    ).filter(
        Transaction.status == 'success',
        Transaction.type == 'purchase'
    ).scalar() or 0

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        total_games=total_games,
        total_transactions=total_transactions,
        pending_requests=pending_requests,
        total_sales=total_sales
    )


# ─────────────────────────────
# USERS LIST
# ─────────────────────────────
@admin_blue_print.route('/users')
@admin_required
def users():

    users = User.query.all()

    return render_template(
        'admin/users.html',
        users=users
    )


# ─────────────────────────────
# BAN USER
# ─────────────────────────────
@admin_blue_print.route(
    '/users/ban/<int:user_id>',
    methods=['POST']
)
@admin_required
def ban_user(user_id):

    user = User.query.get_or_404(user_id)

    if user.role == 'admin':

        flash(
            'You cannot ban another admin.',
            'danger'
        )

        return redirect(
            url_for('admin.users')
        )

    user.status = 'banned'

    db.session.commit()

    flash(
        'User banned successfully.',
        'success'
    )

    return redirect(
        url_for('admin.users')
    )


# ─────────────────────────────
# UNBAN USER
# ─────────────────────────────
@admin_blue_print.route(
    '/users/unban/<int:user_id>',
    methods=['POST']
)
@admin_required
def unban_user(user_id):

    user = User.query.get_or_404(user_id)

    user.status = 'active'

    db.session.commit()

    flash(
        'User unbanned successfully.',
        'success'
    )

    return redirect(
        url_for('admin.users')
    )


# ─────────────────────────────
# SELLER REQUESTS
# ─────────────────────────────
@admin_blue_print.route('/seller-requests')
@admin_required
def seller_requests():

    requests = SellerRequest.query.filter_by(
        status='pending'
    ).all()

    return render_template(
        'admin/seller_requests.html',
        requests=requests
    )


# ─────────────────────────────
# APPROVE SELLER
# ─────────────────────────────
@admin_blue_print.route(
    '/seller-requests/approve/<int:request_id>',
    methods=['POST']
)
@admin_required
def approve_seller(request_id):

    request_obj = SellerRequest.query.get_or_404(
        request_id
    )

    request_obj.status = 'approved'
    request_obj.reviewed_at = datetime.utcnow()

    user = User.query.get(request_obj.user_id)

    if user:
        user.role = 'seller'

    db.session.commit()

    flash(
        'Seller approved successfully.',
        'success'
    )

    return redirect(
        url_for('admin.seller_requests')
    )


# ─────────────────────────────
# REJECT SELLER
# ─────────────────────────────
@admin_blue_print.route(
    '/seller-requests/reject/<int:request_id>',
    methods=['POST']
)
@admin_required
def reject_seller(request_id):

    request_obj = SellerRequest.query.get_or_404(
        request_id
    )

    request_obj.status = 'rejected'
    request_obj.reviewed_at = datetime.utcnow()

    db.session.commit()

    flash(
        'Seller request rejected.',
        'warning'
    )

    return redirect(
        url_for('admin.seller_requests')
    )


# ─────────────────────────────
# ALL GAMES
# ─────────────────────────────
@admin_blue_print.route('/games')
@admin_required
def games():

    games = Game.query.all()

    return render_template(
        'admin/games.html',
        games=games
    )


# ─────────────────────────────
# REMOVE GAME
# ─────────────────────────────
@admin_blue_print.route(
    '/games/remove/<int:game_id>',
    methods=['POST']
)
@admin_required
def remove_game(game_id):

    game = Game.query.get_or_404(game_id)

    game.status = 'removed'

    db.session.commit()

    flash(
        'Game removed successfully.',
        'success'
    )

    return redirect(
        url_for('admin.games')
    )


# ─────────────────────────────
# ALL TRANSACTIONS
# ─────────────────────────────
@admin_blue_print.route('/transactions')
@admin_required
def transactions():

    transactions = Transaction.query.order_by(
        Transaction.id.desc()
    ).all()

    return render_template(
        'admin/transactions.html',
        transactions=transactions
    )