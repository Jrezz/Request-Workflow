from flask import current_app, render_template
from threading import Thread

# Check if Flask-Mail is available
try:
    from flask_mail import Mail, Message
    mail_available = True
except ImportError:
    mail_available = False
    Mail = None
    Message = None

def send_async_email(app, msg):
    if not mail_available:
        current_app.logger.warning("Email not sent: Flask-Mail not installed")
        return
        
    from . import mail
    with app.app_context():
        if mail:
            mail.send(msg)

def send_email(subject, recipients, html_body):
    if not mail_available:
        current_app.logger.warning(f"Email not sent to {recipients}: Flask-Mail not installed")
        return False
        
    msg = Message(
        subject,
        recipients=recipients,
        html=html_body,
        sender=current_app.config['MAIL_DEFAULT_SENDER']
    )
    
    # Send email asynchronously
    Thread(
        target=send_async_email,
        args=(current_app._get_current_object(), msg)
    ).start()
    return True

def send_new_user_email(user, password):
    """Send email to new user with their login credentials"""
    if not mail_available:
        current_app.logger.warning(f"New user email not sent to {user.email}: Flask-Mail not installed")
        return False
        
    subject = "Your New Account Details"
    recipients = [user.email]
    html_body = render_template(
        'email/new_user.html',
        user=user,
        password=password
    )
    
    return send_email(subject, recipients, html_body)

def send_password_reset_email(user, token):
    """Send password reset email to user"""
    if not mail_available:
        current_app.logger.warning(f"Password reset email not sent to {user.email}: Flask-Mail not installed")
        return False
        
    subject = "Password Reset Request"
    recipients = [user.email]
    html_body = render_template(
        'email/reset_password.html',
        user=user,
        token=token
    )
    
    return send_email(subject, recipients, html_body)

