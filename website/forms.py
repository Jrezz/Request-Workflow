from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, SearchField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, Optional
from .models import User
from wtforms.fields import DateField



class LoginForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class SignUpForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2)])
    role = SelectField('Role', choices=[
        ('employee', 'Employee'),
        ('manager', 'Manager'),
        ('admin', 'Admin')
    ], validators=[DataRequired()])
    password1 = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=7, message='Password must be at least 7 characters.')
    ])
    password2 = PasswordField('Password (Confirm)', validators=[
        DataRequired(),
        EqualTo('password1', message='Passwords must match.')
    ])
    submit = SubmitField('Sign Up')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data).first()
        if user:
            raise ValidationError('Email already exists.')

class NoteForm(FlaskForm):
    note = TextAreaField('Note', validators=[DataRequired()])
    submit = SubmitField('Add Note')

class UserForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2)])
    role = SelectField('Role', choices=[
        ('employee', 'Employee'),
        ('manager', 'Manager'),
        ('admin', 'Admin')
    ], validators=[DataRequired()])
    manager_id = SelectField('Manager', coerce=int, validators=[Optional()])
    password = PasswordField('Password', validators=[
        Length(min=7, message='Password must be at least 7 characters.'),
        Optional()
    ])
    send_email = BooleanField('Send login credentials via email', default=True)
    submit = SubmitField('Save User')

class UserSearchForm(FlaskForm):
    search = StringField('Search')
    role_filter = SelectField('Filter by Role', choices=[
        ('all', 'All Roles'),
        ('employee', 'Employee'),
        ('manager', 'Manager'),
        ('admin', 'Admin')
    ], default='all')
    submit = SubmitField('Search')

class ResetPasswordRequestForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    submit = SubmitField('Request Password Reset')

class ResetPasswordForm(FlaskForm):
    password = PasswordField('New Password', validators=[
        DataRequired(),
        Length(min=7, message='Password must be at least 7 characters.')
    ])
    password2 = PasswordField('Confirm Password', validators=[
        DataRequired(),
        EqualTo('password', message='Passwords must match.')
    ])
    submit = SubmitField('Reset Password')

class ProfileForm(FlaskForm):
    first_name = StringField('First Name', validators=[DataRequired(), Length(min=2)])
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    current_password = PasswordField('Current Password')
    new_password = PasswordField('New Password', validators=[
        Length(min=0, max=50),
        # Only validate min length if password is provided
        Optional(strip_whitespace=True),
        Length(min=7, message='Password must be at least 7 characters.')
    ])
    confirm_password = PasswordField('Confirm New Password', validators=[
        EqualTo('new_password', message='Passwords must match.')
    ])
    submit = SubmitField('Update Profile')

class VacationForm(FlaskForm):

    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=5)])

    submit = SubmitField('Submit Vacation Request')

class PTOForm(FlaskForm):
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    reason = TextAreaField('Reason', validators=[DataRequired()])
    submit = SubmitField('Submit PTO Request')

class SickLeaveForm(FlaskForm):
    start_date = DateField('Start Date', validators=[DataRequired()])
    end_date = DateField('End Date', validators=[DataRequired()])
    reason = TextAreaField('Symptoms/Reason', validators=[DataRequired()])
    submit = SubmitField('Submit Sick Leave Request')

class SuppliesForm(FlaskForm):
    item = StringField('Item Needed', validators=[DataRequired()])
    quantity = StringField('Quantity', validators=[DataRequired()])
    description = TextAreaField('Reason for Request', validators=[DataRequired()])
    submit = SubmitField('Submit Supplies Request')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_new_password = PasswordField('Confirm New Password', validators=[
        DataRequired(), EqualTo('new_password', message='Passwords must match')
    ])
    submit = SubmitField('Update Password')
