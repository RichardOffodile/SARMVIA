from flask import Blueprint
dept_admin = Blueprint('dept_admin', __name__)
from app.dept_admin import routes
