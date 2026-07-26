from app import create_app
from app.extensions import db
from app.models.user import User
from app.utils_mail import generate_staff_id, generate_access_code, send_staff_credentials, send_student_credentials

app = create_app()

with app.app_context():
    # Assign staff IDs to lecturers and dept admins without one
    staff_users = User.query.filter(
        User.role.in_(['lecturer', 'dept_admin']),
        User.staff_id == None
    ).all()

    print(f'Found {len(staff_users)} staff without staff ID')

    for user in staff_users:
        staff_id = generate_staff_id()
        while User.query.filter_by(staff_id=staff_id).first():
            staff_id = generate_staff_id()

        user.staff_id = staff_id
        db.session.commit()

        print(f'{user.full_name} ({user.role}) → Staff ID: {staff_id}')

        try:
            send_staff_credentials(user.email, user.full_name, user.role, staff_id)
            print(f'  ✅ Email sent to {user.email}')
        except Exception as e:
            print(f'  ❌ Email failed: {str(e)}')

    # Assign access codes to students without one
    students = User.query.filter(
        User.role == 'student',
        User.access_code == None
    ).all()

    print(f'\nFound {len(students)} students without access code')

    for student in students:
        access_code = generate_access_code()
        while User.query.filter_by(access_code=access_code).first():
            access_code = generate_access_code()

        student.access_code = access_code
        db.session.commit()

        print(f'{student.full_name} → Access Code: {access_code}')

        try:
            send_student_credentials(student.email, student.full_name, access_code)
            print(f'  ✅ Email sent to {student.email}')
        except Exception as e:
            print(f'  ❌ Email failed: {str(e)}')

    print('\nDone!')