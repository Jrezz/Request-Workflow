from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from .models import User
from . import db
from .forms import LoginForm, SignUpForm, ResetPasswordRequestForm, ResetPasswordForm
from .email_utils import send_password_reset_email

auth = Blueprint('auth', __name__)

@auth.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        user = User.query.filter_by(email=email).first()
        if user:
            if check_password_hash(user.password, password):
                flash('Logged in successfully!', category='success')
                login_user(user, remember=True)
                return redirect(url_for('views.home'))
            else:
                flash('Incorrect password, try again.', category='error')
        else:
            flash('Email does not exist.', category='error')

    return render_template("login.html", user=current_user, form=form)

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth.route('/sign-up', methods=['GET', 'POST'])
def sign_up():
    form = SignUpForm()
    if form.validate_on_submit():
        email = form.email.data
        first_name = form.first_name.data
        password = form.password1.data
        role = form.role.data

        new_user = User(
            email=email,
            first_name=first_name,
            role=role,
            password=generate_password_hash(password, method='pbkdf2:sha256')
        )
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user, remember=True)
        flash('Account created!', category='success')
        return redirect(url_for('views.home'))

    return render_template("sign_up.html", user=current_user, form=form)

@auth.route('/reset-password-request', methods=['GET', 'POST'])
def reset_password_request():
    if current_user.is_authenticated:
        return redirect(url_for('views.home'))
    
    form = ResetPasswordRequestForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            token = user.get_reset_token()
            try:
                email_sent = send_password_reset_email(user, token)
                if email_sent:
                    flash('Check your email for instructions to reset your password.', category='info')
                else:
                    flash('Password reset requested, but email could not be sent. Flask-Mail not installed.', category='warning')
            except Exception as e:
                flash(f'Password reset requested, but email could not be sent: {str(e)}', category='warning')
            return redirect(url_for('auth.login'))
        else:
            flash('Email not found.', category='error')
    
    return render_template('reset_password_request.html', user=current_user, form=form)

@auth.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    if current_user.is_authenticated:
        return redirect(url_for('views.home'))
    
    user = User.verify_reset_token(token)
    if not user:
        flash('Invalid or expired token.', category='error')
        return redirect(url_for('auth.reset_password_request'))
    
    form = ResetPasswordForm()
    if form.validate_on_submit():
        user.password = generate_password_hash(form.password.data, method='pbkdf2:sha256')
        user.first_login = False  # User has reset their password
        db.session.commit()
        flash('Your password has been reset.', category='success')
        return redirect(url_for('auth.login'))
    
    return render_template('reset_password.html', user=current_user, form=form)

@auth.route('/forgot-password', methods=['GET'])
def forgot_password():
    return redirect(url_for('auth.reset_password_request'))

