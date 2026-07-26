import random
import string
from flask_mail import Message
from app.extensions import mail

def generate_staff_id():
    """Generate unique staff ID e.g. STF-2025-A3X9"""
    chars  = string.ascii_uppercase + string.digits
    suffix = ''.join(random.choices(chars, k=6))
    from datetime import datetime
    year = datetime.utcnow().year
    return f'STF-{year}-{suffix}'

def generate_access_code():
    """Generate unique student access code e.g. ACC-X9K2P7"""
    chars  = string.ascii_uppercase + string.digits
    suffix = ''.join(random.choices(chars, k=6))
    return f'ACC-{suffix}'

def send_staff_credentials(email, full_name, role, staff_id):
    """Send staff ID to newly created lecturer or dept admin"""
    role_label = 'Departmental Admin' if role == 'dept_admin' else 'Lecturer'
    msg = Message(
        subject='Your SARMVIA Staff ID',
        recipients=[email]
    )
    msg.html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;
                background:#0a0a0a;color:#ffffff;padding:40px;border-radius:8px;
                border:1px solid #c9a84c;">
        <h1 style="color:#c9a84c;letter-spacing:3px;">SARMVIA</h1>
        <p style="color:#888;">Smart Academic Result Management & Verification with AI</p>
        <hr style="border-color:#2a2a2a;margin:20px 0;">

        <h2 style="color:#ffffff;">Welcome, {full_name}!</h2>
        <p style="color:#cccccc;line-height:1.8;">
            Your {role_label} account has been created on SARMVIA.
            Below are your login credentials. Keep them safe and do not share them.
        </p>

        <div style="background:#111111;border:1px solid #c9a84c;border-radius:8px;
                    padding:25px;margin:25px 0;text-align:center;">
            <p style="color:#888;font-size:12px;letter-spacing:2px;
                      text-transform:uppercase;margin-bottom:8px;">Your Staff ID</p>
            <p style="color:#c9a84c;font-size:32px;font-weight:700;
                      letter-spacing:4px;margin:0;">{staff_id}</p>
        </div>

        <p style="color:#cccccc;line-height:1.8;">
            To log in, use your <strong style="color:#c9a84c;">email address</strong>
            and this <strong style="color:#c9a84c;">Staff ID</strong>.
        </p>

        <hr style="border-color:#2a2a2a;margin:20px 0;">
        <p style="color:#444;font-size:12px;text-align:center;">
            This is an automated message from SARMVIA — Caritas University.<br>
            Do not reply to this email.
        </p>
    </div>
    """
    mail.send(msg)


def send_student_credentials(email, full_name, access_code):
    """Send access code to newly created student"""
    msg = Message(
        subject='Your SARMVIA Access Code',
        recipients=[email]
    )
    msg.html = f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;
                background:#0a0a0a;color:#ffffff;padding:40px;border-radius:8px;
                border:1px solid #c9a84c;">
        <h1 style="color:#c9a84c;letter-spacing:3px;">SARMVIA</h1>
        <p style="color:#888;">Smart Academic Result Management & Verification with AI</p>
        <hr style="border-color:#2a2a2a;margin:20px 0;">

        <h2 style="color:#ffffff;">Welcome, {full_name}!</h2>
        <p style="color:#cccccc;line-height:1.8;">
            Your student account has been created on SARMVIA.
            Below is your access code. Keep it safe and do not share it.
        </p>

        <div style="background:#111111;border:1px solid #c9a84c;border-radius:8px;
                    padding:25px;margin:25px 0;text-align:center;">
            <p style="color:#888;font-size:12px;letter-spacing:2px;
                      text-transform:uppercase;margin-bottom:8px;">Your Access Code</p>
            <p style="color:#c9a84c;font-size:32px;font-weight:700;
                      letter-spacing:4px;margin:0;">{access_code}</p>
        </div>

        <p style="color:#cccccc;line-height:1.8;">
            To log in, use your <strong style="color:#c9a84c;">email address</strong>
            and this <strong style="color:#c9a84c;">Access Code</strong>.
        </p>

        <hr style="border-color:#2a2a2a;margin:20px 0;">
        <p style="color:#444;font-size:12px;text-align:center;">
            This is an automated message from SARMVIA — Caritas University.<br>
            Do not reply to this email.
        </p>
    </div>
    """
    mail.send(msg)