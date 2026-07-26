import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-fallback-key')

    # Build DATABASE_URL from Railway MySQL variables if available
    MYSQL_HOST     = os.environ.get('MYSQLHOST', 'localhost')
    MYSQL_USER     = os.environ.get('MYSQLUSER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQLPASSWORD', '')
    MYSQL_PORT     = os.environ.get('MYSQLPORT', '3306')
    MYSQL_DATABASE = os.environ.get('MYSQLDATABASE', 'sarmvia_db')

    # Use DATABASE_URL if set, otherwise build from Railway MySQL variables
    DATABASE_URL = os.environ.get('DATABASE_URL')
    if DATABASE_URL:
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    else:
        SQLALCHEMY_DATABASE_URI = (
            f'mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}'
            f'@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}'
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')

    # Mail config
    MAIL_SERVER   = 'smtp.gmail.com'
    MAIL_PORT     = 587
    MAIL_USE_TLS  = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME', '')