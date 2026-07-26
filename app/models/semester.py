from app.extensions import db
from datetime import datetime

class Session(db.Model):
    """Academic session e.g. 2024/2025"""
    __tablename__ = 'sessions'

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(20), nullable=False, unique=True)  # e.g. "2024/2025"
    is_current = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    semesters  = db.relationship('Semester', backref='session', lazy=True)

    def __repr__(self):
        return f'<Session {self.name}>'


class Semester(db.Model):
    """First or Second semester within a session"""
    __tablename__ = 'semesters'

    id         = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey('sessions.id'), nullable=False)
    name       = db.Column(db.String(20), nullable=False)   # "First" or "Second"
    is_current = db.Column(db.Boolean, default=False)
    is_open    = db.Column(db.Boolean, default=False)       # controls registration & grading
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    registrations = db.relationship('CourseRegistration', backref='semester', lazy=True)
    results        = db.relationship('Result', backref='semester', lazy=True)

    def __repr__(self):
        return f'<Semester {self.session.name} {self.name}>'
