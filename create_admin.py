from app import create_app
from app.extensions import db, bcrypt
from app.models.user import User

app = create_app()

with app.app_context():
    db.create_all()

    # Check if super admin already exists
    existing = User.query.filter_by(role='super_admin').first()
    if existing:
        print("Super admin already exists.")
    else:
        hashed_pw = bcrypt.generate_password_hash('Admin@1234').decode('utf-8')
        admin = User(
            full_name='Super Admin',
            email='admin@sarmvia.com',
            password=hashed_pw,
            role='super_admin'
        )
        db.session.add(admin)
        db.session.commit()
        print("Super admin created!")
        print("Email: admin@sarmvia.com")
        print("Password: Admin@1234")