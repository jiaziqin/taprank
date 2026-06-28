from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    nickname = db.Column(db.String(80), default='')
    avatar = db.Column(db.String(256), default='')
    is_admin = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def display_name(self):
        return self.nickname or self.username

    @property
    def rank_tier(self):
        from sqlalchemy import func
        best = db.session.query(func.max(TrainingRecord.wpm)).filter_by(
            user_id=self.id, is_valid=True).scalar() or 0
        if best >= 120: return ('王者', '#e74c3c', '\U0001f451')
        elif best >= 80: return ('钻石', '#9b59b6', '\U0001f48e')
        elif best >= 50: return ('黄金', '#f1c40f', '\U0001f3c6')
        elif best >= 30: return ('白银', '#95a5a6', '\U0001f948')
        return ('青铜', '#cd7f32', '\U0001f949')

    @property
    def best_wpm_val(self):
        from sqlalchemy import func
        return db.session.query(func.max(TrainingRecord.wpm)).filter_by(
            user_id=self.id, is_valid=True).scalar() or 0

    @property
    def record_count(self):
        return TrainingRecord.query.filter_by(user_id=self.id, is_valid=True).count()


class TrainingText(db.Model):
    __tablename__ = 'training_texts'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(10), default='en')
    difficulty = db.Column(db.Integer, default=1)
    category = db.Column(db.String(20), default='article')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))


class TrainingRecord(db.Model):
    __tablename__ = 'training_records'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    text_id = db.Column(db.Integer, db.ForeignKey('training_texts.id'), nullable=True)
    text_title = db.Column(db.String(200), default='')
    mode = db.Column(db.String(20), default='article')
    difficulty = db.Column(db.Integer, default=1)
    language = db.Column(db.String(10), default='en')
    wpm = db.Column(db.Float, default=0.0)
    accuracy = db.Column(db.Float, default=0.0)
    total_chars = db.Column(db.Integer, default=0)
    correct_chars = db.Column(db.Integer, default=0)
    wrong_chars = db.Column(db.Integer, default=0)
    total_time = db.Column(db.Float, default=0.0)
    max_combo = db.Column(db.Integer, default=0)
    error_chars = db.Column(db.Text, default='')
    sprint_duration = db.Column(db.Integer, default=0)
    custom_text = db.Column(db.Text, default='')
    is_valid = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', backref='records')
    text = db.relationship('TrainingText', backref='records')


class Leaderboard(db.Model):
    __tablename__ = 'leaderboards'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    period = db.Column(db.String(20), nullable=False)
    mode = db.Column(db.String(20), default='all')
    difficulty = db.Column(db.Integer, default=0)
    best_wpm = db.Column(db.Float, default=0.0)
    best_accuracy = db.Column(db.Float, default=0.0)
    total_time = db.Column(db.Float, default=0.0)
    record_id = db.Column(db.Integer, db.ForeignKey('training_records.id'), nullable=True)
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    user = db.relationship('User', backref='leaderboard_entries')
    record = db.relationship('TrainingRecord')


class AdminLog(db.Model):
    __tablename__ = 'admin_logs'
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.String(100), nullable=False)
    target = db.Column(db.String(200), default='')
    detail = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    admin = db.relationship('User', foreign_keys=[admin_id])


class AdminSetting(db.Model):
    __tablename__ = 'admin_settings'
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, default='')
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    @staticmethod
    def get(key, default=''):
        s = AdminSetting.query.filter_by(key=key).first()
        return s.value if s else default

    @staticmethod
    def set(key, value):
        s = AdminSetting.query.filter_by(key=key).first()
        if not s:
            s = AdminSetting(key=key)
            db.session.add(s)
        s.value = str(value)
        s.updated_at = datetime.now(timezone.utc)
        db.session.commit()
