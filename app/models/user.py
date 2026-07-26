from app.extensions import db, login_manager
from flask_login import UserMixin
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Department(db.Model):
    __tablename__ = 'departments'
    id           = db.Column(db.Integer, primary_key=True)
    name         = db.Column(db.String(100), nullable=False, unique=True)
    code         = db.Column(db.String(20), nullable=False, unique=True)
    faculty      = db.Column(db.String(100), nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    users        = db.relationship('User', backref='department', lazy=True)
    courses      = db.relationship('Course', backref='department', lazy=True)

    def __repr__(self):
        return f'<Department {self.code}>'


class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True)
    full_name     = db.Column(db.String(150), nullable=False)
    email         = db.Column(db.String(150), nullable=False, unique=True)
    password      = db.Column(db.String(255), nullable=False)

    # Role: super_admin | dept_admin | lecturer | student
    role          = db.Column(db.String(20), nullable=False, default='student')

    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Student-specific fields
    matric_number = db.Column(db.String(50), unique=True, nullable=True)
    level         = db.Column(db.Integer, nullable=True)
    access_code   = db.Column(db.String(20), unique=True, nullable=True)  # Student login code

    # Lecturer/Dept Admin specific
    staff_id      = db.Column(db.String(50), unique=True, nullable=True)  # Login credential

    def is_super_admin(self):
        return self.role == 'super_admin'

    def is_dept_admin(self):
        return self.role == 'dept_admin'

    def is_lecturer(self):
        return self.role == 'lecturer'

    def is_student(self):
        return self.role == 'student'

    def __repr__(self):
        return f'<User {self.email} [{self.role}]>'