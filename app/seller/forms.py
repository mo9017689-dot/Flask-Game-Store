from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileRequired
from wtforms import StringField, TextAreaField, DecimalField, FileField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, ValidationError
from markupsafe import escape


class GameForm(FlaskForm):
    title = StringField(
        "Game Title",
        validators=[
            DataRequired(message="Title is required"),
            Length(min=3, max=100, message="Title must be 3-100 characters")
        ]
    )
    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(message="Description is required"),
            Length(min=20, max=2000, message="Description must be 20-2000 characters")
        ]
    )
    price = DecimalField(
        "Price ($)",
        validators=[
            NumberRange(min=0.99, max=999.99, message="Price must be between $0.99 and $999.99")
        ],
        default=9.99
    )
    category = StringField(
        "Category",
        validators=[
            DataRequired(message="Category is required"),
            Length(min=3, max=50, message="Category must be 3-50 characters")
        ]
    )
    game_file = FileField(
        "Game File (.exe or .zip)",
        validators=[
            FileAllowed(['exe', 'zip'], message="Only .exe and .zip files are allowed")
        ]
    )
    cover_image = FileField(
        "Cover Photo (optional)",
        validators=[
            FileAllowed(
                ['png', 'jpg', 'jpeg', 'gif', 'webp'],
                message="Images: png, jpg, gif, webp"
            )
        ]
    )
    game_video = FileField(
        "Trailer Video (optional)",
        validators=[
            FileAllowed(
                ['mp4', 'webm', 'mov'],
                message="Video: mp4, webm, mov"
            )
        ]
    )
    submit = SubmitField("Upload Game")
    
    def validate_title(self, field):
        """Sanitize and validate title."""
        # Strip whitespace
        field.data = field.data.strip() if field.data else ""
        # Check for empty after stripping
        if not field.data:
            raise ValidationError("Title cannot be empty or whitespace only")
    
    def validate_description(self, field):
        """Sanitize and validate description."""
        # Strip whitespace
        field.data = field.data.strip() if field.data else ""
        # Check for empty after stripping
        if not field.data:
            raise ValidationError("Description cannot be empty or whitespace only")
    
    def validate_category(self, field):
        """Sanitize and validate category."""
        # Strip whitespace
        field.data = field.data.strip() if field.data else ""
        # Check for empty after stripping
        if not field.data:
            raise ValidationError("Category cannot be empty or whitespace only")


class SellerApplicationForm(FlaskForm):
    submit = SubmitField("Apply to Become a Seller")

