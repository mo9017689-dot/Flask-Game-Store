from flask import Blueprint
admin_blue_print = Blueprint('admin', __name__, url_prefix='/admin')

from app.admin import routes