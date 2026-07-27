import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-fallback-key')

    # Get DATABASE_URL and fix driver prefix if needed
    _db_url = os.environ.get('DATABASE_URL', '')
    if _db_url:
        if _db_url.startswith('mysql://'):
            _db_url = _db_url.replace('mysql://', 'mysql+pymysql://', 1)
        SQLALCHEMY_DATABASE_URI = _db_url
    else:
        # Fallback to individual variables
        _host = os.environ.get('MYSQLHOST', 'localhost')
        _user = os.environ.get('MYSQLUSER', 'root')
        _pass = os.environ.get('MYSQLPASSWORD', '')
        _port = os.environ.get('MYSQLPORT', '3306')
        _db   = os.environ.get('MYSQLDATABASE', 'sarmvia_db')
        SQLALCHEMY_DATABASE_URI = f'mysql+pymysql://{_user}:{_pass}@{_host}:{_port}/{_db}'

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')

    MAIL_SERVER         = 'smtp.gmail.com'
    MAIL_PORT           = 587
    MAIL_USE_TLS        = True
    MAIL_USERNAME       = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD       = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME', '')