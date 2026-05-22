import os

from flask import Flask, redirect, url_for, request
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, current_user
from flask_bcrypt import Bcrypt
from flask_wtf.csrf import CSRFProtect
from app.config import Config

db=SQLAlchemy()
login_manager=LoginManager()
bcrypt=Bcrypt()
csrf=CSRFProtect()

def create_app():
    
    app=Flask(__name__)
    app.config.from_object(Config)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['COVER_UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['VIDEO_UPLOAD_FOLDER'], exist_ok=True)
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    login_manager.login_view='auth.login'
    login_manager.login_message_category='info'

    # Root route redirect to home
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'seller':
                return redirect(url_for('seller.dashboard'))
            else:
                return redirect(url_for('buyer.browse'))
        return redirect(url_for('auth.home'))

    from app.auth import auth_blue_print
    from app.seller import seller_blue_print
    from app.admin import admin_blue_print
    from app.buyer import buyer_blue_print
    from app.cart import cart_blue_print
    from app.payment import payment_blue_print

    app.register_blueprint(auth_blue_print)
    app.register_blueprint(buyer_blue_print)
    app.register_blueprint(seller_blue_print)
    app.register_blueprint(admin_blue_print)
    app.register_blueprint(cart_blue_print)
    app.register_blueprint(payment_blue_print)

    from app.db_upgrade import ensure_schema, ensure_store_schema
    with app.app_context():
        ensure_schema(db)
        ensure_store_schema(db)

    from app.utils.money import round_money

    @app.template_filter('money')
    def money_format(value):
        return f'{round_money(value):.2f}'

    @app.context_processor
    def inject_layout():
        endpoint = request.endpoint or ''
        role = None
        if current_user.is_authenticated:
            role = current_user.role

        if endpoint.startswith('admin.'):
            if endpoint == 'admin.apply_admin':
                theme = 'theme-buyer'
                site_panel = None
            else:
                theme = 'theme-admin'
                site_panel = 'Admin Panel'
        elif endpoint.startswith('seller.'):
            if endpoint == 'seller.apply':
                theme = 'theme-buyer'
                site_panel = None
            else:
                theme = 'theme-seller'
                site_panel = 'Seller Hub'
        elif endpoint.startswith('buyer.'):
            theme = 'theme-buyer'
            site_panel = None
        elif endpoint.startswith('auth.'):
            theme = 'theme-auth'
            site_panel = None
        else:
            theme = 'theme-auth'
            site_panel = None

        if role == 'admin' and endpoint.startswith('admin.'):
            site_panel = 'Admin Panel'
        elif role == 'seller' and endpoint.startswith('seller.') and endpoint != 'seller.apply':
            site_panel = 'Seller Hub'

        from app.utils.money import purchase_block_reason
        buy_blocked = None
        if current_user.is_authenticated:
            buy_blocked = purchase_block_reason(current_user)

        return {
            'site_theme': theme,
            'site_panel': site_panel,
            'purchase_blocked_message': buy_blocked,
        }

    return app

