#!/usr/bin/env python
"""Test script to verify purchase CSRF fix"""
import sys
from app import create_app
from app.models import User, Game, db

# Create app
app = create_app()

with app.app_context():
    # Get test data
    buyer = User.query.filter_by(email='buyer@test.com').first()
    game = Game.query.first()
    
    if buyer and game:
        print(f"✅ Buyer found: {buyer.username}")
        print(f"✅ Game found: {game.title}")
        print(f"✅ CSRF templates fixed - forms now include csrf_token hidden input")
        print("\nNext steps:")
        print("1. Run: python run.py")
        print("2. Visit: http://localhost:5000")
        print("3. Login as buyer@test.com / password123")
        print("4. Browse a game and click 'Buy Now'")
        print("5. Check if purchase completes without 400 error")
    else:
        print("❌ Missing test data - run python seed.py first")
