"""
WTForms definitions for the Cafe Website.
"""

import uuid

from flask_wtf import FlaskForm
from wtforms import (
    DecimalField,
    HiddenField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
)
from wtforms.validators import DataRequired, Length, NumberRange, Optional, URL, UUID

BOOL_CHOICES = [("True", "Yes"), ("False", "No")]


class AddCafeForm(FlaskForm):
    """Form for submitting a new cafe to the Cafe API."""

    request_id = HiddenField(
        default=lambda: str(uuid.uuid4()),
        validators=[DataRequired(), UUID(message="Invalid submission ID.")],
    )
    name = StringField("Cafe Name", validators=[DataRequired(), Length(max=250)])
    location = StringField(
        "Location / Neighbourhood",
        validators=[DataRequired(), Length(max=250)],
    )
    map_url = StringField(
        "Google Maps URL",
        validators=[DataRequired(), URL(message="Please enter a valid URL.")],
    )
    img_url = StringField(
        "Cafe Image URL",
        validators=[DataRequired(), URL(message="Please enter a valid image URL.")],
    )
    seats = StringField(
        "Seating Capacity",
        validators=[DataRequired(), Length(max=250)],
    )
    coffee_price = DecimalField(
        "Coffee Price (Optional)",
        places=2,
        validators=[
            Optional(),
            NumberRange(min=0, message="Price cannot be negative."),
        ],
    )
    has_wifi = SelectField("Has Wi-Fi?", choices=BOOL_CHOICES, default="True")
    has_sockets = SelectField("Has Power Sockets?", choices=BOOL_CHOICES, default="True")
    has_toilet = SelectField("Has Toilet?", choices=BOOL_CHOICES, default="True")
    can_take_calls = SelectField("Can Take Calls?", choices=BOOL_CHOICES, default="False")
    submit = SubmitField("Add Cafe")


class DeleteCafeForm(FlaskForm):
    """Form for authorising cafe deletion with an API key."""

    api_key = PasswordField(
        "API Key",
        validators=[DataRequired(message="Please enter the API key.")],
    )
    submit = SubmitField("Confirm Delete")