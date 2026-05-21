from flask import Blueprint

payment_blue_print = Blueprint('payment', __name__, url_prefix='/payment')

from app.payment import routes
