import os
from pathlib import Path
from flask import Flask, request, g
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from .database import db, User

login_manager = LoginManager()
csrf = CSRFProtect()

def _load_env():
    env_path = Path(__file__).resolve().parent.parent / '.env'
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        if '=' not in line:
            continue
        key, _, value = line.partition('=')
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value

_load_env()

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'taprank-secret-key-2026'
    db_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'taprank.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['WTF_CSRF_ENABLED'] = False

    api_key = os.environ.get('ZHIPUAI_API_KEY')
    if api_key:
        app.config['ZHIPUAI_API_KEY'] = api_key

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = '\u8bf7\u5148\u767b\u5f55'
    csrf.init_app(app)

    from .routes import main_bp, auth_bp, train_bp, leaderboard_bp, admin_bp, stats_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(train_bp, url_prefix='/train')
    app.register_blueprint(leaderboard_bp, url_prefix='/leaderboard')
    app.register_blueprint(stats_bp, url_prefix='/stats')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    csrf.exempt(train_bp)

    with app.app_context():
        db.create_all()
        _seed_admin()
        _seed_texts()

    return app

def _seed_admin():
    from .database import User
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', email='admin@taprank.local', nickname='\u7ba1\u7406\u5458', is_admin=True)
        admin.set_password('123456')
        db.session.add(admin)
        db.session.commit()
        print('[TapRank] Admin created: admin / 123456')

def _seed_texts():
    from .database import TrainingText
    if TrainingText.query.count() == 0:
        texts = [
            {"title": "Python Basics", "content": "Python is a high-level programming language known for its simplicity and readability. It supports multiple programming paradigms including procedural, object-oriented, and functional programming. Python is widely used in web development, data science, artificial intelligence, and automation.", "language": "en", "difficulty": 1, "category": "article"},
            {"title": "Quick Brown Fox", "content": "The quick brown fox jumps over the lazy dog. Pack my box with five dozen liquor jugs. How vexingly quick daft zebras jump! The five boxing wizards jump quickly.", "language": "en", "difficulty": 1, "category": "article"},
            {"title": "JavaScript Overview", "content": "JavaScript is the programming language of the web. It enables interactive web pages and is an essential part of web applications. All major web browsers have a JavaScript engine. Modern JavaScript frameworks like React, Vue, and Angular make building complex user interfaces easier.", "language": "en", "difficulty": 2, "category": "article"},
            {"title": "\u79d1\u6280\u65f6\u4ee3", "content": "\u4eba\u5de5\u667a\u80fd\u6b63\u5728\u6539\u53d8\u6211\u4eec\u7684\u751f\u6d3b\u65b9\u5f0f\u3002\u4ece\u667a\u80fd\u624b\u673a\u5230\u81ea\u52a8\u9a7e\u9a76\u6c7d\u8f66\uff0c\u4ece\u8bed\u97f3\u52a9\u624b\u5230\u63a8\u8350\u7cfb\u7edf\uff0cAI\u6280\u672f\u5df2\u7ecf\u6e17\u900f\u5230\u65e5\u5e38\u751f\u6d3b\u7684\u65b9\u65b9\u9762\u9762\u3002\u673a\u5668\u5b66\u4e60\u7b97\u6cd5\u80fd\u591f\u4ece\u6d77\u91cf\u6570\u636e\u4e2d\u5b66\u4e60\u89c4\u5f8b\uff0c\u5e2e\u52a9\u6211\u4eec\u505a\u51fa\u66f4\u597d\u7684\u51b3\u7b56\u3002", "language": "zh", "difficulty": 2, "category": "article"},
            {"title": "\u81ea\u7136\u4e4b\u7f8e", "content": "\u6e05\u6668\u7684\u9633\u5149\u7a7f\u8fc7\u6811\u53f6\u7684\u7f1d\u9699\uff0c\u5728\u5730\u9762\u4e0a\u6295\u4e0b\u6591\u9a73\u7684\u5149\u5f71\u3002\u5fae\u98ce\u62c2\u8fc7\u6e56\u9762\uff0c\u6cdb\u8d77\u5c42\u5c42\u6da8\u6f9c\u3002\u8fdc\u5904\u7684\u5c71\u5ce6\u5728\u8584\u96fe\u4e2d\u82e5\u9690\u82e5\u73b0\uff0c\u6784\u6210\u4e86\u4e00\u5e45\u7edd\u7f8e\u7684\u5c71\u6c34\u753b\u5377\u3002\u5927\u81ea\u7136\u7684\u9b3c\u65a7\u795e\u5de5\uff0c\u603b\u662f\u8ba9\u4eba\u53f9\u4e3a\u89c2\u6b62\u3002", "language": "zh", "difficulty": 2, "category": "article"},
            {"title": "Common Words 1", "content": "the quick brown fox jumps over the lazy dog and runs through the forest where the birds sing their morning songs before the sun rises high in the sky above the mountains", "language": "en", "difficulty": 1, "category": "word"},
            {"title": "Common Words 2", "content": "practice makes perfect when you type every day with focus and determination to improve your speed accuracy and overall skill level as a professional typist in the modern workplace", "language": "en", "difficulty": 1, "category": "word"},
            {"title": "Fibonacci Code", "content": "def fibonacci(n):\n    if n <= 1:\n        return n\n    return fibonacci(n-1) + fibonacci(n-2)\n\ndef factorial(n):\n    if n == 0:\n        return 1\n    return n * factorial(n-1)", "language": "en", "difficulty": 3, "category": "code"},
            {"title": "Debounce Code", "content": "const debounce = (fn, delay) => {\n  let timer;\n  return (...args) => {\n    clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), delay);\n  };\n};", "language": "en", "difficulty": 3, "category": "code"},
            {"title": "\u6df1\u5ea6\u5b66\u4e60", "content": "\u6df1\u5ea6\u5b66\u4e60\u662f\u673a\u5668\u5b66\u4e60\u7684\u4e00\u4e2a\u5206\u652f\uff0c\u5b83\u6a21\u62df\u4eba\u8111\u795e\u7ecf\u7f51\u7edc\u7684\u7ed3\u6784\u548c\u529f\u80fd\u3002\u901a\u8fc7\u591a\u5c42\u795e\u7ecf\u7f51\u7edc\uff0c\u6df1\u5ea6\u5b66\u4e60\u6a21\u578b\u80fd\u591f\u81ea\u52a8\u63d0\u53d6\u6570\u636e\u7684\u5c42\u6b21\u7279\u5f81\uff0c\u5728\u56fe\u50cf\u8bc6\u522b\u3001\u81ea\u7136\u8bed\u8a00\u5904\u7406\u548c\u8bed\u97f3\u8bc6\u522b\u7b49\u9886\u57df\u53d6\u5f97\u4e86\u7a81\u7834\u6027\u8fdb\u5c55\u3002", "language": "zh", "difficulty": 3, "category": "article"},
        ]
        for t in texts:
            db.session.add(TrainingText(**t))
        db.session.commit()