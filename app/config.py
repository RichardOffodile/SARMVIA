import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-fallback-key')

    _url = os.environ.get('DATABASE_URL', '')
    
    if not _url:
        _host = os.environ.get('MYSQLHOST', 'localhost')
        _user = os.environ.get('MYSQLUSER', 'root')
        _pass = os.environ.get('MYSQLPASSWORD', '')
        _port = os.environ.get('MYSQLPORT', '3306')
        _db   = os.environ.get('MYSQLDATABASE', 'sarmvia_db')
        _url  = f'mysql+pymysql://{_user}:{_pass}@{_host}:{_port}/{_db}'
    
    if _url.startswith('mysql://'):
        _url = 'mysql+pymysql://' + _url[8:]

    SQLALCHEMY_DATABASE_URI = _url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ANTHROPIC_API_KEY = os.environ.get('ANTHROPIC_API_KEY', '')

    MAIL_SERVER         = 'smtp.gmail.com'
    MAIL_PORT           = 587
    MAIL_USE_TLS        = True
    MAIL_USE_SSL        = False
    MAIL_USERNAME       = os.environ.get('MAIL_USERNAME', '')
    MAIL_PASSWORD       = os.environ.get('MAIL_PASSWORD', '')
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_USERNAME', '')
    MAIL_SUPPRESS_SEND  = False
    SERVER_NAME = os.environ.get('RAILWAY_PUBLIC_DOMAIN', None)
    PREFERRED_URL_SCHEME = 'https'