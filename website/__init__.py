from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from os import path
from flask_login import LoginManager
from flask_mail import Mail
from .models import  User, Note
from .extensions  import db
from flask_migrate import Migrate
import json


DB_NAME = "database.db"

# Initialize mail as None to make it optional
mail = None

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'csc330'
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_NAME}'
    
    # Mail configuration
    app.config['MAIL_SERVER'] = 'smtp.gmail.com'  # Change to your SMTP server
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = 'schoolstudentstuff@gmail.com'  # Set your email
    app.config['MAIL_PASSWORD'] = 'pigc wopi xsqz wjbg'  # Set your password or app password
    app.config['MAIL_DEFAULT_SENDER'] = 'schoolstudentstuff@gmail.com'  # Set default sender
    
    db.init_app(app)

    migrate = Migrate(app, db)
    
    
    # Initialize mail only if Flask-Mail is installed
    try:
        from flask_mail import Mail
        global mail
        mail = Mail(app)
    except ImportError:
        app.logger.warning("Flask-Mail not installed. Email functionality will be disabled.")
    
    from .views import views
    from .auth import auth

    app.register_blueprint(views, url_prefix='/')
    app.register_blueprint(auth, url_prefix='/')

    from .models import User, Note

    with app.app_context():
        db.create_all()

    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.init_app(app)

    # Add custom Jinja filter for parsing JSON
    @app.template_filter('parse_json')
    def parse_json_filter(value):
        try:
            return json.loads(value)
        except (ValueError, TypeError):
            return {}

    @login_manager.user_loader
    def load_user(id):
        return User.query.get(int(id))

    return app


def create_database(app):
    if not path.exists('website/' + DB_NAME):
        db.create_all(app=app)
        print('Created Database!')
