from flask import Blueprint


buyer_blue_print=Blueprint('buyer',__name__,url_prefix='/buyer')
from app.buyer import routes
from app.buyer import profile