from app import create_app,db
from app import models #This forces Python to: LOAD ALL MODEL CLASSES INTO MEMORY


app=create_app()

with app.app_context():
# with app.app_context():
# What is Flask “application context”?
# Flask has 2 hidden contexts:
# 1. Request context (during HTTP request)
# 2. Application context (global app operations)
# Why we need this here
# Because this line:
# db.create_all()
# needs access to:
# app.config
# database engine
# model metadata


    db.create_all()
# What happens internally:
# SQLAlchemy:
# Reads all models from models.py
# Converts Python classes → SQL tables
# Generates CREATE TABLE statements
# Executes them on database

if __name__ == '__main__':
    import os
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 9999))
    debug = os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(host=host, port=port, debug=debug)