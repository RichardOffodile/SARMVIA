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

# To create additional super admins, run:
# python create_admin.py --email "newemail@example.com" --name "New Admin" --password "NewPassword123"

import sys

if len(sys.argv) > 1:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--email',    required=True)
    parser.add_argument('--name',     required=True)
    parser.add_argument('--password', required=True)
    args = parser.parse_args()

    with app.app_context():
        existing = User.query.filter_by(email=args.email).first()
        if existing:
            print(f'User {args.email} already exists.')
        else:
            hashed_pw = bcrypt.generate_password_hash(args.password).decode('utf-8')
            new_admin = User(
                full_name=args.name,
                email=args.email,
                password=hashed_pw,
                role='super_admin'
            )
            db.session.add(new_admin)
            db.session.commit()
            print(f'Super admin created: {args.email}')