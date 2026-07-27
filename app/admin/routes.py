from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.admin import admin
from app.utils import role_required
from app.extensions import db, bcrypt
from app.models.user import User, Department
from app.models.course import Course
from app.models.semester import Session, Semester
from app.models.registration import CourseRegistration
from app.models.result import Result
from app.utils import is_student_fully_graded
from datetime import datetime

# ─── DASHBOARD ───────────────────────────────────────────────
@admin.route('/dashboard')
@login_required
@role_required('super_admin')
def dashboard():
    from app.models.notification import Notification

    total_students    = User.query.filter_by(role='student').count()
    total_lecturers   = User.query.filter_by(role='lecturer').count()
    total_dept_admins = User.query.filter_by(role='dept_admin').count()
    total_departments = Department.query.count()
    current_session   = Session.query.filter_by(is_current=True).first()
    current_semester  = Semester.query.filter_by(is_current=True).first()

    notifications = Notification.query.filter_by(
        user_id=current_user.id
    ).order_by(Notification.created_at.desc()).limit(20).all()

    unread_count = Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).count()

    return render_template('admin/dashboard.html',
        total_students=total_students,
        total_lecturers=total_lecturers,
        total_dept_admins=total_dept_admins,
        total_departments=total_departments,
        current_session=current_session,
        current_semester=current_semester,
        notifications=notifications,
        unread_count=unread_count
    )


# ─── DEPARTMENTS ─────────────────────────────────────────────
@admin.route('/departments')
@login_required
@role_required('super_admin')
def departments():
    search = request.args.get('search', '').strip()
    query  = Department.query

    if search:
        query = query.filter(
            db.or_(
                Department.name.ilike(f'%{search}%'),
                Department.code.ilike(f'%{search}%'),
                Department.faculty.ilike(f'%{search}%')
            )
        )

    all_departments = query.order_by(Department.name).all()
    return render_template('admin/departments.html',
        departments=all_departments,
        search=search
    )


@admin.route('/departments/add', methods=['GET', 'POST'])
@login_required
@role_required('super_admin')
def add_department():
    if request.method == 'POST':
        name    = request.form.get('name', '').strip()
        code    = request.form.get('code', '').strip().upper()
        faculty = request.form.get('faculty', '').strip()

        if not name or not code or not faculty:
            flash('All fields are required.', 'danger')
            return redirect(url_for('admin.add_department'))

        if Department.query.filter_by(code=code).first():
            flash('A department with that code already exists.', 'danger')
            return redirect(url_for('admin.add_department'))

        dept = Department(name=name, code=code, faculty=faculty)
        db.session.add(dept)
        db.session.commit()
        flash(f'Department {name} created successfully.', 'success')
        return redirect(url_for('admin.departments'))

    return render_template('admin/add_department.html')


@admin.route('/departments/edit/<int:dept_id>', methods=['GET', 'POST'])
@login_required
@role_required('super_admin')
def edit_department(dept_id):
    dept = Department.query.get_or_404(dept_id)

    if request.method == 'POST':
        dept.name    = request.form.get('name', '').strip()
        dept.code    = request.form.get('code', '').strip().upper()
        dept.faculty = request.form.get('faculty', '').strip()
        db.session.commit()
        flash('Department updated.', 'success')
        return redirect(url_for('admin.departments'))

    return render_template('admin/edit_department.html', dept=dept)


# ─── USERS ───────────────────────────────────────────────────
@admin.route('/users')
@login_required
@role_required('super_admin')
def users():
    role   = request.args.get('role', 'all')
    search = request.args.get('search', '').strip()
    query  = User.query.filter(User.role.in_(['dept_admin', 'lecturer']))

    if role != 'all':
        query = query.filter_by(role=role)

    if search:
        query = query.filter(
            db.or_(
                User.full_name.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%'),
                User.staff_id.ilike(f'%{search}%')
            )
        )

    all_users = query.order_by(User.full_name).all()
    return render_template('admin/users.html',
        users=all_users,
        active_role=role,
        search=search
    )

