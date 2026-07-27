from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.dept_admin import dept_admin
from app.utils import role_required, notify_super_admins, is_student_fully_graded, get_ungraded_courses
from app.extensions import db, bcrypt
from app.models.user import User, Department
from app.models.course import Course
from app.models.semester import Semester, Session
from app.models.registration import CourseRegistration
from app.models.result import Result
from datetime import datetime
from app.extensions import db, bcrypt


# ─── DASHBOARD ───────────────────────────────────────────────
@dept_admin.route('/dashboard')
@login_required
@role_required('dept_admin')
def dashboard():
    dept = Department.query.get(current_user.department_id)
    total_students  = User.query.filter_by(role='student', department_id=dept.id).count()
    total_courses   = Course.query.filter_by(department_id=dept.id, is_active=True).count()
    current_semester = Semester.query.filter_by(is_current=True).first()
    current_session  = Session.query.filter_by(is_current=True).first()

    # Students ready for dept approval
    ready_count = 0
    if current_semester:
        students = User.query.filter_by(role='student', department_id=dept.id).all()
        for student in students:
            if is_student_fully_graded(student.id, current_semester.id):
                first_result = Result.query.filter_by(
                    student_id=student.id,
                    semester_id=current_semester.id,
                    approval_status='pending'
                ).first()
                if first_result:
                    ready_count += 1

    return render_template('dept_admin/dashboard.html',
        dept=dept,
        total_students=total_students,
        total_courses=total_courses,
        current_semester=current_semester,
        current_session=current_session,
        ready_count=ready_count
    )


# ─── STUDENT MANAGEMENT ──────────────────────────────────────
@dept_admin.route('/students')
@login_required
@role_required('dept_admin')
def students():
    dept   = Department.query.get(current_user.department_id)
    search = request.args.get('search', '').strip()
    query  = User.query.filter_by(role='student', department_id=dept.id)

    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f'%{search}%'),
                User.matric_number.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%')
            )
        )

    all_students = query.order_by(User.full_name).all()
    return render_template('dept_admin/students.html',
        students=all_students,
        dept=dept,
        search=search
    )

@dept_admin.route('/students/add', methods=['GET', 'POST'])
@login_required
@role_required('dept_admin')
def add_student():
    dept = Department.query.get(current_user.department_id)

    if request.method == 'POST':
        import secrets
        full_name     = request.form.get('full_name', '').strip()
        email         = request.form.get('email', '').strip().lower()
        matric_number = request.form.get('matric_number', '').strip()
        level         = request.form.get('level')

        password = secrets.token_hex(32)

        if not full_name or not email or not matric_number or not level:
            flash('All fields are required.', 'danger')
            return redirect(url_for('dept_admin.add_student'))

        if User.query.filter_by(email=email).first():
            flash('A user with that email already exists.', 'danger')
            return redirect(url_for('dept_admin.add_student'))

        if User.query.filter_by(matric_number=matric_number).first():
            flash('A student with that matric number already exists.', 'danger')
            return redirect(url_for('dept_admin.add_student'))

        from app.utils_mail import generate_access_code, send_student_credentials

        access_code = generate_access_code()
        while User.query.filter_by(access_code=access_code).first():
            access_code = generate_access_code()

        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        student = User(
            full_name=full_name,
            email=email,
            password=hashed_pw,
            role='student',
            department_id=dept.id,
            matric_number=matric_number,
            level=int(level),
            access_code=access_code
        )
        db.session.add(student)
        db.session.commit()

        try:
            send_student_credentials(email, full_name, access_code)
            flash(f'Student {full_name} added. Access code sent to {email}.', 'success')
        except Exception as e:
            flash(f'Student {full_name} created successfully. Email notification failed: {str(e)}', 'warning')

        return redirect(url_for('dept_admin.students'))

    return render_template('dept_admin/add_student.html', dept=dept)


@dept_admin.route('/students/edit/<int:student_id>', methods=['GET', 'POST'])
@login_required
@role_required('dept_admin')
def edit_student(student_id):
    student = User.query.get_or_404(student_id)
    dept    = Department.query.get(current_user.department_id)

    # Ensure student belongs to this dept admin's department
    if student.department_id != dept.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dept_admin.students'))

    if request.method == 'POST':
        student.full_name     = request.form.get('full_name', '').strip()
        student.email         = request.form.get('email', '').strip().lower()
        student.matric_number = request.form.get('matric_number', '').strip()
        student.level         = int(request.form.get('level', student.level))

        new_password = request.form.get('password', '').strip()
        if new_password:
            student.password = bcrypt.generate_password_hash(new_password).decode('utf-8')

        db.session.commit()
        flash('Student updated successfully.', 'success')
        return redirect(url_for('dept_admin.students'))

    return render_template('dept_admin/edit_student.html', student=student, dept=dept)

@dept_admin.route('/students/toggle/<int:student_id>')
@login_required
@role_required('dept_admin')
def toggle_student(student_id):
    student = User.query.get_or_404(student_id)
    dept    = Department.query.get(current_user.department_id)

    if student.department_id != dept.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dept_admin.students'))

    student.is_active = not student.is_active
    db.session.commit()
    status = 'activated' if student.is_active else 'deactivated'
    flash(f'{student.full_name} has been {status}.', 'success')
    return redirect(url_for('dept_admin.students'))


