from app.extensions import db
from datetime import datetime

class Result(db.Model):
    __tablename__ = 'results'

    id             = db.Column(db.Integer, primary_key=True)
    student_id     = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id      = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    semester_id    = db.Column(db.Integer, db.ForeignKey('semesters.id'), nullable=False)
    lecturer_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # Score components
    ca_score       = db.Column(db.Float, nullable=True)
    exam_score     = db.Column(db.Float, nullable=True)
    total_score    = db.Column(db.Float, nullable=True)
    grade          = db.Column(db.String(5), nullable=True)
    grade_point    = db.Column(db.Float, nullable=True)

    # Grading state
    is_graded      = db.Column(db.Boolean, default=False)
    graded_at      = db.Column(db.DateTime, nullable=True)

    # Two-step approval
    # pending → dept_approved → super_approved
    approval_status   = db.Column(db.String(20), default='pending')

    dept_approved_by  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    dept_approved_at  = db.Column(db.DateTime, nullable=True)

    super_approved_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    super_approved_at = db.Column(db.DateTime, nullable=True)

    created_at     = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at     = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student       = db.relationship('User', foreign_keys=[student_id], backref='results')
    course        = db.relationship('Course', backref='results')
    lecturer      = db.relationship('User', foreign_keys=[lecturer_id])
    dept_approver = db.relationship('User', foreign_keys=[dept_approved_by])
    super_approver = db.relationship('User', foreign_keys=[super_approved_by])

    __table_args__ = (
        db.UniqueConstraint('student_id', 'course_id', 'semester_id', name='unique_result'),
    )

    def compute_grade(self):
        if self.total_score is None:
            return
        score = self.total_score
        if score >= 70:
            self.grade, self.grade_point = 'A', 5.0
        elif score >= 60:
            self.grade, self.grade_point = 'B', 4.0
        elif score >= 50:
            self.grade, self.grade_point = 'C', 3.0
        elif score >= 45:
            self.grade, self.grade_point = 'D', 2.0
        elif score >= 40:
            self.grade, self.grade_point = 'E', 1.0
        else:
            self.grade, self.grade_point = 'F', 0.0

    def is_visible_to_student(self):
        return self.approval_status == 'super_approved'

    def __repr__(self):
        return f'<Result student={self.student_id} course={self.course_id} grade={self.grade}>'