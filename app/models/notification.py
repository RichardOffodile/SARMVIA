from app.extensions import db
from datetime import datetime

class Notification(db.Model):
    __tablename__ = 'notifications'

    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)  # who receives it
    sender_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)   # who triggered it
    message    = db.Column(db.String(255), nullable=False)
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    receiver = db.relationship('User', foreign_keys=[user_id], backref='notifications')
    sender   = db.relationship('User', foreign_keys=[sender_id])

    def __repr__(self):
        return f'<Notification to={self.user_id} read={self.is_read}>'