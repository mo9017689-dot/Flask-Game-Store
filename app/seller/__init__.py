from flask import Blueprint
seller_blue_print = Blueprint('seller', __name__, url_prefix='/seller')

from app.seller import routes
