from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.student import student
from app.utils import role_required
from app.extensions import db
from app.models.course import Course
from app.models.semester import Semester, Session
from app.models.registration import CourseRegistration
from app.models.result import Result


# ─── DASHBOARD ───────────────────────────────────────────────
@student.route('/dashboard')
@login_required
@role_required('student')
def dashboard():
    current_semester = Semester.query.filter_by(is_current=True).first()
    current_session  = Session.query.filter_by(is_current=True).first()

    registered_courses = []
    total_credits      = 0
    has_approved_result = False

    if current_semester:
        regs = CourseRegistration.query.filter_by(
            student_id=current_user.id,
            semester_id=current_semester.id
        ).all()
        registered_courses = [reg.course for reg in regs]
        total_credits = sum(c.credit_load for c in registered_courses)

        # Check if results are fully approved
        if regs:
            results = Result.query.filter_by(
                student_id=current_user.id,
                semester_id=current_semester.id,
                approval_status='super_approved'
            ).all()
            has_approved_result = len(results) == len(regs)

    return render_template('student/dashboard.html',
        current_semester=current_semester,
        current_session=current_session,
        registered_courses=registered_courses,
        total_credits=total_credits,
        has_approved_result=has_approved_result
    )


# ─── COURSE REGISTRATION ─────────────────────────────────────
@student.route('/register-courses', methods=['GET', 'POST'])
@login_required
@role_required('student')
def register_courses():
    current_semester = Semester.query.filter_by(is_current=True).first()

    if not current_semester:
        flash('No active semester. Registration is closed.', 'warning')
        return redirect(url_for('student.dashboard'))

    if not current_semester.is_open:
        flash('Course registration is currently closed.', 'warning')
        return redirect(url_for('student.dashboard'))

    # Get already registered course IDs this semester
    existing_regs = CourseRegistration.query.filter_by(
        student_id=current_user.id,
        semester_id=current_semester.id
    ).all()
    registered_ids = [reg.course_id for reg in existing_regs]
    total_registered_credits = sum(reg.course.credit_load for reg in existing_regs)

    # Get available courses:
    # - From student's department
    # - Level <= student's level (no future levels)
    # - Active courses only
    # - Matching current semester (First/Second)
    available_courses = Course.query.filter(
        Course.department_id == current_user.department_id,
        Course.level <= current_user.level,
        Course.is_active == True,
        Course.semester == current_semester.name
    ).order_by(Course.level, Course.code).all()

    if request.method == 'POST':
        selected_ids = request.form.getlist('course_ids')

        if not selected_ids:
            flash('Please select at least one course.', 'warning')
            return redirect(url_for('student.register_courses'))

        # Calculate total credit load including already registered
        new_courses = []
        for cid in selected_ids:
            if int(cid) not in registered_ids:
                course = Course.query.get(int(cid))
                if course:
                    new_courses.append(course)

        new_credits = sum(c.credit_load for c in new_courses)
        total_after = total_registered_credits + new_credits

        if total_after > 24:
            flash(f'Total credit load would be {total_after}. Maximum is 24 units per semester.', 'danger')
            return redirect(url_for('student.register_courses'))

        # Register the new courses
        for course in new_courses:
            # Check if already registered in a previous semester (retake scenario)
            reg = CourseRegistration(
                student_id=current_user.id,
                course_id=course.id,
                semester_id=current_semester.id
            )
            db.session.add(reg)

        db.session.commit()
        flash(f'Successfully registered {len(new_courses)} course(s).', 'success')
        return redirect(url_for('student.dashboard'))

    return render_template('student/register_courses.html',
        available_courses=available_courses,
        registered_ids=registered_ids,
        total_registered_credits=total_registered_credits,
        current_semester=current_semester
    )


@student.route('/register-courses/drop/<int:course_id>')
@login_required
@role_required('student')
def drop_course(course_id):
    current_semester = Semester.query.filter_by(is_current=True).first()

    if not current_semester or not current_semester.is_open:
        flash('Course registration is closed. You cannot drop courses.', 'warning')
        return redirect(url_for('student.dashboard'))

    reg = CourseRegistration.query.filter_by(
        student_id=current_user.id,
        course_id=course_id,
        semester_id=current_semester.id
    ).first()

    if not reg:
        flash('You are not registered for this course.', 'danger')
        return redirect(url_for('student.register_courses'))

    # Don't allow dropping if already graded
    result = Result.query.filter_by(
        student_id=current_user.id,
        course_id=course_id,
        semester_id=current_semester.id
    ).first()

    if result and result.is_graded:
        flash('Cannot drop a course that has already been graded.', 'danger')
        return redirect(url_for('student.register_courses'))

    db.session.delete(reg)
    db.session.commit()
    flash('Course dropped successfully.', 'success')
    return redirect(url_for('student.register_courses'))