# ─── COURSE MANAGEMENT ───────────────────────────────────────
@dept_admin.route('/courses')
@login_required
@role_required('dept_admin')
def courses():
    dept   = Department.query.get(current_user.department_id)
    search = request.args.get('search', '').strip()
    query  = Course.query.filter_by(department_id=dept.id)

    if search:
        query = query.filter(
            db.or_(
                Course.code.ilike(f'%{search}%'),
                Course.title.ilike(f'%{search}%')
            )
        )

    all_courses = query.order_by(Course.level, Course.code).all()
    return render_template('dept_admin/courses.html',
        courses=all_courses,
        dept=dept,
        search=search
    )

@dept_admin.route('/courses/add', methods=['GET', 'POST'])
@login_required
@role_required('dept_admin')
def add_course():
    dept      = Department.query.get(current_user.department_id)
    lecturers = User.query.filter_by(
        role='lecturer', department_id=dept.id, is_active=True
    ).order_by(User.full_name).all()

    if request.method == 'POST':
        code        = request.form.get('code', '').strip().upper()
        title       = request.form.get('title', '').strip()
        credit_load = request.form.get('credit_load')
        level       = request.form.get('level')
        semester    = request.form.get('semester')
        lecturer_ids = request.form.getlist('lecturer_ids')

        if not code or not title or not credit_load or not level or not semester:
            flash('All fields are required.', 'danger')
            return redirect(url_for('dept_admin.add_course'))

        if Course.query.filter_by(code=code).first():
            flash('A course with that code already exists.', 'danger')
            return redirect(url_for('dept_admin.add_course'))

        course = Course(
            code=code,
            title=title,
            credit_load=int(credit_load),
            level=int(level),
            semester=semester,
            department_id=dept.id
        )

        for lid in lecturer_ids:
            lecturer = User.query.get(int(lid))
            if lecturer:
                course.lecturers.append(lecturer)

        db.session.add(course)
        db.session.commit()

        # Notify super admins
        notify_super_admins(
            sender_id=current_user.id,
            message=f'{current_user.full_name} ({dept.code}) added new course {code} — {title}'
        )

        flash(f'Course {code} created successfully.', 'success')
        return redirect(url_for('dept_admin.courses'))

    return render_template('dept_admin/add_course.html', dept=dept, lecturers=lecturers)


@dept_admin.route('/courses/edit/<int:course_id>', methods=['GET', 'POST'])
@login_required
@role_required('dept_admin')
def edit_course(course_id):
    course    = Course.query.get_or_404(course_id)
    dept      = Department.query.get(current_user.department_id)
    lecturers = User.query.filter_by(
        role='lecturer', department_id=dept.id, is_active=True
    ).order_by(User.full_name).all()

    if course.department_id != dept.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dept_admin.courses'))

    if request.method == 'POST':
        course.code        = request.form.get('code', '').strip().upper()
        course.title       = request.form.get('title', '').strip()
        course.credit_load = int(request.form.get('credit_load', 1))
        course.level       = int(request.form.get('level', 100))
        course.semester    = request.form.get('semester')

        lecturer_ids = request.form.getlist('lecturer_ids')
        course.lecturers = []
        for lid in lecturer_ids:
            lecturer = User.query.get(int(lid))
            if lecturer:
                course.lecturers.append(lecturer)

        db.session.commit()

        notify_super_admins(
            sender_id=current_user.id,
            message=f'{current_user.full_name} ({dept.code}) edited course {course.code} — {course.title}'
        )

        flash('Course updated successfully.', 'success')
        return redirect(url_for('dept_admin.courses'))

    return render_template('dept_admin/edit_course.html', course=course, dept=dept, lecturers=lecturers)


@dept_admin.route('/courses/toggle/<int:course_id>')
@login_required
@role_required('dept_admin')
def toggle_course(course_id):
    course = Course.query.get_or_404(course_id)
    dept   = Department.query.get(current_user.department_id)

    if course.department_id != dept.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('dept_admin.courses'))

    course.is_active = not course.is_active
    db.session.commit()
    status = 'activated' if course.is_active else 'deactivated'

    notify_super_admins(
        sender_id=current_user.id,
        message=f'{current_user.full_name} ({dept.code}) {status} course {course.code}'
    )

    flash(f'{course.code} has been {status}.', 'success')
    return redirect(url_for('dept_admin.courses'))


