from functools import wraps
from flask import abort
from flask_login import current_user
from app.extensions import db
from app.models.notification import Notification
from app.models.user import User

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def notify_super_admins(sender_id, message):
    """Send a notification to all super admins"""
    super_admins = User.query.filter_by(role='super_admin', is_active=True).all()
    for admin in super_admins:
        notification = Notification(
            user_id=admin.id,
            sender_id=sender_id,
            message=message
        )
        db.session.add(notification)
    db.session.commit()


def is_student_fully_graded(student_id, semester_id):
    """Returns True if all registered courses for a student are graded"""
    from app.models.registration import CourseRegistration
    from app.models.result import Result

    registrations = CourseRegistration.query.filter_by(
        student_id=student_id,
        semester_id=semester_id
    ).all()

    if not registrations:
        return False

    for reg in registrations:
        result = Result.query.filter_by(
            student_id=student_id,
            course_id=reg.course_id,
            semester_id=semester_id
        ).first()

        if not result or not result.is_graded:
            return False

    return True


def get_ungraded_courses(student_id, semester_id):
    """Returns list of ungraded courses with their assigned lecturers"""
    from app.models.registration import CourseRegistration
    from app.models.result import Result

    registrations = CourseRegistration.query.filter_by(
        student_id=student_id,
        semester_id=semester_id
    ).all()

    ungraded = []
    for reg in registrations:
        result = Result.query.filter_by(
            student_id=student_id,
            course_id=reg.course_id,
            semester_id=semester_id
        ).first()

        if not result or not result.is_graded:
            course = reg.course
            ungraded.append({
                'course_code': course.code,
                'course_title': course.title,
                'lecturers': [l.full_name for l in course.lecturers]
            })

    return ungraded