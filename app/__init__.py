from flask import Flask
from app.config import Config
from app.extensions import db, login_manager, bcrypt, migrate, mail

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)

    with app.app_context():
        from app.models import User, Department, Session, Semester, Course, CourseRegistration, Result

    from app.auth import auth as auth_bp
    from app.admin import admin as admin_bp
    from app.dept_admin import dept_admin as dept_admin_bp
    from app.lecturer import lecturer as lecturer_bp
    from app.student import student as student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(dept_admin_bp, url_prefix='/dept-admin')
    app.register_blueprint(lecturer_bp, url_prefix='/lecturer')
    app.register_blueprint(student_bp, url_prefix='/student')

    return app