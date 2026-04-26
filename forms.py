from flask_wtf import FlaskForm
from wtforms import IntegerField, PasswordField, SelectField, StringField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, NumberRange

EMAIL_MAX_LENGTH = 64
PASSWORD_MAX_LENGTH = 255
CAMPAIGN_TITLE_MAX_LENGTH = 200
CAMPAIGN_DESCRIPTION_MAX_LENGTH = 5000
DONATION_AMOUNT_MIN = 1
DONATION_AMOUNT_MAX = 999_999_999
COMMENT_CONTENT_MAX_LENGTH = 1000


class RegisterForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email(),
            Length(max=EMAIL_MAX_LENGTH),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(min=1, max=PASSWORD_MAX_LENGTH)],
    )


class LoginForm(FlaskForm):
    email = StringField(
        "Email",
        validators=[
            DataRequired(),
            Email(),
            Length(max=EMAIL_MAX_LENGTH),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(), Length(max=PASSWORD_MAX_LENGTH)],
    )


class NewCampaignForm(FlaskForm):
    title = StringField(
        "Title",
        validators=[
            DataRequired(),
            Length(min=1, max=CAMPAIGN_TITLE_MAX_LENGTH),
        ],
    )
    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(),
            Length(min=1, max=CAMPAIGN_DESCRIPTION_MAX_LENGTH),
        ],
    )
    target_status = SelectField(
        "Status",
        choices=[("open", "Open"), ("closed", "Closed")],
        default="open",
    )


class EditCampaignForm(FlaskForm):
    title = StringField(
        "Title",
        validators=[
            DataRequired(),
            Length(min=1, max=CAMPAIGN_TITLE_MAX_LENGTH),
        ],
    )
    description = TextAreaField(
        "Description",
        validators=[
            DataRequired(),
            Length(min=1, max=CAMPAIGN_DESCRIPTION_MAX_LENGTH),
        ],
    )
    status_value = SelectField(
        "Status",
        choices=[("open", "Open"), ("closed", "Closed")],
        validators=[DataRequired()],
    )


class DonateForm(FlaskForm):
    amount = IntegerField(
        "Amount",
        validators=[
            DataRequired(),
            NumberRange(
                min=DONATION_AMOUNT_MIN,
                max=DONATION_AMOUNT_MAX,
            ),
        ],
    )


class CommentForm(FlaskForm):
    content = TextAreaField(
        "Content",
        validators=[
            DataRequired(),
            Length(
                min=1,
                max=COMMENT_CONTENT_MAX_LENGTH,
            ),
        ],
    )


class EditCommentForm(FlaskForm):
    content = TextAreaField(
        "Content",
        validators=[
            DataRequired(),
            Length(
                min=1,
                max=COMMENT_CONTENT_MAX_LENGTH,
            ),
        ],
    )


class LogoutForm(FlaskForm):
    """Logout POST; CSRF via hidden_tag()."""
