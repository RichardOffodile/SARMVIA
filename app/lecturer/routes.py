from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.lecturer import lecturer
from app.utils import role_required
from app.extensions import db
from app.models.user import User
from app.models.course import Course
from app.models.semester import Semester, Session
from app.models.registration import CourseRegistration
from app.models.result import Result
from datetime import datetime


# ─── DASHBOARD ───────────────────────────────────────────────
@lecturer.route('/dashboard')
@login_required
@role_required('lecturer')
def dashboard():
    current_semester = Semester.query.filter_by(is_current=True).first()
    current_session  = Session.query.filter_by(is_current=True).first()

    # Courses this lecturer teaches
    my_courses = current_user.courses_taught

    # Count total students across all their courses this semester
    total_students = 0
    ungraded_count = 0

    if current_semester:
        for course in my_courses:
            regs = CourseRegistration.query.filter_by(
                course_id=course.id,
                semester_id=current_semester.id
            ).all()
            total_students += len(regs)

            for reg in regs:
                result = Result.query.filter_by(
                    student_id=reg.student_id,
                    course_id=course.id,
                    semester_id=current_semester.id
                ).first()
                if not result or not result.is_graded:
                    ungraded_count += 1

    return render_template('lecturer/dashboard.html',
        current_semester=current_semester,
        current_session=current_session,
        my_courses=my_courses,
        total_students=total_students,
        ungraded_count=ungraded_count
    )


# ─── MY COURSES ──────────────────────────────────────────────
@lecturer.route('/courses')
@login_required
@role_required('lecturer')
def courses():
    current_semester = Semester.query.filter_by(is_current=True).first()
    my_courses = current_user.courses_taught

    course_data = []
    for course in my_courses:
        registered = 0
        graded     = 0
        if current_semester:
            regs = CourseRegistration.query.filter_by(
                course_id=course.id,
                semester_id=current_semester.id
            ).all()
            registered = len(regs)
            for reg in regs:
                result = Result.query.filter_by(
                    student_id=reg.student_id,
                    course_id=course.id,
                    semester_id=current_semester.id
                ).first()
                if result and result.is_graded:
                    graded += 1

        course_data.append({
            'course': course,
            'registered': registered,
            'graded': graded
        })

    return render_template('lecturer/courses.html',
        course_data=course_data,
        current_semester=current_semester
    )


# ─── STUDENTS PER COURSE ─────────────────────────────────────
@lecturer.route('/courses/<int:course_id>/students')
@login_required
@role_required('lecturer')
def course_students(course_id):
    course = Course.query.get_or_404(course_id)

    # Make sure this lecturer teaches this course
    if current_user not in course.lecturers:
        flash('Access denied.', 'danger')
        return redirect(url_for('lecturer.courses'))

    current_semester = Semester.query.filter_by(is_current=True).first()
    if not current_semester:
        flash('No active semester.', 'warning')
        return redirect(url_for('lecturer.courses'))

    registrations = CourseRegistration.query.filter_by(
        course_id=course.id,
        semester_id=current_semester.id
    ).all()

    student_data = []
    for reg in registrations:
        result = Result.query.filter_by(
            student_id=reg.student_id,
            course_id=course.id,
            semester_id=current_semester.id
        ).first()
        student_data.append({
            'student': reg.student,
            'result': result
        })

    return render_template('lecturer/course_students.html',
        course=course,
        student_data=student_data,
        current_semester=current_semester
    )


# ─── GRADE A STUDENT ─────────────────────────────────────────
@lecturer.route('/courses/<int:course_id>/grade/<int:student_id>', methods=['GET', 'POST'])
@login_required
@role_required('lecturer')
def grade_student(course_id, student_id):
    course  = Course.query.get_or_404(course_id)
    student = User.query.get_or_404(student_id)

    # Security checks
    if current_user not in course.lecturers:
        flash('Access denied.', 'danger')
        return redirect(url_for('lecturer.courses'))

    current_semester = Semester.query.filter_by(is_current=True).first()
    if not current_semester:
        flash('No active semester.', 'warning')
        return redirect(url_for('lecturer.courses'))

    # Check student is registered for this course
    reg = CourseRegistration.query.filter_by(
        student_id=student_id,
        course_id=course_id,
        semester_id=current_semester.id
    ).first()
    if not reg:
        flash('This student is not registered for this course.', 'danger')
        return redirect(url_for('lecturer.course_students', course_id=course_id))

    # Get or create result
    result = Result.query.filter_by(
        student_id=student_id,
        course_id=course_id,
        semester_id=current_semester.id
    ).first()

    # Block editing if already dept or super approved
    if result and result.approval_status in ['dept_approved', 'super_approved']:
        flash('This result has already been approved and cannot be edited.', 'warning')
        return redirect(url_for('lecturer.course_students', course_id=course_id))

    if request.method == 'POST':
        ca_score   = request.form.get('ca_score')
        exam_score = request.form.get('exam_score')

        try:
            ca_score   = float(ca_score)
            exam_score = float(exam_score)
        except (ValueError, TypeError):
            flash('Please enter valid scores.', 'danger')
            return redirect(url_for('lecturer.grade_student', course_id=course_id, student_id=student_id))

        if not (0 <= ca_score <= 40):
            flash('CA score must be between 0 and 40.', 'danger')
            return redirect(url_for('lecturer.grade_student', course_id=course_id, student_id=student_id))

        if not (0 <= exam_score <= 60):
            flash('Exam score must be between 0 and 60.', 'danger')
            return redirect(url_for('lecturer.grade_student', course_id=course_id, student_id=student_id))

        if not result:
            result = Result(
                student_id=student_id,
                course_id=course_id,
                semester_id=current_semester.id,
                lecturer_id=current_user.id
            )
            db.session.add(result)

        result.ca_score    = ca_score
        result.exam_score  = exam_score
        result.total_score = ca_score + exam_score
        result.is_graded   = True
        result.graded_at   = datetime.utcnow()
        result.compute_grade()

        db.session.commit()
        flash(f'Grade saved for {student.full_name} — {result.grade} ({result.total_score})', 'success')
        return redirect(url_for('lecturer.course_students', course_id=course_id))

    return render_template('lecturer/grade_student.html',
        course=course,
        student=student,
        result=result
    )