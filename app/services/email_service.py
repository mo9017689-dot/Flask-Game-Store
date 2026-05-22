"""Email service for game store notifications and verification."""
import secrets
from datetime import datetime, timedelta
from flask import render_template_string, current_app
from app import db
from functools import wraps
import threading


class EmailService:
    """Handle all email operations for the platform."""

    @staticmethod
    def _app_url():
        return current_app.config.get('APP_URL', 'http://127.0.0.1:9999').rstrip('/')
    
    @staticmethod
    def send_async(func):
        """Decorator to send emails asynchronously."""
        @wraps(func)
        def wrapper(*args, **kwargs):
            thread = threading.Thread(target=func, args=args, kwargs=kwargs)
            thread.daemon = True
            thread.start()
        return wrapper
    
    @staticmethod
    def generate_verification_token():
        """Generate secure email verification token."""
        return secrets.token_urlsafe(32)
    
    @staticmethod
    def send_verification_email(user):
        """Send email verification link to user."""
        try:
            token = EmailService.generate_verification_token()
            user.email_verification_token = token
            user.email_verification_token_created_at = datetime.utcnow()
            db.session.commit()
            
            verification_link = f"{EmailService._app_url()}/auth/verify-email/{token}"
            
            subject = "Verify Your Email - Game Store"
            body = f"""
            <h2>Verify Your Email</h2>
            <p>Thank you for registering! Please verify your email address.</p>
            <p><a href="{verification_link}" class="btn btn-primary">Verify Email</a></p>
            <p>Or copy this link: {verification_link}</p>
            <p>This link expires in 24 hours.</p>
            """
            
            EmailService._send_email(user.email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send verification email: {e}")
            return False
    
    @staticmethod
    def send_purchase_confirmation(transaction):
        """Send purchase confirmation email to buyer."""
        try:
            user = transaction.buyer
            game = transaction.game
            
            subject = f"Purchase Confirmation - {game.title}"
            body = f"""
            <h2>Purchase Confirmation</h2>
            <p>Thank you for your purchase!</p>
            <p><strong>Game:</strong> {game.title}</p>
            <p><strong>Amount:</strong> ${transaction.amount:.2f}</p>
            <p><strong>Date:</strong> {transaction.timestamp.strftime('%Y-%m-%d %H:%M')}</p>
            <p>You can download your game in your <a href="{EmailService._app_url()}/buyer/library">library</a>.</p>
            <p>If you have any issues, contact support.</p>
            """
            
            EmailService._send_email(user.email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send purchase confirmation: {e}")
            return False
    
    @staticmethod
    def send_sale_notification(transaction):
        """Send sale notification email to seller."""
        try:
            seller = transaction.seller
            game = transaction.game
            commission = transaction.commission_amount
            
            subject = f"New Sale - {game.title}"
            body = f"""
            <h2>New Sale!</h2>
            <p>Congratulations! Your game has been purchased.</p>
            <p><strong>Game:</strong> {game.title}</p>
            <p><strong>Sale Amount:</strong> ${transaction.amount:.2f}</p>
            <p><strong>Your Earnings:</strong> ${transaction.amount - commission:.2f}</p>
            <p><strong>Platform Commission:</strong> ${commission:.2f}</p>
            <p>Check your <a href="{EmailService._app_url()}/seller/dashboard">sales dashboard</a> for more details.</p>
            """
            
            EmailService._send_email(seller.email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send sale notification: {e}")
            return False
    
    @staticmethod
    def send_refund_request_notification(refund_request):
        """Send refund request notification to admin."""
        try:
            admin_emails = ['admin@gamestore.local']  # In production, get from config
            subject = f"Refund Request - {refund_request.transaction.game.title}"
            body = f"""
            <h2>New Refund Request</h2>
            <p>A user has requested a refund.</p>
            <p><strong>User:</strong> {refund_request.user.username}</p>
            <p><strong>Game:</strong> {refund_request.transaction.game.title}</p>
            <p><strong>Amount:</strong> ${refund_request.transaction.amount:.2f}</p>
            <p><strong>Reason:</strong> {refund_request.reason}</p>
            <p>Please review and take action in the <a href="{EmailService._app_url()}/admin/dashboard">admin panel</a>.</p>
            """
            
            for email in admin_emails:
                EmailService._send_email(email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send refund notification: {e}")
            return False
    
    @staticmethod
    def send_refund_approval(refund_request):
        """Send refund approval email to user."""
        try:
            user = refund_request.user
            subject = f"Refund Approved - {refund_request.transaction.game.title}"
            body = f"""
            <h2>Refund Approved</h2>
            <p>Your refund request has been approved!</p>
            <p><strong>Game:</strong> {refund_request.transaction.game.title}</p>
            <p><strong>Refund Amount:</strong> ${refund_request.transaction.amount:.2f}</p>
            <p>The amount will be returned to your wallet within 24 hours.</p>
            """
            
            EmailService._send_email(user.email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send refund approval: {e}")
            return False
    
    @staticmethod
    def send_refund_rejection(refund_request, reason):
        """Send refund rejection email to user."""
        try:
            user = refund_request.user
            subject = f"Refund Request - Decision"
            body = f"""
            <h2>Refund Request Status</h2>
            <p>Your refund request has been reviewed and unfortunately cannot be processed.</p>
            <p><strong>Game:</strong> {refund_request.transaction.game.title}</p>
            <p><strong>Reason:</strong> {reason}</p>
            <p>If you believe this is an error, please contact support.</p>
            """
            
            EmailService._send_email(user.email, subject, body)
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send refund rejection: {e}")
            return False
    
    @staticmethod
    def _send_email(to_email, subject, body):
        """Internal method to send email (uses Flask-Mail or console in dev)."""
        try:
            # In development, just log the email
            if current_app.debug:
                current_app.logger.info(f"EMAIL TO: {to_email}\nSUBJECT: {subject}\n{body}")
                return True
            
            # In production, integrate with Flask-Mail
            # from flask_mail import Message, Mail
            # mail = Mail(current_app)
            # msg = Message(subject=subject, recipients=[to_email], html=body)
            # mail.send(msg)
            
            return True
        except Exception as e:
            current_app.logger.error(f"Failed to send email to {to_email}: {e}")
            return False


def init_email_notifications(app):
    """Initialize email notifications with the Flask app."""
    app.email_service = EmailService()
