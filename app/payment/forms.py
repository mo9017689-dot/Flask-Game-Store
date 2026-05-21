from flask_wtf import FlaskForm
from wtforms import StringField, SelectField, DecimalField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange


class CreateCardForm(FlaskForm):
    tier = SelectField('Card Tier', choices=[
        ('blue', 'Blue — $50'),
        ('purple', 'Purple — $100'),
        ('gold', 'Gold — $500'),
        ('black', 'Black — $1000'),
    ], validators=[DataRequired()])
    submit = SubmitField('Issue Fictional Card')


class CheckoutCardForm(FlaskForm):
    card_uuid = SelectField('Virtual Card', validators=[DataRequired()])
    last_four = StringField('Last 4 Digits', validators=[DataRequired(), Length(min=4, max=4)])
    cvv = StringField('CVV', validators=[DataRequired(), Length(min=3, max=3)])
    exp_month = StringField('Exp Month', validators=[DataRequired(), Length(min=1, max=2)])
    exp_year = StringField('Exp Year', validators=[DataRequired(), Length(min=4, max=4)])
    submit = SubmitField('Pay with Virtual Card')


class WalletCardTopupForm(FlaskForm):
    card_uuid = SelectField('Virtual Card', validators=[DataRequired()])
    amount = DecimalField('Amount', validators=[DataRequired(), NumberRange(min=1, max=1000)])
    last_four = StringField('Last 4', validators=[DataRequired(), Length(min=4, max=4)])
    cvv = StringField('CVV', validators=[DataRequired(), Length(min=3, max=3)])
    exp_month = StringField('Exp Month', validators=[DataRequired()])
    exp_year = StringField('Exp Year', validators=[DataRequired()])
    submit = SubmitField('Charge Card & Top Up Wallet')


class WalletTopupSimpleForm(FlaskForm):
    """Charge wallet from a card you already own (no re-entering CVV on dashboard)."""
    card_uuid = SelectField('Your card', validators=[DataRequired()])
    amount = DecimalField(
        'Amount ($)',
        validators=[DataRequired(), NumberRange(min=0.01, max=1000)],
    )
    submit = SubmitField('Charge Wallet From Card')
