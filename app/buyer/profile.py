from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from app.buyer import buyer_blue_print
from app import db, bcrypt
from app.models import User, Transaction, RefundRequest
from app.utils.money import round_money, purchase_block_reason
from app.buyer.forms import PurchaseForm
from datetime import datetime, timedelta
import secrets


@buyer_blue_print.route('/profile')
@login_required
def profile():
    """Display user profile with purchase history."""
    user = current_user
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.timestamp.desc()).limit(20).all()
    
    # Get refund requests
    refund_requests = RefundRequest.query.filter_by(user_id=user.id).order_by(RefundRequest.created_at.desc()).all()
    
    stats = {
        'total_purchases': Transaction.query.filter_by(user_id=user.id, type='purchase').count(),
        'total_spent': round_money(
            sum(t.amount for t in Transaction.query.filter_by(user_id=user.id, type='purchase').all() or [])
        ),
        'total_downloads': sum(1 for t in transactions if t.type == 'purchase'),
    }
    
    return render_template(
        'buyer/profile.html',
        user=user,
        transactions=transactions,
        refund_requests=refund_requests,
        stats=stats
    )


@buyer_blue_print.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """User settings and account management."""
    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'change-email':
            new_email = request.form.get('email')
            if new_email and new_email != current_user.email:
                if User.query.filter_by(email=new_email).first():
                    flash('Email already in use.', 'danger')
                else:
                    current_user.email = new_email
                    current_user.email_verified = False  # Require re-verification
                    token = secrets.token_urlsafe(32)
                    current_user.email_verification_token = token
                    db.session.commit()
                    flash('Email updated. Check your inbox for verification link.', 'success')
        
        elif action == 'change-password':
            old_password = request.form.get('old_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            if not bcrypt.check_password_hash(current_user.password_hash, old_password):
                flash('Incorrect password.', 'danger')
            elif new_password != confirm_password:
                flash('Passwords do not match.', 'danger')
            elif len(new_password) < 8:
                flash('Password must be at least 8 characters.', 'danger')
            else:
                current_user.password_hash = bcrypt.generate_password_hash(new_password).decode('utf-8')
                db.session.commit()
                flash('Password changed successfully.', 'success')
        
        elif action == 'toggle-notifications':
            current_user.notifications_enabled = not current_user.notifications_enabled
            db.session.commit()
            status = 'enabled' if current_user.notifications_enabled else 'disabled'
            flash(f'Notifications {status}.', 'success')
        
        return redirect(url_for('buyer.settings'))
    
    return render_template('buyer/settings.html', user=current_user)


@buyer_blue_print.route('/purchase-history')
@login_required
def purchase_history():
    """Detailed purchase history with refund option."""
    page = request.args.get('page', 1, type=int)
    
    purchases = Transaction.query.filter_by(
        user_id=current_user.id, 
        type='purchase'
    ).order_by(Transaction.timestamp.desc()).paginate(page=page, per_page=20)
    
    return render_template(
        'buyer/purchase_history.html',
        purchases=purchases
    )


@buyer_blue_print.route('/refund/<int:transaction_id>', methods=['POST'])
@login_required
def request_refund(transaction_id):
    """Request refund for a purchase."""
    transaction = Transaction.query.get_or_404(transaction_id)
    
    if transaction.user_id != current_user.id:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('buyer.profile'))
    
    # Check if refund window is still open (30 days)
    refund_window = transaction.timestamp + timedelta(days=30)
    if datetime.utcnow() > refund_window:
        flash('Refund period expired (30 days).', 'danger')
        return redirect(url_for('buyer.purchase_history'))
    
    # Check if already refunded
    existing = RefundRequest.query.filter_by(transaction_id=transaction_id).first()
    if existing:
        flash('Refund already requested for this purchase.', 'warning')
        return redirect(url_for('buyer.purchase_history'))
    
    reason = request.form.get('reason', '')
    if not reason:
        flash('Please provide a reason.', 'danger')
        return redirect(url_for('buyer.purchase_history'))
    
    blocked = purchase_block_reason(current_user)
    if blocked:
        flash(blocked, 'warning')
        return redirect(url_for('buyer.purchase_history'))

    refund = RefundRequest(
        transaction_id=transaction_id,
        user_id=current_user.id,
        reason=reason
    )
    db.session.add(refund)
    db.session.commit()
    
    flash(
        'Refund request submitted. You cannot buy other games until admin approves or rejects it.',
        'success',
    )
    return redirect(url_for('buyer.purchase_history'))
