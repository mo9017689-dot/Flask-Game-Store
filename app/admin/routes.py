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
    SellerRequest,
    AdminRequest,
    RefundRequest,
)
from app.admin.forms import AdminApplicationForm
from app.utils.money import round_money, reverse_purchase_refund, get_site_owner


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

    pending_seller_requests = SellerRequest.query.filter_by(
        status='pending'
    ).count()
    pending_admin_requests = AdminRequest.query.filter_by(
        status='pending'
    ).count()
    pending_requests = pending_seller_requests + pending_admin_requests

    total_sales = db.session.query(
        db.func.sum(Transaction.amount)
    ).filter(
        Transaction.status == 'success',
        Transaction.type == 'purchase'
    ).scalar() or 0

    site_owner = get_site_owner()
    owner_wallet = round_money(site_owner.wallet_balance) if site_owner else 0.0
    total_commission = round_money(
        db.session.query(db.func.sum(Transaction.commission_amount)).filter(
            Transaction.status == 'success',
            Transaction.type == 'purchase',
        ).scalar() or 0
    )

    return render_template(
        'admin/dashboard.html',
        total_users=total_users,
        total_games=total_games,
        total_transactions=total_transactions,
        pending_requests=pending_requests,
        pending_seller_requests=pending_seller_requests,
        pending_admin_requests=pending_admin_requests,
        total_sales=round_money(total_sales),
        site_owner=site_owner,
        owner_wallet=owner_wallet,
        total_commission=total_commission,
    )


# ─────────────────────────────
# APPLY TO BECOME ADMIN
# ─────────────────────────────
@admin_blue_print.route('/apply', methods=['GET', 'POST'])
def apply_admin():
    if not current_user.is_authenticated:
        return redirect(url_for('auth.login'))

    if current_user.role == 'admin':
        flash('You already have admin access.', 'info')
        return redirect(url_for('admin.dashboard'))

    existing_request = AdminRequest.query.filter(
        AdminRequest.user_id == current_user.id,
        AdminRequest.status.in_(['pending', 'approved']),
    ).first()

    if existing_request:
        if existing_request.status == 'pending':
            flash('You already have a pending admin request.', 'warning')
        else:
            flash('Your admin request is already approved.', 'info')
        return redirect(url_for('buyer.browse'))

    form = AdminApplicationForm()

    if form.validate_on_submit():
        request_obj = AdminRequest(
            user_id=current_user.id,
            status='pending',
        )
        db.session.add(request_obj)
        db.session.commit()

        flash(
            'Admin request submitted. You cannot buy games until it is approved or rejected.',
            'success',
        )
        return redirect(url_for('buyer.browse'))

    return render_template('admin/apply.html', form=form)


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
# ADMIN REQUESTS
# ─────────────────────────────
@admin_blue_print.route('/admin-requests')
@admin_required
def admin_requests():
    requests = AdminRequest.query.filter_by(status='pending').all()

    return render_template(
        'admin/admin_requests.html',
        requests=requests,
    )


@admin_blue_print.route(
    '/admin-requests/approve/<int:request_id>',
    methods=['POST'],
)
@admin_required
def approve_admin(request_id):
    request_obj = AdminRequest.query.get_or_404(request_id)

    request_obj.status = 'approved'
    request_obj.reviewed_at = datetime.utcnow()

    user = User.query.get(request_obj.user_id)
    if user:
        user.role = 'admin'

    db.session.commit()

    flash('Admin access granted successfully.', 'success')
    return redirect(url_for('admin.admin_requests'))


@admin_blue_print.route(
    '/admin-requests/reject/<int:request_id>',
    methods=['POST'],
)
@admin_required
def reject_admin(request_id):
    request_obj = AdminRequest.query.get_or_404(request_id)

    request_obj.status = 'rejected'
    request_obj.reviewed_at = datetime.utcnow()

    db.session.commit()

    flash('Admin request rejected.', 'warning')
    return redirect(url_for('admin.admin_requests'))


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


# ─────────────────────────────
# REFUND REQUESTS
# ─────────────────────────────
@admin_blue_print.route('/refunds')
@admin_required
def refund_requests():
    requests = RefundRequest.query.filter_by(
        status='pending'
    ).order_by(RefundRequest.created_at.desc()).all()

    return render_template(
        'admin/refunds.html',
        requests=requests,
    )


@admin_blue_print.route(
    '/refunds/approve/<int:refund_id>',
    methods=['POST'],
)
@admin_required
def approve_refund(refund_id):
    refund = RefundRequest.query.get_or_404(refund_id)
    if refund.status != 'pending':
        flash('Refund already processed.', 'warning')
        return redirect(url_for('admin.refund_requests'))

    txn = refund.transaction
    reverse_purchase_refund(txn, db)

    refund.status = 'completed'
    refund.reviewed_at = datetime.utcnow()
    refund.completed_at = datetime.utcnow()
    db.session.commit()

    flash(
        f'Refund approved. ${round_money(txn.amount):.2f} returned to buyer wallet.',
        'success',
    )
    return redirect(url_for('admin.refund_requests'))


@admin_blue_print.route(
    '/refunds/reject/<int:refund_id>',
    methods=['POST'],
)
@admin_required
def reject_refund(refund_id):
    refund = RefundRequest.query.get_or_404(refund_id)
    if refund.status != 'pending':
        flash('Refund already processed.', 'warning')
        return redirect(url_for('admin.refund_requests'))

    refund.status = 'rejected'
    refund.reviewed_at = datetime.utcnow()
    db.session.commit()

    flash(
        'Refund rejected. Buyer keeps the game and can purchase again.',
        'info',
    )
    return redirect(url_for('admin.refund_requests'))