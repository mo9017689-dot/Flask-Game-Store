from flask import Blueprint

cart_blue_print = Blueprint('cart', __name__, url_prefix='/cart')

from app.cart import routes
