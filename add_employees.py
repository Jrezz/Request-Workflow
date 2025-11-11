from main import app
from website.extensions import db
from website.models import User
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt()

with app.app_context():
    employee1 = User(
        email="employee1@example.com",
        password=bcrypt.generate_password_hash("password123").decode('utf-8'),
        first_name="EmployeeOne",
        role="employee",
        manager_id=2
    )

    employee2 = User(
        email="employee2@example.com",
        password=bcrypt.generate_password_hash("password123").decode('utf-8'),
        first_name="EmployeeTwo",
        role="employee",
        manager_id=2
    )

    db.session.add(employee1)
    db.session.add(employee2)
    db.session.commit()
    print("Dummy employees added successfully!")
