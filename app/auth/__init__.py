from flask import Blueprint


auth_blue_print=Blueprint('auth',__name__,url_prefix='/auth')

from app.auth import routes