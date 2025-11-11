from flask_login import UserMixin
from sqlalchemy.sql import func
from time import time
import jwt
from datetime import datetime, timedelta
from flask import current_app
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Text
from .extensions  import db




class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True)
    password = db.Column(db.String(150))
    first_name = db.Column(db.String(150))
    role = db.Column(db.String(20), default='employee')  # New field for user role
    manager_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)  # Reference to manager
    subordinates = db.relationship('User', backref=db.backref('manager', remote_side=[id]))  # Relationship to managed users
    notes = db.relationship('Note')
    first_login = db.Column(db.Boolean, default=True)  # Flag for first login
    date_created = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def is_admin(self):
        return self.role == "admin"
    
    @property
    def is_manager(self):
        return self.role in ["manager", "admin"]


    
    def get_reset_token(self, expires_in=600):
        """Generate a JWT token for password reset"""
        payload = {
            'reset_password': self.id,
            'exp': time() + expires_in
        }
        return jwt.encode(
            payload,
            current_app.config['SECRET_KEY'],
            algorithm='HS256'
        )
    
    @staticmethod
    def verify_reset_token(token):
        """Verify the reset token"""
        try:
            id = jwt.decode(
                token,
                current_app.config['SECRET_KEY'],
                algorithms=['HS256']
            )['reset_password']
        except:
            return None
        return User.query.get(id)

class Note(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.String(10000))
    date = db.Column(db.DateTime(timezone=True), default=func.now())
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))

    def __repr__(self):
        return '<Note %r>' % self.data

class RequestType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    approval_levels = db.Column(db.Integer)
    details = db.Column(db.String(255), nullable=True)  # New details field

    def __repr__(self):
        return f'<RequestType {self.name}>'

class Request(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Employee who submitted
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Pending')  # 'Pending', 'Approved', 'Rejected'
    denial_reason = db.Column(db.Text, nullable=True)  # Optional reason for denial
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    request_type = db.Column(db.String(50), nullable=False)

    # New field for manager who handled the request
    manager_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('requests', lazy=True))
    manager = db.relationship('User', foreign_keys=[manager_id], backref=db.backref('handled_requests', lazy=True))

    approval_stage = db.Column(db.Integer, default=1)  # 1 = manager, 2 = manager's manager
    current_approver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    current_approver = db.relationship('User', foreign_keys=[current_approver_id])
    
    approval_history = db.Column(Text, default="[]")  # JSON log of actions

def add_approval_entry(self, approver_name, action):
    history = json.loads(self.approval_history)
    history.append({
        'approver': approver_name,
        'action': action,
        'timestamp': datetime.utcnow().isoformat()
    })
    self.approval_history = json.dumps(history)


    

    