# ─── VIEW RESULTS ─────────────────────────────────────────────
@student.route('/results')
@login_required
@role_required('student')
def results():
    # Get all semesters where student has super_approved results
    approved_results = Result.query.filter_by(
        student_id=current_user.id,
        approval_status='super_approved'
    ).order_by(Result.semester_id).all()

    # Group results by semester
    semester_groups = {}
    for result in approved_results:
        sem = result.semester
        key = f'{sem.session.name} — {sem.name} Semester'
        if key not in semester_groups:
            semester_groups[key] = {
                'results': [],
                'total_units': 0,
                'weighted_points': 0.0
            }
        semester_groups[key]['results'].append(result)
        semester_groups[key]['total_units'] += result.course.credit_load
        semester_groups[key]['weighted_points'] += result.grade_point * result.course.credit_load

    # Compute GPA per semester
    for key in semester_groups:
        group = semester_groups[key]
        units = group['total_units']
        group['gpa'] = round(group['weighted_points'] / units, 2) if units > 0 else 0.0

    # Compute CGPA across all semesters
    total_units   = sum(g['total_units'] for g in semester_groups.values())
    total_weighted = sum(g['weighted_points'] for g in semester_groups.values())
    cgpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    return render_template('student/results.html',
        semester_groups=semester_groups,
        cgpa=cgpa,
        total_units=total_units
    )


# ─── TRANSCRIPT ───────────────────────────────────────────────
@student.route('/transcript')
@login_required
@role_required('student')
def transcript():
    approved_results = Result.query.filter_by(
        student_id=current_user.id,
        approval_status='super_approved'
    ).order_by(Result.semester_id).all()

    semester_groups = {}
    for result in approved_results:
        sem = result.semester
        key = f'{sem.session.name} — {sem.name} Semester'
        if key not in semester_groups:
            semester_groups[key] = {
                'results': [],
                'total_units': 0,
                'weighted_points': 0.0
            }
        semester_groups[key]['results'].append(result)
        semester_groups[key]['total_units'] += result.course.credit_load
        semester_groups[key]['weighted_points'] += result.grade_point * result.course.credit_load

    for key in semester_groups:
        group = semester_groups[key]
        units = group['total_units']
        group['gpa'] = round(group['weighted_points'] / units, 2) if units > 0 else 0.0

    total_units    = sum(g['total_units'] for g in semester_groups.values())
    total_weighted = sum(g['weighted_points'] for g in semester_groups.values())
    cgpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    return render_template('student/transcript.html',
        semester_groups=semester_groups,
        cgpa=cgpa,
        total_units=total_units,
        student=current_user
    )

# ─── CALCULATOR ───────────────────────────────────────────────
@student.route('/calculator')
@login_required
@role_required('student')
def calculator():
    # Get student's current CGPA and total units from approved results
    approved_results = Result.query.filter_by(
        student_id=current_user.id,
        approval_status='super_approved'
    ).all()

    total_units    = sum(r.course.credit_load for r in approved_results)
    total_weighted = sum(r.grade_point * r.course.credit_load for r in approved_results)
    current_cgpa   = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    return render_template('student/calculator.html',
        current_cgpa=current_cgpa,
        total_units=total_units
    )

import qrcode
import io
import base64
from flask import url_for

