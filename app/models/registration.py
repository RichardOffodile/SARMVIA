from app.extensions import db
from datetime import datetime

class CourseRegistration(db.Model):
    """Records which student registered which course in which semester"""
    __tablename__ = 'course_registrations'

    id          = db.Column(db.Integer, primary_key=True)
    student_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id   = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    semester_id = db.Column(db.Integer, db.ForeignKey('semesters.id'), nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Prevent duplicate registration of same course in same semester
    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_id', 'semester_id', name='unique_registration'),
    )

    student = db.relationship('User', backref='registrations', foreign_keys=[student_id])

    def __repr__(self):
        return f'<Registration student={self.student_id} course={self.course_id} sem={self.semester_id}>'