# ─── RESULT APPROVAL ─────────────────────────────────────────
@dept_admin.route('/results')
@login_required
@role_required('dept_admin')
def results():
    dept             = Department.query.get(current_user.department_id)
    current_semester = Semester.query.filter_by(is_current=True).first()

    if not current_semester:
        flash('No active semester found.', 'warning')
        return redirect(url_for('dept_admin.dashboard'))

    students = User.query.filter_by(role='student', department_id=dept.id).all()

    ready    = []  # fully graded, pending dept approval
    not_ready = [] # not fully graded yet
    approved  = [] # already dept approved

    for student in students:
        regs = CourseRegistration.query.filter_by(
            student_id=student.id,
            semester_id=current_semester.id
        ).all()

        if not regs:
            continue

        first_result = Result.query.filter_by(
            student_id=student.id,
            semester_id=current_semester.id
        ).first()

        # Already dept approved or super approved
        if first_result and first_result.approval_status in ['dept_approved', 'super_approved']:
            approved.append(student)
        elif is_student_fully_graded(student.id, current_semester.id):
            ready.append(student)
        else:
            ungraded = get_ungraded_courses(student.id, current_semester.id)
            not_ready.append({'student': student, 'ungraded': ungraded})

    return render_template('dept_admin/results.html',
        dept=dept,
        current_semester=current_semester,
        ready=ready,
        not_ready=not_ready,
        approved=approved
    )


@dept_admin.route('/results/approve', methods=['POST'])
@login_required
@role_required('dept_admin')
def approve_results():
    dept             = Department.query.get(current_user.department_id)
    current_semester = Semester.query.filter_by(is_current=True).first()
    student_ids      = request.form.getlist('student_ids')

    if not student_ids:
        flash('No students selected.', 'warning')
        return redirect(url_for('dept_admin.results'))

    approved_count = 0
    for sid in student_ids:
        student = User.query.get(int(sid))
        if not student or student.department_id != dept.id:
            continue

        if not is_student_fully_graded(student.id, current_semester.id):
            continue

        # Approve all results for this student this semester
        results = Result.query.filter_by(
            student_id=student.id,
            semester_id=current_semester.id,
            approval_status='pending'
        ).all()

        for result in results:
            result.approval_status  = 'dept_approved'
            result.dept_approved_by = current_user.id
            result.dept_approved_at = datetime.utcnow()

        approved_count += 1

    db.session.commit()
    flash(f'{approved_count} student result(s) submitted for super admin approval.', 'success')
    return redirect(url_for('dept_admin.results'))

@dept_admin.route('/analytics')
@login_required
@role_required('dept_admin')
def analytics():
    dept             = Department.query.get(current_user.department_id)
    current_semester = Semester.query.filter_by(is_current=True).first()
    all_sessions     = Session.query.order_by(Session.name.desc()).all()

    # Filters
    filter_session = request.args.get('session_id')
    filter_level   = request.args.get('level')

    students = User.query.filter_by(role='student', department_id=dept.id).all()
    total_students = len(students)
    total_courses  = Course.query.filter_by(department_id=dept.id, is_active=True).count()

    # Grade distribution
    grade_distribution = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0, 'F': 0}
    all_results = Result.query.join(User, Result.student_id == User.id).filter(
        User.department_id == dept.id,
        Result.approval_status == 'super_approved'
    ).all()
    for result in all_results:
        if result.grade in grade_distribution:
            grade_distribution[result.grade] += 1

    # Student performance with filters
    student_performance = []
    for student in students:
        # Apply level filter
        if filter_level and str(student.level) != filter_level:
            continue

        results_query = Result.query.filter_by(
            student_id=student.id,
            approval_status='super_approved'
        )

        # Apply session filter
        if filter_session:
            semester_ids = [s.id for s in Semester.query.filter_by(
                session_id=int(filter_session)
            ).all()]
            results_query = results_query.filter(Result.semester_id.in_(semester_ids))

        results = results_query.all()
        if not results:
            continue

        total_units    = sum(r.course.credit_load for r in results)
        total_weighted = sum(r.grade_point * r.course.credit_load for r in results)
        cgpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

        session_name = ''
        if filter_session:
            session_obj = Session.query.get(int(filter_session))
            session_name = session_obj.name if session_obj else ''

        student_performance.append({
            'student': student,
            'cgpa': cgpa,
            'level': student.level or 0,
            'session': session_name
        })

    # Sort: Session → Level → CGPA desc
    student_performance.sort(key=lambda x: (
        x['session'],
        x['level'],
        -x['cgpa']
    ))

    # Approval stats
    pending_count   = 0
    approved_count  = 0
    not_ready_count = 0
    if current_semester:
        for student in students:
            regs = CourseRegistration.query.filter_by(
                student_id=student.id,
                semester_id=current_semester.id
            ).all()
            if not regs:
                continue
            first_result = Result.query.filter_by(
                student_id=student.id,
                semester_id=current_semester.id
            ).first()
            if not first_result:
                not_ready_count += 1
            elif first_result.approval_status == 'super_approved':
                approved_count += 1
            elif first_result.approval_status == 'dept_approved':
                pending_count += 1
            else:
                not_ready_count += 1

    return render_template('dept_admin/analytics.html',
        dept=dept,
        current_semester=current_semester,
        total_students=total_students,
        total_courses=total_courses,
        grade_distribution=grade_distribution,
        student_performance=student_performance,
        pending_count=pending_count,
        approved_count=approved_count,
        not_ready_count=not_ready_count,
        all_sessions=all_sessions,
        filter_session=filter_session,
        filter_level=filter_level
    )