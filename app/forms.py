"""WTForms used across blueprints. Keeps validation centralised (NFR6)."""
from __future__ import annotations

from datetime import datetime

from flask_wtf import FlaskForm
from wtforms import (
    BooleanField,
    DateTimeLocalField,
    IntegerField,
    PasswordField,
    SelectField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    EqualTo,
    Length,
    NumberRange,
    Optional,
    ValidationError,
)

from .models import ROLES


class RegisterForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = StringField("University email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField(
        "Confirm password", validators=[DataRequired(), EqualTo("password")]
    )
    role = SelectField(
        "Role",
        choices=[("student", "Student"), ("organizer", "Club organizer")],
        default="student",
    )
    submit = SubmitField("Create account")

    def validate_role(self, field):
        if field.data not in ROLES or field.data == "admin":
            # Admins cannot self-register (NFR3 RBAC).
            raise ValidationError("Invalid role.")


class LoginForm(FlaskForm):
    # Lenient on purpose: any non-empty identifier passes validation; the
    # actual lookup happens against the database. This prevents a silent
    # refresh when the browser autofills with a trailing space or when
    # email-validator rejects a valid local TLD.
    email = StringField("Email", validators=[DataRequired(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(max=128)])
    remember = BooleanField("Keep me signed in")
    submit = SubmitField("Sign in")


class ProfileForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    bio = TextAreaField("Bio", validators=[Optional(), Length(max=500)])
    new_password = PasswordField("New password (optional)", validators=[Optional(), Length(min=8, max=128)])
    submit = SubmitField("Save changes")


class ClubForm(FlaskForm):
    name = StringField("Club name", validators=[DataRequired(), Length(min=2, max=120)])
    category = SelectField(
        "Category",
        choices=[
            ("Academic", "Academic"),
            ("Tech", "Tech"),
            ("Arts", "Arts"),
            ("Sports", "Sports"),
            ("Cultural", "Cultural"),
            ("Volunteering", "Volunteering"),
            ("Other", "Other"),
        ],
    )
    description = TextAreaField(
        "Description", validators=[DataRequired(), Length(min=20, max=2000)]
    )
    submit = SubmitField("Save club")


class EventForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(min=3, max=160)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(min=10, max=4000)])
    location = StringField("Location", validators=[DataRequired(), Length(min=2, max=160)])
    starts_at = DateTimeLocalField("Starts at", format="%Y-%m-%dT%H:%M", validators=[DataRequired()])
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=10000)])
    status = SelectField(
        "Status",
        choices=[("draft", "Draft"), ("published", "Published"), ("cancelled", "Cancelled")],
        default="draft",
    )
    submit = SubmitField("Save event")

    def validate_starts_at(self, field):
        if field.data and field.data < datetime.utcnow():
            raise ValidationError("Start time must be in the future.")


class AnnouncementForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(min=3, max=160)])
    body = TextAreaField("Body", validators=[DataRequired(), Length(min=5, max=4000)])
    event_id = SelectField("Related event (optional)", choices=[], coerce=int, validators=[Optional()])
    submit = SubmitField("Publish announcement")


class ReportForm(FlaskForm):
    reason = TextAreaField("Why are you reporting this?", validators=[DataRequired(), Length(min=10, max=500)])
    submit = SubmitField("Submit report")


class SearchForm(FlaskForm):
    q = StringField("Search", validators=[Optional(), Length(max=120)])
    category = SelectField(
        "Category",
        choices=[
            ("", "Any category"),
            ("Academic", "Academic"),
            ("Tech", "Tech"),
            ("Arts", "Arts"),
            ("Sports", "Sports"),
            ("Cultural", "Cultural"),
            ("Volunteering", "Volunteering"),
            ("Other", "Other"),
        ],
        validators=[Optional()],
    )
    submit = SubmitField("Apply")
