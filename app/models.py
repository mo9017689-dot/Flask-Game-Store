from app import db
from flask_login import UserMixin
from datetime import datetime




class User(db.Model,UserMixin):
    __tablename__="users"
    id=db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(100), unique=True, nullable=False)
    email=db.Column(db.String(120), unique=True, nullable=False)
    password_hash=db.Column(db.String(255), nullable=False)
    role=db.Column(db.String(20), nullable=False,default='buyer')
    status=db.Column(db.String(20), nullable=False,default='active')
    is_site_owner=db.Column(db.Boolean, default=False)
    wallet_balance=db.Column(db.Float, nullable=False,default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Email verification
    email_verified=db.Column(db.Boolean, default=False)
    email_verification_token=db.Column(db.String(255), nullable=True)
    email_verification_token_created_at=db.Column(db.DateTime, nullable=True)
    
    # Two-factor auth
    totp_secret=db.Column(db.String(32), nullable=True)
    totp_enabled=db.Column(db.Boolean, default=False)
    totp_backup_codes=db.Column(db.Text, nullable=True)  # Comma-separated codes
    
    # User preferences
    notifications_enabled=db.Column(db.Boolean, default=True)

class Game(db.Model):
    __tablename__="games"
    id=db.Column(db.Integer,primary_key=True)
    title=db.Column(db.String(100), nullable=False)
    description=db.Column(db.Text, nullable=False)
    price=db.Column(db.Float, nullable=False,default=0.0)
    file_path=db.Column(db.String(255), nullable=False)
    seller_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=False)
    category=db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), nullable=False,default='active')

    downloads_count=db.Column(db.Integer , default=0)
    cover_image=db.Column(db.String(255), nullable=True)
    video_path=db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    seller = db.relationship(
    'User',
    backref='games',
    foreign_keys=[seller_id]
)

class GameComment(db.Model):
    __tablename__ = 'game_comments'

    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    game = db.relationship('Game', backref='comments')
    user = db.relationship('User', backref='game_comments')


class Review(db.Model):
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1-5 stars
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    game = db.relationship('Game', backref='reviews')
    user = db.relationship('User', backref='reviews')
    
    __table_args__ = (
        db.UniqueConstraint('game_id', 'user_id', name='unique_game_user_review'),
    )

class Wishlist(db.Model):
    __tablename__ = 'wishlists'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='wishlist_items')
    game = db.relationship('Game', backref='in_wishlists')
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'game_id', name='unique_user_game_wishlist'),
    )

class SellerRequest(db.Model):
    __tablename__ = 'seller_requests'


    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=False)
    status = db.Column(db.String(20), nullable=False,default='pending')
    submitted_at = db.Column(db.DateTime,default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)
    
    user = db.relationship(
    'User',
    backref='seller_request',
    foreign_keys=[user_id]
)


class AdminRequest(db.Model):
    __tablename__ = 'admin_requests'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    rejection_reason = db.Column(db.Text, nullable=True)

    user = db.relationship(
        'User',
        backref='admin_request',
        foreign_keys=[user_id],
    )


class Transaction(db.Model):
    __tablename__ = 'transactions'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=False)
    seller_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=True)
    game_id=db.Column(db.Integer, db.ForeignKey("games.id"),nullable=True)

    amount=db.Column(db.Float, nullable=False)
    commission_amount=db.Column(db.Float, nullable=True)
    type=db.Column(db.String(20), nullable=False)

    status = db.Column(db.String(20), nullable=False,default='success')

    buyer = db.relationship(
        'User',
        foreign_keys=[user_id],
        backref='purchases'
    )
    seller = db.relationship(
        'User',
        foreign_keys=[seller_id],
        backref='sales'
    )
    game = db.relationship('Game', foreign_keys=[game_id])

    timestamp = db.Column(db.DateTime,default=datetime.utcnow)

class Key(db.Model):
    __tablename__ = 'keys'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=False)
    game_id=db.Column(db.Integer, db.ForeignKey("games.id"),nullable=False)

    license_key=db.Column(db.String(36),unique=True, nullable=False)
    transaction_id=db.Column(db.Integer,db.ForeignKey("transactions.id"),nullable=False)
    issued_at=db.Column(db.DateTime,default=datetime.utcnow)

    user = db.relationship('User', backref='license_keys')
    game = db.relationship('Game', backref='license_keys')
    transaction = db.relationship('Transaction', backref='license_key')

class Cart(db.Model):
    __tablename__ = 'carts'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('cart', uselist=False))
    items = db.relationship('CartItem', back_populates='cart', cascade='all, delete-orphan')


class CartItem(db.Model):
    __tablename__ = 'cart_items'

    id = db.Column(db.Integer, primary_key=True)
    cart_id = db.Column(db.Integer, db.ForeignKey('carts.id'), nullable=False, index=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False, index=True)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)

    cart = db.relationship('Cart', back_populates='items')
    game = db.relationship('Game')

    __table_args__ = (
        db.UniqueConstraint('cart_id', 'game_id', name='unique_cart_game'),
    )


class UserVirtualCard(db.Model):
    """Links store user to fictional card UUID on card service."""
    __tablename__ = 'user_virtual_cards'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    card_uuid = db.Column(db.String(36), unique=True, nullable=False, index=True)
    tier = db.Column(db.String(20), nullable=False)
    last_four = db.Column(db.String(4), nullable=False)
    nickname = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='virtual_cards')


class StorePaymentLog(db.Model):
    __tablename__ = 'store_payment_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class WalletTopup (db.Model):
    __tablename__ = 'wallet_topups'

    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey("users.id"),nullable=False)
    amount=db.Column(db.Float,nullable=False)

    fake_card_last4=db.Column(db.String(4),nullable=False)
    timestamp=db.Column(db.DateTime,default=datetime.utcnow)


class RefundRequest(db.Model):
    __tablename__ = 'refund_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='pending', index=True)  # pending, approved, rejected, completed
    admin_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    transaction = db.relationship('Transaction', backref='refund_request')
    user = db.relationship('User', backref='refund_requests')


class FileDownload(db.Model):
    __tablename__ = 'file_downloads'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=False)
    license_key_id = db.Column(db.Integer, db.ForeignKey('keys.id'), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    downloaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='downloads')
    game = db.relationship('Game', backref='downloads')
    license_key = db.relationship('Key', backref='downloads')


class FlaggedContent(db.Model):
    __tablename__ = 'flagged_content'
    
    id = db.Column(db.Integer, primary_key=True)
    game_id = db.Column(db.Integer, db.ForeignKey('games.id'), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    reported_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    reason = db.Column(db.String(100), nullable=False)  # inappropriate, spam, abuse, copyright, other
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='open')  # open, investigating, resolved, dismissed
    admin_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    resolved_at = db.Column(db.DateTime, nullable=True)
    
    game = db.relationship('Game', foreign_keys=[game_id])
    flagged_user = db.relationship('User', foreign_keys=[user_id])
    reporter = db.relationship('User', foreign_keys=[reported_by])


from app import login_manager
@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))