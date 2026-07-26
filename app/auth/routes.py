from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.auth import auth
from app.models.user import User
from app.extensions import bcrypt

@auth.route('/', methods=['GET', 'POST'])
@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))

    error = None

    if request.method == 'POST':
        email      = request.form.get('email', '').strip().lower()
        credential = request.form.get('credential', '').strip()  # staff_id or access_code

        user = User.query.filter_by(email=email).first()

        if not user:
            error = 'No account found with that email.'
        elif not user.is_active:
            error = 'Your account has been deactivated. Contact the admin.'
        elif user.role == 'super_admin':
            # Super admin logs in with password
            if not bcrypt.check_password_hash(user.password, credential):
                error = 'Invalid password.'
            else:
                login_user(user)
                return redirect(url_for('auth.dashboard_redirect'))
        elif user.role in ['dept_admin', 'lecturer']:
            # Staff login with staff ID
            if user.staff_id != credential:
                error = 'Invalid Staff ID.'
            else:
                login_user(user)
                return redirect(url_for('auth.dashboard_redirect'))
        elif user.role == 'student':
            # Student login with access code
            if user.access_code != credential:
                error = 'Invalid Access Code.'
            else:
                login_user(user)
                return redirect(url_for('auth.dashboard_redirect'))
        else:
            error = 'Unknown account type.'

    return render_template('auth/login.html', error=error)


@auth.route('/dashboard-redirect')
@login_required
def dashboard_redirect():
    if current_user.role == 'super_admin':
        return redirect(url_for('admin.dashboard'))
    elif current_user.role == 'dept_admin':
        return redirect(url_for('dept_admin.dashboard'))
    elif current_user.role == 'lecturer':
        return redirect(url_for('lecturer.dashboard'))
    elif current_user.role == 'student':
        return redirect(url_for('student.dashboard'))
    else:
        flash('Unknown role.', 'danger')
        return redirect(url_for('auth.login'))


@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth.route('/profile')
@login_required
def profile():
    base_template = {
        'super_admin': 'admin/base.html',
        'dept_admin':  'dept_admin/base.html',
        'lecturer':    'lecturer/base.html',
        'student':     'student/base.html'
    }.get(current_user.role, 'admin/base.html')

    return render_template('auth/profile.html', base_template=base_template)