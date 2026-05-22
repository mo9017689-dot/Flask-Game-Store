import os
from datetime import datetime, timezone

from app import create_app, db, bcrypt

from app.models import (
    User,
    Game,
    SellerRequest,
)


app = create_app()


def _write_placeholder_zip(path):
    """Minimal zip file so downloads work in demo mode."""
    if os.path.exists(path):
        return
    import zipfile
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_STORED) as zf:
        zf.writestr('readme.txt', 'Demo game file for Flask Game Store.')


with app.app_context():

    db.drop_all()
    db.create_all()

    upload_dir = app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)

    password_hash = bcrypt.generate_password_hash(
        "password123"
    ).decode("utf-8")
    mocrow_hash = bcrypt.generate_password_hash(
        "12345678"
    ).decode("utf-8")

    mocrow_user = User(
        username="moCrow",
        email="moCrow@test.com",
        password_hash=mocrow_hash,
        role="admin",
        status="active",
        is_site_owner=True,
        wallet_balance=0.0,
        email_verified=True,
    )

    admin_user = User(
        username="admin",
        email="admin@test.com",
        password_hash=password_hash,
        role="admin",
        status="active",
        wallet_balance=0.0,
        email_verified=True,
    )

    seller_user = User(
        username="seller1",
        email="seller@test.com",
        password_hash=password_hash,
        role="seller",
        status="active",
        wallet_balance=0.0,
        email_verified=True,
    )

    buyer_user = User(
        username="buyer1",
        email="buyer@test.com",
        password_hash=password_hash,
        role="buyer",
        status="active",
        wallet_balance=100.0,
        email_verified=True,
    )

    db.session.add_all([mocrow_user, admin_user, seller_user, buyer_user])
    db.session.commit()

    seller_request = SellerRequest(
        user_id=seller_user.id,
        status="approved",
        reviewed_at=datetime.now(timezone.utc)
    )
    db.session.add(seller_request)

    game_files = ["cyber_racer.zip", "dungeon_escape.zip"]
    for name in game_files:
        _write_placeholder_zip(os.path.join(upload_dir, name))

    game1 = Game(
        seller_id=seller_user.id,
        title="Cyber Racer",
        description="Fast-paced futuristic racing game with amazing graphics and smooth gameplay.",
        category="Racing",
        price=19.99,
        file_path="cyber_racer.zip",
        status="active"
    )

    game2 = Game(
        seller_id=seller_user.id,
        title="Dungeon Escape",
        description="Adventure puzzle dungeon crawler with challenging levels and amazing storyline.",
        category="Adventure",
        price=14.99,
        file_path="dungeon_escape.zip",
        status="active"
    )

    db.session.add_all([game1, game2])
    db.session.commit()

    print("Database seeded successfully!")
    print("Demo Accounts:")
    print("  Owner:  moCrow@test.com / 12345678 (commission wallet)")
    print("  Admin:  admin@test.com / password123")
    print("  Seller: seller@test.com / password123")
    print("  Buyer:  buyer@test.com / password123 (wallet: $100.00)")
