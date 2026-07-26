from app.extensions import db
from datetime import datetime

# Association table: which lecturer teaches which course
lecturer_courses = db.Table('lecturer_courses',
    db.Column('lecturer_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('course_id',   db.Integer, db.ForeignKey('courses.id'), primary_key=True)
)

class Course(db.Model):
    __tablename__ = 'courses'

    id            = db.Column(db.Integer, primary_key=True)
    code          = db.Column(db.String(20), nullable=False, unique=True)   # e.g. COS 301
    title         = db.Column(db.String(200), nullable=False)
    credit_load   = db.Column(db.Integer, nullable=False)                   # e.g. 3
    level         = db.Column(db.Integer, nullable=False)                   # 100,200,300,400,500
    semester      = db.Column(db.String(10), nullable=False)                # "First" or "Second"
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=False)
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    # Lecturers assigned to this course
    lecturers     = db.relationship('User', secondary=lecturer_courses, backref='courses_taught', lazy=True)

    # Registrations for this course
    registrations = db.relationship('CourseRegistration', backref='course', lazy=True)

    def __repr__(self):
        return f'<Course {self.code}>'
