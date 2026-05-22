from app.buyer import buyer_blue_print

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    send_file,
    send_from_directory,
    abort,
    current_app,
    request
)

from flask_login import login_required, current_user

from app import db
from app.models import User, Game, Transaction, Key, WalletTopup, Review, Wishlist, GameComment
from app.buyer.forms import TopupForm, PurchaseForm
from app.utils.money import round_money, purchase_allowed, apply_purchase_to_wallets
import uuid
import os


@buyer_blue_print.route('/browse')
def browse():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    category = request.args.get('category', '', type=str)
    sort = request.args.get('sort', 'newest', type=str)
    price_min = request.args.get('price_min', '', type=str)
    price_max = request.args.get('price_max', '', type=str)
    
    query = Game.query.filter_by(status='active')
    
    if search:
        term = f'%{search}%'
        query = query.filter(
            db.or_(
                Game.title.like(term),
                Game.description.like(term)
            )
        )
    
    if category:
        query = query.filter_by(category=category)
    
    if price_min:
        try:
            query = query.filter(Game.price >= float(price_min))
        except ValueError:
            pass
    
    if price_max:
        try:
            query = query.filter(Game.price <= float(price_max))
        except ValueError:
            pass
    
    # Sorting
    if sort == 'price_low':
        query = query.order_by(Game.price.asc())
    elif sort == 'price_high':
        query = query.order_by(Game.price.desc())
    elif sort == 'popular':
        query = query.order_by(Game.downloads_count.desc())
    else:  # newest
        query = query.order_by(Game.created_at.desc())
    
    pagination = query.paginate(
        page=page,
        per_page=current_app.config.get('ITEMS_PER_PAGE', 12)
    )
    
    games = pagination.items
    categories = db.session.query(db.distinct(Game.category)).filter_by(status='active').all()
    categories = [c[0] for c in categories]
    
    return render_template(
        'buyer/browse.html',
        games=games,
        pagination=pagination,
        search=search,
        category=category,
        sort=sort,
        price_min=price_min,
        price_max=price_max,
        categories=categories
    )


@buyer_blue_print.route('/game/<int:game_id>')
def game_detail(game_id):
    game = Game.query.get_or_404(game_id)

    owned = None
    reviews = []
    in_wishlist = False
    
    if current_user.is_authenticated:
        owned = Key.query.filter_by(
            user_id=current_user.id,
            game_id=game.id
        ).first()
        
        reviews = Review.query.filter_by(game_id=game.id).all()
        
        in_wishlist = Wishlist.query.filter_by(
            user_id=current_user.id,
            game_id=game.id
        ).first() is not None
    else:
        reviews = Review.query.filter_by(game_id=game.id).all()

    comments = GameComment.query.filter_by(game_id=game.id).order_by(
        GameComment.created_at.desc()
    ).all()
    
    avg_rating = None
    if reviews:
        avg_rating = sum(r.rating for r in reviews) / len(reviews)

    can_purchase = False
    purchase_message = None
    if current_user.is_authenticated and not owned:
        purchase_message = purchase_allowed(current_user, game)
        can_purchase = purchase_message is None

    return render_template(
        'buyer/game_detail.html',
        game=game,
        owned=owned,
        can_purchase=can_purchase,
        purchase_message=purchase_message,
        reviews=reviews,
        comments=comments,
        avg_rating=avg_rating,
        in_wishlist=in_wishlist
    )


@buyer_blue_print.route('/media/cover/<path:filename>')
def serve_cover(filename):
    return send_from_directory(
        current_app.config['COVER_UPLOAD_FOLDER'],
        filename
    )


@buyer_blue_print.route('/media/video/<path:filename>')
def serve_video(filename):
    return send_from_directory(
        current_app.config['VIDEO_UPLOAD_FOLDER'],
        filename
    )


@buyer_blue_print.route('/game/<int:game_id>/comment', methods=['POST'])
@login_required
def add_comment(game_id):
    game = Game.query.get_or_404(game_id)

    if current_user.role != 'buyer':
        flash('Only buyers can post comments.', 'warning')
        return redirect(url_for('buyer.game_detail', game_id=game_id))

    body = (request.form.get('body') or '').strip()
    if not body or len(body) < 2:
        flash('Comment must be at least 2 characters.', 'danger')
        return redirect(url_for('buyer.game_detail', game_id=game_id))

    if len(body) > 1000:
        flash('Comment is too long (max 1000 characters).', 'danger')
        return redirect(url_for('buyer.game_detail', game_id=game_id))

    comment = GameComment(
        user_id=current_user.id,
        game_id=game_id,
        body=body
    )
    db.session.add(comment)
    db.session.commit()
    flash('Comment posted!', 'success')
    return redirect(url_for('buyer.game_detail', game_id=game_id))


@buyer_blue_print.route('/wishlist', methods=['GET', 'POST'])
@login_required
def wishlist():
    if request.method == 'POST':
        game_id = request.form.get('game_id', type=int)
        action = request.form.get('action')
        
        game = Game.query.get_or_404(game_id)
        existing = Wishlist.query.filter_by(
            user_id=current_user.id,
            game_id=game_id
        ).first()
        
        if action == 'add':
            if not existing:
                wishlist_item = Wishlist(user_id=current_user.id, game_id=game_id)
                db.session.add(wishlist_item)
                db.session.commit()
                flash(f"'{game.title}' added to wishlist!", "success")
            else:
                flash("Already in wishlist.", "info")
        elif action == 'remove':
            if existing:
                db.session.delete(existing)
                db.session.commit()
                flash(f"'{game.title}' removed from wishlist.", "success")
        
        return redirect(url_for('buyer.game_detail', game_id=game_id))
    
    wishlist_items = Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('buyer/wishlist.html', wishlist_items=wishlist_items)