@admin.route('/users/add', methods=['GET', 'POST'])
@login_required
@role_required('super_admin')
def add_user():
    import secrets
    from app.utils_mail import generate_staff_id, send_staff_credentials

    departments = Department.query.order_by(Department.name).all()

    if request.method == 'POST':
        full_name     = request.form.get('full_name', '').strip()
        email         = request.form.get('email', '').strip().lower()
        role          = request.form.get('role', '').strip()
        department_id = request.form.get('department_id')
        password      = secrets.token_hex(32)

        if not full_name or not email or not role:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('admin.add_user'))

        if User.query.filter_by(email=email).first():
            flash('A user with that email already exists.', 'danger')
            return redirect(url_for('admin.add_user'))

        # Auto-generate unique staff ID
        staff_id = generate_staff_id()
        while User.query.filter_by(staff_id=staff_id).first():
            staff_id = generate_staff_id()

        hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
        user = User(
            full_name=full_name,
            email=email,
            password=hashed_pw,
            role=role,
            department_id=int(department_id) if department_id else None,
            staff_id=staff_id
        )
        db.session.add(user)
        db.session.commit()

        try:
            send_staff_credentials(email, full_name, role, staff_id)
            flash(f'User {full_name} created. Staff ID sent to {email}.', 'success')
        except Exception as e:
            flash(f'User {full_name} created successfully. Email notification failed: {str(e)}', 'warning')

        return redirect(url_for('admin.users'))

    return render_template('admin/add_user.html', departments=departments)


