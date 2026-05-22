from app.auth import auth_blue_print
from flask import render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required, current_user
from app import db, bcrypt
from app.models import User
from app.auth.forms import RegistrationForm, LoginForm
from app.services.email_service import EmailService
from datetime import datetime, timedelta

@auth_blue_print.route('/')
def home():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        elif current_user.role == 'seller':
            return redirect(url_for('seller.dashboard'))
        else:
            return redirect(url_for('buyer.browse'))
    return render_template('home.html')

@auth_blue_print.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        existing_user = User.query.filter_by(email=form.email.data).first()
        if existing_user:
            flash('Email already registered. Please login.', 'danger')
            return redirect(url_for('auth.login'))

        hashed_password = bcrypt.generate_password_hash(
            form.password.data
        ).decode('utf-8')

        new_user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed_password
        )
        db.session.add(new_user)
        db.session.commit()
        
        # Send verification email
        EmailService.send_verification_email(new_user)
        
        flash('Registration successful! Check your email to verify your account.', 'success')
        return redirect(url_for('auth.verify_email_sent'))

    return render_template('auth/register.html', form=form)


@auth_blue_print.route('/verify-email-sent')
def verify_email_sent():
    """Page shown after registration, prompting user to check email."""
    return render_template('auth/verify_email_sent.html')


@auth_blue_print.route('/verify-email/<token>')
def verify_email(token):
    """Verify user's email with token."""
    from flask import current_app
    
    user = User.query.filter_by(email_verification_token=token).first()
    
    if not user:
        flash('Invalid or expired verification link.', 'danger')
        return redirect(url_for('auth.login'))
    
    # Check if token has expired
    if user.email_verification_token_created_at:
        expiry_time = user.email_verification_token_created_at + timedelta(
            seconds=current_app.config.get('VERIFICATION_TOKEN_EXPIRY', 24*3600)
        )
        if datetime.utcnow() > expiry_time:
            flash('Email verification link has expired. Please register again.', 'danger')
            return redirect(url_for('auth.login'))
    
    if user.email_verified:
        flash('Email already verified.', 'info')
        return redirect(url_for('auth.login'))
    
    user.email_verified = True
    user.email_verification_token = None
    user.email_verification_token_created_at = None
    db.session.commit()
    
    flash('Email verified successfully! You can now login.', 'success')
    return redirect(url_for('auth.login'))


@auth_blue_print.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = (form.email.data or '').strip().lower()
        user = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if not user or not bcrypt.check_password_hash(user.password_hash, form.password.data):
            flash('Invalid email or password.', 'danger')
            return redirect(url_for('auth.login'))

        if user.status == 'banned':
            flash('Your account has been banned.', 'danger') 
            # improve we can let user make a Unban  request 
            return redirect(url_for('auth.login'))

        login_user(user, remember=form.remember.data)

        flash('Login successful.', 'success')
        if user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        if user.role == 'seller':
            return redirect(url_for('seller.dashboard'))
        return redirect(url_for('buyer.browse'))

    return render_template('auth/login.html', form=form)


@auth_blue_print.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))