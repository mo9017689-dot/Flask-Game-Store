from app.seller import seller_blue_print

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    abort,
    current_app
)

from flask_login import current_user
from functools import wraps
from werkzeug.utils import secure_filename

from app import db
from app.models import (
    Game,
    Transaction,
    SellerRequest
)

from app.seller.forms import (
    GameForm,
    SellerApplicationForm
)
from app.utils.uploads import save_upload

import uuid
import os


def _apply_game_media(form, game):
    """Apply cover image and video to game, with proper error handling."""
    try:
        cover = save_upload(
            form.cover_image.data,
            current_app.config['COVER_UPLOAD_FOLDER'],
            current_app.config['ALLOWED_IMAGE_EXTENSIONS'],
        )
        if cover:
            game.cover_image = cover
    except ValueError as e:
        # Log error but don't fail - cover image is optional
        current_app.logger.warning(f"Cover image validation error: {str(e)}")

    try:
        video = save_upload(
            form.game_video.data,
            current_app.config['VIDEO_UPLOAD_FOLDER'],
            current_app.config['ALLOWED_VIDEO_EXTENSIONS'],
        )
        if video:
            game.video_path = video
    except ValueError as e:
        # Log error but don't fail - video is optional
        current_app.logger.warning(f"Video validation error: {str(e)}")


# ─────────────────────────────
# SELLER REQUIRED DECORATOR
# ─────────────────────────────
def seller_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        if (
            not current_user.is_authenticated
            or current_user.role != "seller"
        ):
            abort(403)

        return f(*args, **kwargs)

    return decorated_function


# ─────────────────────────────
# APPLY TO BECOME SELLER
# ─────────────────────────────
@seller_blue_print.route(
    "/apply",
    methods=["GET", "POST"]
)
def apply():

    if not current_user.is_authenticated:
        return redirect(url_for("auth.login"))

    existing_request = SellerRequest.query.filter(
        SellerRequest.user_id == current_user.id,
        SellerRequest.status.in_(["pending", "approved"])
    ).first()

    if existing_request:

        if existing_request.status == "pending":

            flash(
                "You already have a pending seller request.",
                "warning"
            )

        elif existing_request.status == "approved":

            flash(
                "Your seller request is already approved.",
                "info"
            )

        return redirect(url_for("buyer.browse"))

    form = SellerApplicationForm()

    if form.validate_on_submit():

        request_obj = SellerRequest(
            user_id=current_user.id,
            status="pending"
        )

        db.session.add(request_obj)
        db.session.commit()

        flash(
            "Seller request submitted. You cannot buy games until it is approved or rejected.",
            "success"
        )

        return redirect(url_for("buyer.browse"))

    return render_template(
        "seller/apply.html",
        form=form
    )


# ─────────────────────────────
# SELLER DASHBOARD
# ─────────────────────────────
@seller_blue_print.route("/dashboard")
@seller_required
def dashboard():

    games = Game.query.filter_by(
        seller_id=current_user.id
    ).all()

    total_earnings = db.session.query(
        db.func.sum(
            Transaction.amount - db.func.coalesce(Transaction.commission_amount, 0)
        )
    ).filter(
        Transaction.seller_id == current_user.id,
        Transaction.status == "success",
        Transaction.type == "purchase"
    ).scalar() or 0

    return render_template(
        "seller/dashboard.html",
        games=games,
        total_earnings=total_earnings
    )


# ─────────────────────────────
# SELLER GAMES LIST
# ─────────────────────────────
@seller_blue_print.route("/games")
@seller_required
def games_list():

    games = Game.query.filter_by(
        seller_id=current_user.id
    ).all()

    return render_template(
        "seller/games_list.html",
        games=games
    )


# ─────────────────────────────
# ADD GAME
# ─────────────────────────────
@seller_blue_print.route(
    "/games/add",
    methods=["GET", "POST"]
)
@seller_required
def add_game():

    form = GameForm()

    if form.validate_on_submit():

        uploaded_file = form.game_file.data

        if not uploaded_file:
            flash("Game file is required.", "danger")
            return render_template("seller/add_game.html", form=form)

        # Use the improved save_upload with validation
        try:
            filename = save_upload(
                uploaded_file,
                current_app.config["UPLOAD_FOLDER"],
                current_app.config["ALLOWED_EXTENSIONS"]
            )
            
            if not filename:
                flash("Invalid game file. Only .exe and .zip files are allowed.", "danger")
                return render_template("seller/add_game.html", form=form)
        except ValueError as e:
            flash(f"File validation error: {str(e)}", "danger")
            return render_template("seller/add_game.html", form=form)

        game = Game(
            seller_id=current_user.id,
            title=form.title.data,
            description=form.description.data,
            category=form.category.data,
            price=float(form.price.data),
            file_path=filename,
            status="active"
        )
        _apply_game_media(form, game)

        db.session.add(game)
        db.session.commit()

        flash(
            "Game added successfully.",
            "success"
        )

        return redirect(
            url_for("seller.games_list")
        )

    return render_template(
        "seller/add_game.html",
        form=form
    )


# ─────────────────────────────
# EDIT GAME
# ─────────────────────────────
@seller_blue_print.route(
    "/games/edit/<int:game_id>",
    methods=["GET", "POST"]
)
@seller_required
def edit_game(game_id):

    game = Game.query.get_or_404(game_id)

    if game.seller_id != current_user.id:
        abort(403)

    form = GameForm(obj=game)

    if form.validate_on_submit():

        game.title = form.title.data
        game.description = form.description.data
        game.category = form.category.data
        game.price = float(form.price.data)

        # optional new file upload
        if form.game_file.data:

            uploaded_file = form.game_file.data

            filename = (
                uuid.uuid4().hex +
                "_" +
                secure_filename(uploaded_file.filename)
            )

            file_path = os.path.join(
                current_app.config["UPLOAD_FOLDER"],
                filename
            )

            uploaded_file.save(file_path)

            game.file_path = filename

        _apply_game_media(form, game)
        db.session.commit()

        flash(
            "Game updated successfully.",
            "success"
        )

        return redirect(
            url_for("seller.games_list")
        )

    return render_template(
        "seller/edit_game.html",
        form=form,
        game=game
    )


# ─────────────────────────────
# DELETE GAME (HIDE)
# ─────────────────────────────
@seller_blue_print.route(
    "/games/delete/<int:game_id>",
    methods=["POST"]
)
@seller_required
def delete_game(game_id):

    game = Game.query.get_or_404(game_id)

    if game.seller_id != current_user.id:
        abort(403)

    game.status = "hidden"

    db.session.commit()

    flash(
        "Game hidden successfully.",
        "success"
    )

    return redirect(
        url_for("seller.games_list")
    )