@admin.route('/users/edit/<int:user_id>', methods=['GET', 'POST'])
@login_required
@role_required('super_admin')
def edit_user(user_id):
    user        = User.query.get_or_404(user_id)
    departments = Department.query.order_by(Department.name).all()

    if request.method == 'POST':
        user.full_name     = request.form.get('full_name', '').strip()
        user.email         = request.form.get('email', '').strip().lower()
        user.role          = request.form.get('role', '').strip()
        user.department_id = request.form.get('department_id') or None
        user.matric_number = request.form.get('matric_number', '').strip() or None
        user.staff_id      = request.form.get('staff_id', '').strip() or None
        level              = request.form.get('level')
        user.level         = int(level) if level else None

        new_password = request.form.get('password', '').strip()
        if new_password:
            user.password = bcrypt.generate_password_hash(new_password).decode('utf-8')

        db.session.commit()
        flash('User updated successfully.', 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/edit_user.html', user=user, departments=departments)


@admin.route('/users/toggle/<int:user_id>')
@login_required
@role_required('super_admin')
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    status = 'activated' if user.is_active else 'deactivated'
    flash(f'{user.full_name} has been {status}.', 'success')
    return redirect(url_for('admin.users'))


# ─── SESSIONS & SEMESTERS ────────────────────────────────────
@admin.route('/sessions')
@login_required
@role_required('super_admin')
def sessions():
    search      = request.args.get('search', '').strip()
    query       = Session.query

    if search:
        query = query.filter(Session.name.ilike(f'%{search}%'))

    all_sessions = query.order_by(Session.name.desc()).all()
    return render_template('admin/sessions.html',
        sessions=all_sessions,
        search=search
    )


@admin.route('/sessions/add', methods=['GET', 'POST'])
@login_required
@role_required('super_admin')
def add_session():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()  # e.g. 2024/2025

        if not name:
            flash('Session name is required.', 'danger')
            return redirect(url_for('admin.add_session'))

        if Session.query.filter_by(name=name).first():
            flash('That session already exists.', 'danger')
            return redirect(url_for('admin.add_session'))

        session = Session(name=name)
        db.session.add(session)
        db.session.flush()

        # Auto-create First and Second semester for this session
        first  = Semester(session_id=session.id, name='First')
        second = Semester(session_id=session.id, name='Second')
        db.session.add_all([first, second])
        db.session.commit()
        flash(f'Session {name} created with First and Second semesters.', 'success')
        return redirect(url_for('admin.sessions'))

    return render_template('admin/add_session.html')


@admin.route('/sessions/set-current/<int:session_id>')
@login_required
@role_required('super_admin')
def set_current_session(session_id):
    # Unset all current sessions
    Session.query.update({'is_current': False})
    Semester.query.update({'is_current': False, 'is_open': False})

    session = Session.query.get_or_404(session_id)
    session.is_current = True
    db.session.commit()
    flash(f'{session.name} is now the current session.', 'success')
    return redirect(url_for('admin.sessions'))


@admin.route('/sessions/set-semester/<int:semester_id>')
@login_required
@role_required('super_admin')
def set_current_semester(semester_id):
    # Unset all current semesters
    Semester.query.update({'is_current': False, 'is_open': False})

    semester = Semester.query.get_or_404(semester_id)
    semester.is_current = True
    semester.is_open    = True
    db.session.commit()
    flash(f'{semester.session.name} {semester.name} Semester is now active and open.', 'success')
    return redirect(url_for('admin.sessions'))


@admin.route('/sessions/close-semester/<int:semester_id>')
@login_required
@role_required('super_admin')
def close_semester(semester_id):
    semester = Semester.query.get_or_404(semester_id)
    semester.is_open = False
    db.session.commit()
    flash(f'{semester.name} Semester has been closed.', 'success')
    return redirect(url_for('admin.sessions'))

# ─── RESULT APPROVAL (SUPER ADMIN) ───────────────────────────
@admin.route('/results')
@login_required
@role_required('super_admin')
def results():
    current_semester = Semester.query.filter_by(is_current=True).first()

    if not current_semester:
        flash('No active semester found.', 'warning')
        return redirect(url_for('admin.dashboard'))

    departments = Department.query.all()
    dept_data   = []

    for dept in departments:
        students = User.query.filter_by(role='student', department_id=dept.id).all()

        ready    = []
        approved = []
        not_ready = []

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
                continue

            if first_result.approval_status == 'super_approved':
                approved.append(student)
            elif first_result.approval_status == 'dept_approved':
                ready.append(student)
            else:
                not_ready.append(student)

        dept_data.append({
            'dept': dept,
            'ready': ready,
            'approved': approved,
            'not_ready': not_ready
        })

    return render_template('admin/results.html',
        dept_data=dept_data,
        current_semester=current_semester
    )


@admin.route('/results/approve', methods=['POST'])
@login_required
@role_required('super_admin')
def approve_results():
    current_semester = Semester.query.filter_by(is_current=True).first()
    dept_ids         = request.form.getlist('dept_ids')

    if not dept_ids:
        flash('No departments selected.', 'warning')
        return redirect(url_for('admin.results'))

    approved_count = 0
    for did in dept_ids:
        dept     = Department.query.get(int(did))
        students = User.query.filter_by(role='student', department_id=dept.id).all()

        for student in students:
            results = Result.query.filter_by(
                student_id=student.id,
                semester_id=current_semester.id,
                approval_status='dept_approved'
            ).all()

            for result in results:
                result.approval_status   = 'super_approved'
                result.super_approved_by = current_user.id
                result.super_approved_at = datetime.utcnow()

            if results:
                approved_count += 1

    db.session.commit()
    flash(f'Results approved for {len(dept_ids)} department(s). Students can now view their results.', 'success')
    return redirect(url_for('admin.results'))

@admin.route('/analytics')
@login_required
@role_required('super_admin')
def analytics():
    current_semester = Semester.query.filter_by(is_current=True).first()
    current_session  = Session.query.filter_by(is_current=True).first()
    departments      = Department.query.all()
    all_sessions     = Session.query.order_by(Session.name.desc()).all()

    # Filters
    filter_dept    = request.args.get('dept_id')
    filter_faculty = request.args.get('faculty')
    filter_session = request.args.get('session_id')
    filter_level   = request.args.get('level')

    # Overall stats
    total_students  = User.query.filter_by(role='student').count()
    total_lecturers = User.query.filter_by(role='lecturer').count()
    total_courses   = Course.query.filter_by(is_active=True).count()

    # Grade distribution
    grade_distribution = {'A': 0, 'B': 0, 'C': 0, 'D': 0, 'E': 0, 'F': 0}
    all_results = Result.query.filter_by(approval_status='super_approved').all()
    for result in all_results:
        if result.grade in grade_distribution:
            grade_distribution[result.grade] += 1

    # Department performance
    dept_performance = []
    for dept in departments:
        # Apply faculty filter
        if filter_faculty and dept.faculty != filter_faculty:
            continue
        if filter_dept and str(dept.id) != filter_dept:
            continue

        students = User.query.filter_by(role='student', department_id=dept.id).all()
        if not students:
            continue

        dept_results = []
        for student in students:
            results = Result.query.filter_by(
                student_id=student.id,
                approval_status='super_approved'
            ).all()
            dept_results.extend(results)

        if not dept_results:
            continue

        total_units    = sum(r.course.credit_load for r in dept_results)
        total_weighted = sum(r.grade_point * r.course.credit_load for r in dept_results)
        avg_cgpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

        approved_count = 0
        pending_count  = 0
        if current_semester:
            for student in students:
                first_result = Result.query.filter_by(
                    student_id=student.id,
                    semester_id=current_semester.id
                ).first()
                if not first_result:
                    continue
                if first_result.approval_status == 'super_approved':
                    approved_count += 1
                else:
                    pending_count += 1

        dept_performance.append({
            'dept': dept,
            'avg_cgpa': avg_cgpa,
            'total_students': len(students),
            'approved_count': approved_count,
            'pending_count': pending_count
        })

    dept_performance.sort(key=lambda x: x['avg_cgpa'], reverse=True)

    # Student rankings — Session → Faculty → Department → Level → CGPA
    student_query = User.query.filter_by(role='student')
    if filter_dept:
        student_query = student_query.filter_by(department_id=int(filter_dept))

    if filter_level:
        student_query = student_query.filter_by(level=int(filter_level))
    all_students = student_query.all()

    student_rankings = []
    for student in all_students:
        if not student.department:
            continue

        # Apply faculty filter
        if filter_faculty and student.department.faculty != filter_faculty:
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

        # Get session name for sorting
        session_name = ''
        if filter_session:
            session_obj = Session.query.get(int(filter_session))
            session_name = session_obj.name if session_obj else ''
        else:
            session_name = current_session.name if current_session else ''

        student_rankings.append({
            'student': student,
            'cgpa': cgpa,
            'faculty': student.department.faculty,
            'dept_name': student.department.name,
            'level': student.level or 0,
            'session': session_name
        })

    # Sort: Session → Faculty → Department → Level → CGPA desc
    student_rankings.sort(key=lambda x: (
        x['session'],
        x['faculty'],
        x['dept_name'],
        x['level'],
        -x['cgpa']
    ))

    # Get unique faculties for filter dropdown
    faculties = list(set(d.faculty for d in departments))
    faculties.sort()

    return render_template('admin/analytics.html',
        current_semester=current_semester,
        current_session=current_session,
        total_students=total_students,
        total_lecturers=total_lecturers,
        total_courses=total_courses,
        grade_distribution=grade_distribution,
        dept_performance=dept_performance,
        student_rankings=student_rankings,
        departments=departments,
        all_sessions=all_sessions,
        faculties=faculties,
        filter_dept=filter_dept,
        filter_faculty=filter_faculty,
        filter_session=filter_session,
        filter_level=filter_level
    )

# ─── COURSES ───────────────────────────

@admin.route('/courses')
@login_required
@role_required('super_admin')
def courses():
    all_courses = Course.query.order_by(Course.level, Course.code).all()
    return render_template('admin/courses.html', courses=all_courses)

# ─── NOTIFICATIONS ───────────────────────────

@admin.route('/notifications/mark-read')
@login_required
@role_required('super_admin')
def mark_notifications_read():
    from app.models.notification import Notification
    Notification.query.filter_by(
        user_id=current_user.id, is_read=False
    ).update({'is_read': True})
    db.session.commit()
    return redirect(url_for('admin.dashboard'))