@student.route('/results/qr/<int:semester_id>')
@login_required
@role_required('student')
def semester_qr(semester_id):
    # Verify student has approved results for this semester
    results = Result.query.filter_by(
        student_id=current_user.id,
        semester_id=semester_id,
        approval_status='super_approved'
    ).all()

    if not results:
        flash('No approved results found for this semester.', 'warning')
        return redirect(url_for('student.results'))

    # Generate verification URL
    import os
    base_url = os.environ.get('RAILWAY_PUBLIC_DOMAIN', request.host)
    scheme   = 'https' if 'railway.app' in base_url else request.scheme
    verify_url = f"{scheme}://{base_url}/student/verify/semester/{current_user.matric_number}/{semester_id}"

    # Generate QR code
    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#c9a84c', back_color='#0a0a0a')

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    semester = Semester.query.get_or_404(semester_id)

    return render_template('student/semester_qr.html',
        qr_b64=qr_b64,
        verify_url=verify_url,
        semester=semester,
        student=current_user
    )


@student.route('/transcript/qr')
@login_required
@role_required('student')
def transcript_qr():
    results = Result.query.filter_by(
        student_id=current_user.id,
        approval_status='super_approved'
    ).all()

    if not results:
        flash('No approved results found.', 'warning')
        return redirect(url_for('student.transcript'))

    import os
    base_url = os.environ.get('RAILWAY_PUBLIC_DOMAIN', request.host)
    scheme   = 'https' if 'railway.app' in base_url else request.scheme
    verify_url = f"{scheme}://{base_url}/student/verify/transcript/{current_user.matric_number}"

    qr = qrcode.QRCode(box_size=8, border=4)
    qr.add_data(verify_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color='#c9a84c', back_color='#0a0a0a')

    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode('utf-8')

    return render_template('student/transcript_qr.html',
        qr_b64=qr_b64,
        verify_url=verify_url,
        student=current_user
    )


# ─── PUBLIC VERIFICATION PAGES (no login required) ───────────
from datetime import datetime

@student.route('/verify/semester/<matric>/<int:semester_id>')
def verify_semester(matric, semester_id):
    student = User.query.filter_by(matric_number=matric, role='student').first_or_404()
    semester = Semester.query.get_or_404(semester_id)

    results = Result.query.filter_by(
        student_id=student.id,
        semester_id=semester_id,
        approval_status='super_approved'
    ).all()

    if not results:
        return render_template('student/verify_failed.html')

    total_units    = sum(r.course.credit_load for r in results)
    total_weighted = sum(r.grade_point * r.course.credit_load for r in results)
    gpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    return render_template('student/verify_semester.html',
        student=student,
        semester=semester,
        results=results,
        gpa=gpa,
        now=datetime.utcnow()
    )

@student.route('/verify/transcript/<matric>')
def verify_transcript(matric):
    student = User.query.filter_by(matric_number=matric, role='student').first_or_404()

    approved_results = Result.query.filter_by(
        student_id=student.id,
        approval_status='super_approved'
    ).order_by(Result.semester_id).all()

    if not approved_results:
        return render_template('student/verify_failed.html')

    semester_groups = {}
    for result in approved_results:
        sem = result.semester
        key = f'{sem.session.name} — {sem.name} Semester'
        if key not in semester_groups:
            semester_groups[key] = {
                'results': [],
                'total_units': 0,
                'weighted_points': 0.0
            }
        semester_groups[key]['results'].append(result)
        semester_groups[key]['total_units'] += result.course.credit_load
        semester_groups[key]['weighted_points'] += result.grade_point * result.course.credit_load

    for key in semester_groups:
        group = semester_groups[key]
        units = group['total_units']
        group['gpa'] = round(group['weighted_points'] / units, 2) if units > 0 else 0.0

    total_units    = sum(g['total_units'] for g in semester_groups.values())
    total_weighted = sum(g['weighted_points'] for g in semester_groups.values())
    cgpa = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    return render_template('student/verify_transcript.html',
        student=student,
        semester_groups=semester_groups,
        cgpa=cgpa,
        total_units=total_units
    )

import anthropic
from flask import current_app