@buyer_blue_print.route('/wallet', methods=['GET', 'POST'])
@login_required
def wallet():
    flash(
        'Wallet top-up must use your virtual card on the Cards page '
        '(money is deducted from the card balance).',
        'info',
    )
    return redirect(url_for('payment.dashboard'))


@buyer_blue_print.route("/buy/<int:game_id>", methods=["POST"])
@login_required
def buy_game(game_id):

    game = Game.query.get_or_404(game_id)

    existing_key = Key.query.filter_by(
        user_id=current_user.id,
        game_id=game.id
    ).first()

    if existing_key:
        flash("You already own this game.", "info")
        return redirect(url_for("buyer.library"))

    blocked = purchase_allowed(current_user, game)
    if blocked:
        flash(blocked, "warning")
        return redirect(url_for("buyer.browse"))

    price = round_money(game.price)
    if round_money(current_user.wallet_balance) < price:
        flash("Insufficient wallet balance.", "danger")
        return redirect(url_for("buyer.wallet"))

    try:
        buyer = db.session.get(User, current_user.id)
        seller = db.session.get(User, game.seller_id)

        if not seller:
            flash("Seller not found.", "danger")
            return redirect(url_for("buyer.browse"))

        amount, commission, seller_income = apply_purchase_to_wallets(
            buyer, seller, price
        )

        transaction = Transaction(
            user_id=buyer.id,
            seller_id=seller.id,
            game_id=game.id,
            amount=amount,
            commission_amount=commission,
            type="purchase",
            status="success"
        )

        db.session.add(transaction)
        db.session.flush()

        license_key = str(uuid.uuid4())

        key = Key(
            user_id=buyer.id,
            game_id=game.id,
            license_key=license_key,
            transaction_id=transaction.id
        )

        db.session.add(key)

        game.downloads_count += 1

        db.session.commit()

        flash("Purchase successful! Game added to your library.", "success")
        return redirect(url_for("buyer.library"))

    except Exception as e:
        db.session.rollback()
        flash("Something went wrong. Please try again.", "danger")
        return redirect(url_for("buyer.browse"))


@buyer_blue_print.route('/library')
@login_required
def library():

    keys = Key.query.filter_by(user_id=current_user.id).all()
    return render_template('buyer/library.html', keys=keys)


@buyer_blue_print.route('/download/<int:game_id>')
@login_required
def download(game_id):

    game = Game.query.get_or_404(game_id)

    owned = Key.query.filter_by(
        user_id=current_user.id,
        game_id=game.id
    ).first()

    if not owned:
        abort(403)

    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], game.file_path)
    
    if not os.path.exists(file_path):
        flash("File not found on server.", "danger")
        return redirect(url_for("buyer.library"))

    # Record download
    from app.services.download_service import DownloadService
    DownloadService.record_download(
        user_id=current_user.id,
        game_id=game_id,
        license_key_id=owned.id,
        ip_address=request.remote_addr,
        user_agent=request.user_agent.string
    )

    ext = os.path.splitext(game.file_path)[1] or '.zip'
    return send_file(
        file_path,
        as_attachment=True,
        download_name=f"{game.title}{ext}"
    )


@buyer_blue_print.route('/history')
@login_required
def history():

    transactions = Transaction.query.filter_by(
        user_id=current_user.id,
        type="purchase"
    ).order_by(Transaction.timestamp.desc()).all()

    return render_template('buyer/history.html', transactions=transactions)


@buyer_blue_print.route('/review/<int:game_id>', methods=['POST'])
@login_required
def add_review(game_id):
    game = Game.query.get_or_404(game_id)
    
    owned = Key.query.filter_by(
        user_id=current_user.id,
        game_id=game_id
    ).first()
    
    if not owned:
        flash("You must own this game to review it.", "danger")
        return redirect(url_for("buyer.game_detail", game_id=game_id))
    
    existing_review = Review.query.filter_by(
        user_id=current_user.id,
        game_id=game_id
    ).first()
    
    rating = request.form.get('rating', type=int)
    comment = (request.form.get('comment', '') or '').strip()
    
    if not rating or rating < 1 or rating > 5:
        flash("Invalid rating. Please select 1-5 stars.", "danger")
        return redirect(url_for("buyer.game_detail", game_id=game_id))
    
    # Validate comment length
    if comment and len(comment) > 2000:
        flash("Review comment is too long (maximum 2000 characters).", "danger")
        return redirect(url_for("buyer.game_detail", game_id=game_id))
    
    try:
        if existing_review:
            existing_review.rating = rating
            existing_review.comment = comment
        else:
            review = Review(
                user_id=current_user.id,
                game_id=game_id,
                rating=rating,
                comment=comment
            )
            db.session.add(review)
        
        db.session.commit()
        flash("Review posted successfully!", "success")
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Error posting review: {str(e)}")
        flash("Error posting review.", "danger")
    
    return redirect(url_for("buyer.game_detail", game_id=game_id))
