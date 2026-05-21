from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField, DecimalField
from wtforms.validators import DataRequired, Length, NumberRange, ValidationError
import re


class TopupForm(FlaskForm):
    amount = DecimalField(
        "Amount to Add ($)",
        validators=[
            DataRequired(message="Amount is required"),
            NumberRange(min=1, max=10000, message="Amount must be between $1 and $10,000")
        ]
    )
    fake_card_number = StringField(
        "Card Number (16 digits)",
        validators=[
            DataRequired(message="Card number is required"),
            Length(min=16, max=16, message="Card number must be exactly 16 digits")
        ]
    )
    fake_card_last4 = StringField(
        "Last 4 Digits",
        validators=[
            DataRequired(message="Last 4 digits are required"),
            Length(min=4, max=4, message="Must be exactly 4 digits")
        ]
    )
    submit = SubmitField("Charge Wallet")
    
    def validate_fake_card_number(self, field):
        """Validate card number format."""
        # Strip whitespace
        field.data = field.data.strip().replace(' ', '')
        
        if not field.data.isdigit():
            raise ValidationError("Card number must contain only digits.")
    
    def validate_fake_card_last4(self, field):
        """Validate last 4 digits."""
        # Strip whitespace
        field.data = field.data.strip()
        
        if not field.data.isdigit():
            raise ValidationError("Last 4 digits must contain only numbers.")


class PurchaseForm(FlaskForm):
    submit = SubmitField('Buy Now')
