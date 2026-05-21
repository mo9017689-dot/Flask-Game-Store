from flask_wtf import FlaskForm
from wtforms import BooleanField, StringField, PasswordField, SubmitField, EmailField
from wtforms.validators import DataRequired, Length, Email, EqualTo, ValidationError
from app.models import User


class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Username is required"),
            Length(min=3, max=50, message="Username must be 3-50 characters")
        ]
    )
    email = EmailField(
        "Email",
        validators=[
            DataRequired(message="Email is required"),
            Email(message="Invalid email address")
        ]
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Password is required"),
            Length(min=8, max=40, message="Password must be 8-40 characters")
        ]
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[
            DataRequired(message="Please confirm password"),
            EqualTo('password', message="Passwords must match")
        ]
    )
    submit = SubmitField("Register")
    
    def validate_email(self, field):
        """Validate and sanitize email."""
        # Strip whitespace and convert to lowercase
        field.data = field.data.strip().lower()
        
        if User.query.filter_by(email=field.data).first():
            raise ValidationError("Email already registered. Please login instead.")
    
    def validate_username(self, field):
        """Validate and sanitize username."""
        # Strip whitespace
        field.data = field.data.strip()
        
        # Check for empty after stripping
        if not field.data:
            raise ValidationError("Username cannot be empty or whitespace only")
        
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("Username already taken.")


class LoginForm(FlaskForm):
    email = StringField(
        'Email',
        validators=[
            DataRequired(message="Email is required"),
            Email(message="Invalid email address")
        ]
    )
    password = PasswordField(
        'Password',
        validators=[DataRequired(message="Password is required")]
    )
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')
    
    def validate_email(self, field):
        """Sanitize email input."""
        # Strip whitespace and convert to lowercase
        field.data = field.data.strip().lower()