@student.route('/ai-prediction')
@login_required
@role_required('student')
def ai_prediction():
    # Get all approved results
    approved_results = Result.query.filter_by(
        student_id=current_user.id,
        approval_status='super_approved'
    ).order_by(Result.semester_id).all()

    # Group by semester
    semester_groups = {}
    for result in approved_results:
        sem_id = result.semester_id
        if sem_id not in semester_groups:
            semester_groups[sem_id] = {
                'name': f'{result.semester.session.name} — {result.semester.name} Semester',
                'results': [],
                'total_units': 0,
                'weighted_points': 0.0
            }
        semester_groups[sem_id]['results'].append(result)
        semester_groups[sem_id]['total_units'] += result.course.credit_load
        semester_groups[sem_id]['weighted_points'] += result.grade_point * result.course.credit_load

    for sem_id in semester_groups:
        group = semester_groups[sem_id]
        units = group['total_units']
        group['gpa'] = round(group['weighted_points'] / units, 2) if units > 0 else 0.0

    # Check minimum 2 semesters
    if len(semester_groups) < 2:
        return render_template('student/ai_prediction.html',
            has_enough_data=False,
            semesters_completed=len(semester_groups),
            prediction=None
        )

    # Build context for AI
    total_units    = sum(g['total_units'] for g in semester_groups.values())
    total_weighted = sum(g['weighted_points'] for g in semester_groups.values())
    current_cgpa   = round(total_weighted / total_units, 2) if total_units > 0 else 0.0

    def cgpa_to_class(cgpa):
        if cgpa >= 4.50: return 'First Class'
        if cgpa >= 3.50: return 'Second Class Upper'
        if cgpa >= 2.40: return 'Second Class Lower'
        if cgpa >= 1.50: return 'Third Class'
        return 'Pass'

    # Build semester summary for AI
    semester_summary = ''
    for sem_id, group in semester_groups.items():
        semester_summary += f"\n{group['name']} (GPA: {group['gpa']}):\n"
        for r in group['results']:
            semester_summary += f"  - {r.course.code} ({r.course.title}): Score={r.total_score}, Grade={r.grade}, Points={r.grade_point}\n"

    # Course performance analysis
    failed_courses  = [r for r in approved_results if r.grade == 'F']
    weak_courses    = [r for r in approved_results if r.grade in ['D', 'E']]
    strong_courses  = [r for r in approved_results if r.grade == 'A']

    prompt = f"""You are an academic advisor at a Nigerian university analyzing a student's academic performance.

Student Information:
- Name: {current_user.full_name}
- Department: {current_user.department.name if current_user.department else 'Unknown'}
- Current Level: {current_user.level}L
- Semesters Completed: {len(semester_groups)}
- Current CGPA: {current_cgpa} ({cgpa_to_class(current_cgpa)})
- Total Credit Units Completed: {total_units}

Semester by Semester Performance:
{semester_summary}

Performance Summary:
- Failed Courses: {len(failed_courses)} ({', '.join([r.course.code for r in failed_courses]) if failed_courses else 'None'})
- Weak Courses (D/E): {len(weak_courses)} ({', '.join([r.course.code for r in weak_courses]) if weak_courses else 'None'})
- Excellent Courses (A): {len(strong_courses)} ({', '.join([r.course.code for r in strong_courses]) if strong_courses else 'None'})

Based on this data, provide a detailed academic performance prediction and advice. Structure your response in these exact sections:

1. PREDICTED GRADUATION CGPA: Give a realistic CGPA range they are likely to graduate with based on their trend.

2. PREDICTED DEGREE CLASS: State the most likely degree class at graduation.

3. PERFORMANCE TREND: Analyze whether their performance is improving, declining, or stable across semesters.

4. STRENGTHS: Identify academic strengths based on their results.

5. AREAS FOR IMPROVEMENT: Identify specific weak areas and courses they need to work on.

6. PERSONALIZED ADVICE: Give 3-5 specific, actionable recommendations tailored to this student's situation.

Be honest, specific, and encouraging. Use the Nigerian university grading system (First Class: 4.50-5.00, Second Class Upper: 3.50-4.49, Second Class Lower: 2.40-3.49, Third Class: 1.50-2.39, Pass: below 1.50)."""

    try:
        client = anthropic.Anthropic(api_key=current_app.config['ANTHROPIC_API_KEY'])
        message = client.messages.create(
            model='claude-sonnet-4-6',
            max_tokens=1500,
            messages=[{'role': 'user', 'content': prompt}]
        )
        prediction_text = message.content[0].text
    except Exception as e:
        prediction_text = f'Error generating prediction: {str(e)}'

    return render_template('student/ai_prediction.html',
        has_enough_data=True,
        semesters_completed=len(semester_groups),
        current_cgpa=current_cgpa,
        current_class=cgpa_to_class(current_cgpa),
        prediction=prediction_text,
        semester_groups=semester_groups
    )