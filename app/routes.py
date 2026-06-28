import os, json
from zhipuai import ZhipuAI
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session, current_app, Response
from flask_login import login_user, logout_user, login_required, current_user
from .database import db, User, TrainingText, TrainingRecord, Leaderboard, AdminLog, AdminSetting
from datetime import datetime, timedelta, timezone
from sqlalchemy import func, desc

main_bp = Blueprint('main', __name__)
auth_bp = Blueprint('auth', __name__)
train_bp = Blueprint('train', __name__)
leaderboard_bp = Blueprint('leaderboard', __name__)
stats_bp = Blueprint('stats', __name__)
admin_bp = Blueprint('admin', __name__)

RANK_TIERS = [
    (120, '王者', '#e74c3c', '\U0001f451'),
    (80,  '钻石', '#9b59b6', '\U0001f48e'),
    (50,  '黄金', '#f1c40f', '\U0001f3c6'),
    (30,  '白银', '#95a5a6', '\U0001f948'),
    (0,   '青铜', '#cd7f32', '\U0001f949'),
]

def get_rank(wpm):
    for threshold, name, color, icon in RANK_TIERS:
        if wpm >= threshold:
            return name, color, icon
    return '青铜', '#cd7f32', '\U0001f949'

LEVELS = [
    {"id": 1,  "name": "初识键盘",   "tier": "青铜", "require_wpm": 20, "require_acc": 80, "diff": 1, "lang": "en", "cat": "article", "title": "Quick Brown Fox"},
    {"id": 2,  "name": "键位熟悉",   "tier": "青铜", "require_wpm": 30, "require_acc": 85, "diff": 1, "lang": "en", "cat": "article", "title": "Python Basics"},
    {"id": 3,  "name": "速度起步",   "tier": "青铜", "require_wpm": 34, "require_acc": 85, "diff": 1, "lang": "en", "cat": "word",   "title": "Common Words 1"},
    {"id": 4,  "name": "英文短句",   "tier": "白银", "require_wpm": 45, "require_acc": 88, "diff": 1, "lang": "en", "cat": "article", "title": "Quick Brown Fox"},
    {"id": 5,  "name": "常用单词",   "tier": "白银", "require_wpm": 50, "require_acc": 90, "diff": 1, "lang": "en", "cat": "word",   "title": "Common Words 2"},
    {"id": 6,  "name": "中等段落",   "tier": "白银", "require_wpm": 60, "require_acc": 90, "diff": 2, "lang": "en", "cat": "article", "title": "JavaScript Overview"},
    {"id": 7,  "name": "中文文章",   "tier": "黄金", "require_wpm": 65, "require_acc": 92, "diff": 2, "lang": "zh", "cat": "article", "title": "科技时代"},
    {"id": 8,  "name": "自然散文",   "tier": "黄金", "require_wpm": 70, "require_acc": 92, "diff": 2, "lang": "zh", "cat": "article", "title": "自然之美"},
    {"id": 9,  "name": "综合提速",   "tier": "黄金", "require_wpm": 80, "require_acc": 93, "diff": 2, "lang": "en", "cat": "article", "title": "JavaScript Overview"},
    {"id": 10, "name": "深度学习",   "tier": "钻石", "require_wpm": 90, "require_acc": 94, "diff": 3, "lang": "zh", "cat": "article", "title": "深度学习"},
    {"id": 11, "name": "代码特训",   "tier": "钻石", "require_wpm": 100,"require_acc": 95, "diff": 3, "lang": "en", "cat": "code",   "title": "Fibonacci Code"},
    {"id": 12, "name": "王者挑战",   "tier": "王者", "require_wpm": 120,"require_acc": 96, "diff": 3, "lang": "en", "cat": "code",   "title": "Debounce Code"},
]

LEVEL_ORDER = [1,2,3,4,5,6,7,8,9,10,11,12]

# ── Main ──
@main_bp.route('/')
def index():
    user_rank = None
    user_best = None
    user_tier = None
    if current_user.is_authenticated:
        best = db.session.query(func.max(TrainingRecord.wpm)).filter_by(
            user_id=current_user.id, is_valid=True).scalar()
        if best:
            user_best = round(best, 1)
            rank = Leaderboard.query.filter(
                Leaderboard.period == 'all',
                Leaderboard.best_wpm > best
            ).count()
            user_rank = rank + 1
            user_tier = get_rank(best)
    top5 = Leaderboard.query.filter_by(period='all').order_by(desc(Leaderboard.best_wpm)).limit(5).all()
    total_users = User.query.count()
    total_records = TrainingRecord.query.filter_by(is_valid=True).count()
    return render_template('index.html', top5=top5, user_rank=user_rank,
                           user_best=user_best, user_tier=user_tier,
                           total_users=total_users, total_records=total_records)


# ── Auth ──
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        if not username or not email or not password:
            flash('请填写所有字段')
            return redirect(url_for('auth.register'))
        if User.query.filter_by(username=username).first():
            flash('用户名已存在')
            return redirect(url_for('auth.register'))
        if User.query.filter_by(email=email).first():
            flash('邮箱已注册')
            return redirect(url_for('auth.register'))
        user = User(username=username, email=email, nickname=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash('注册成功！')
        return redirect(url_for('main.index'))
    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            if user.is_banned:
                flash('账号已被封禁')
                return redirect(url_for('auth.login'))
            login_user(user, remember=True)
            flash('登录成功')
            return redirect(url_for('admin.dashboard' if user.is_admin else 'main.index'))
        flash('用户名或密码错误')
        return redirect(url_for('auth.login'))
    return render_template('login.html')


@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('已退出登录')
    return redirect(url_for('main.index'))


@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        nickname = request.form.get('nickname', '').strip()
        if nickname:
            current_user.nickname = nickname
            db.session.commit()
            flash('资料已更新')
        return redirect(url_for('auth.profile'))
    best_wpm = db.session.query(func.max(TrainingRecord.wpm)).filter_by(
        user_id=current_user.id, is_valid=True).scalar() or 0
    avg_accuracy = db.session.query(func.avg(TrainingRecord.accuracy)).filter_by(
        user_id=current_user.id, is_valid=True).scalar() or 0
    total_time = db.session.query(func.sum(TrainingRecord.total_time)).filter_by(
        user_id=current_user.id, is_valid=True).scalar() or 0
    total_count = TrainingRecord.query.filter_by(user_id=current_user.id, is_valid=True).count()
    best_combo = db.session.query(func.max(TrainingRecord.max_combo)).filter_by(
        user_id=current_user.id, is_valid=True).scalar() or 0
    tier = get_rank(best_wpm)
    return render_template('profile.html', best_wpm=round(best_wpm, 1),
                           avg_accuracy=round(avg_accuracy, 1),
                           total_time=round(total_time, 1),
                           total_count=total_count, best_combo=best_combo, tier=tier)


# ── Training ──
@train_bp.route('/')
@login_required
def index():
    return render_template('train.html')


@train_bp.route('/api/texts')
def api_texts():
    language = request.args.get('language', 'en')
    difficulty = request.args.get('difficulty', 0, type=int)
    category = request.args.get('category', 'article')
    query = TrainingText.query.filter_by(language=language)
    if category and category != 'all':
        query = query.filter_by(category=category)
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    texts = query.all()
    return jsonify([{
        'id': t.id, 'title': t.title, 'content': t.content,
        'language': t.language, 'difficulty': t.difficulty,
        'category': t.category
    } for t in texts])


@train_bp.route('/api/text/<int:text_id>')
def api_text(text_id):
    t = db.session.get(TrainingText, text_id)
    if not t:
        return jsonify({'error': 'not found'}), 404
    return jsonify({
        'id': t.id, 'title': t.title, 'content': t.content,
        'language': t.language, 'difficulty': t.difficulty,
        'category': t.category
    })


@train_bp.route('/api/text-by-title')
def api_text_by_title():
    title = request.args.get('title', '')
    if not title:
        return jsonify({'error': 'no title'}), 400
    t = TrainingText.query.filter_by(title=title).first()
    if not t:
        return jsonify({'error': 'not found'}), 404
    return jsonify({
        'id': t.id, 'title': t.title, 'content': t.content,
        'language': t.language, 'difficulty': t.difficulty,
        'category': t.category
    })

@train_bp.route('/api/random')
def api_random_text():
    language = request.args.get('language', 'en')
    category = request.args.get('category', 'article')
    difficulty = request.args.get('difficulty', 0, type=int)
    query = TrainingText.query.filter_by(language=language)
    if category and category != 'all':
        query = query.filter_by(category=category)
    if difficulty:
        query = query.filter_by(difficulty=difficulty)
    count = query.count()
    if count == 0:
        return jsonify({'error': 'no texts available'}), 404
    import random
    offset = random.randint(0, count - 1)
    t = query.offset(offset).first()
    return jsonify({
        'id': t.id, 'title': t.title, 'content': t.content,
        'language': t.language, 'difficulty': t.difficulty,
        'category': t.category
    })


@train_bp.route('/api/submit', methods=['POST'])
@login_required
def api_submit():
    data = request.get_json(silent=True) or {}
    wpm = float(data.get('wpm', 0))
    accuracy = float(data.get('accuracy', 0))
    total_time = float(data.get('total_time', 0))
    total_chars = int(data.get('total_chars', 0))
    correct_chars = int(data.get('correct_chars', 0))
    text_id = data.get('text_id')
    text_title = data.get('text_title', '')
    mode = data.get('mode', 'article')
    difficulty = int(data.get('difficulty', 1))
    language = data.get('language', 'en')
    custom_text = data.get('custom_text', '')
    max_combo = int(data.get('max_combo', 0))
    error_chars = data.get('error_chars', '')
    sprint_duration = int(data.get('sprint_duration', 0))

    if total_time < 1 or wpm > 300 or accuracy > 100:
        return jsonify({'error': '成绩数据异常'}), 400

    record = TrainingRecord(
        user_id=current_user.id,
        text_id=text_id,
        text_title=text_title,
        mode=mode,
        difficulty=difficulty,
        language=language,
        wpm=round(wpm, 2),
        accuracy=round(accuracy, 2),
        total_chars=total_chars,
        correct_chars=correct_chars,
        wrong_chars=total_chars - correct_chars,
        total_time=round(total_time, 2),
        max_combo=max_combo,
        error_chars=error_chars,
        sprint_duration=sprint_duration,
        custom_text=custom_text,
        is_valid=True
    )
    db.session.add(record)
    db.session.flush()

    _update_leaderboard(current_user.id, wpm, accuracy, total_time, record.id, mode, difficulty, sprint_duration)
    db.session.commit()

    best = db.session.query(func.max(TrainingRecord.wpm)).filter_by(
        user_id=current_user.id, is_valid=True).scalar()
    is_new_best = (wpm >= best) if best else True

    return jsonify({
        'success': True,
        'record_id': record.id,
        'is_new_best': is_new_best,
        'best_wpm': round(best, 1) if best else wpm
    })


@train_bp.route('/api/error-review', methods=['POST'])
@login_required
def api_error_review():
    data = request.get_json(silent=True) or {}
    error_chars = data.get('error_chars', '')
    if not error_chars:
        return jsonify({'error': 'no error chars'}), 400
    chars = sorted(set(error_chars))
    practice_text = ' '.join(chars * 5)
    return jsonify({
        'title': '错题专练',
        'content': practice_text,
        'language': 'en',
        'difficulty': 0,
        'category': 'word'
    })


def _update_leaderboard(user_id, wpm, accuracy, total_time, record_id, mode, difficulty, sprint_duration=0):
    periods = [('daily', _get_period_start('daily')),
               ('weekly', _get_period_start('weekly')),
               ('monthly', _get_period_start('monthly')),
               ('all', datetime(2020, 1, 1, tzinfo=timezone.utc))]
    sprint_label = f'sprint_{sprint_duration}' if sprint_duration else mode
    for period, _ in periods:
        for m in [sprint_label, mode, 'all']:
            for d in [difficulty, 0]:
                entry = Leaderboard.query.filter_by(
                    user_id=user_id, period=period, mode=m, difficulty=d
                ).first()
                if entry is None:
                    entry = Leaderboard(user_id=user_id, period=period, mode=m, difficulty=d)
                    db.session.add(entry)
                if wpm > (entry.best_wpm or 0):
                    entry.best_wpm = round(wpm, 2)
                    entry.best_accuracy = round(accuracy, 2)
                    entry.total_time = round(total_time, 2)
                    entry.record_id = record_id
                    entry.updated_at = datetime.now(timezone.utc)


def _get_period_start(period):
    now = datetime.now(timezone.utc)
    if period == 'daily':
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'weekly':
        start = now - timedelta(days=now.weekday())
        return start.replace(hour=0, minute=0, second=0, microsecond=0)
    elif period == 'monthly':
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return datetime(2020, 1, 1, tzinfo=timezone.utc)


# ── Levels ──
@train_bp.route('/levels')
@login_required
def levels():
    user_progress = {}
    for lv in LEVELS:
        rec = TrainingRecord.query.filter(
            TrainingRecord.user_id == current_user.id,
            TrainingRecord.is_valid == True,
            TrainingRecord.wpm >= lv['require_wpm'],
            TrainingRecord.accuracy >= lv['require_acc']
        ).order_by(desc(TrainingRecord.wpm)).first()
        stars = 0
        if rec:
            stars = 1
            if rec.wpm >= lv['require_wpm'] * 1.2 and rec.accuracy >= lv['require_acc'] + 2:
                stars = 2
            if rec.wpm >= lv['require_wpm'] * 1.4 and rec.accuracy >= lv['require_acc'] + 5:
                stars = 3
            max_combo = rec.max_combo or 0
            if max_combo >= 50:
                stars = min(3, stars + 1)
        user_progress[lv['id']] = stars
    return render_template('levels.html', levels=LEVELS, progress=user_progress,
                           level_order=LEVEL_ORDER)


@train_bp.route('/api/level/<int:level_id>')
@login_required
def api_level_text(level_id):
    lv = next((l for l in LEVELS if l['id'] == level_id), None)
    if not lv:
        return jsonify({'error': 'level not found'}), 404
    level_title = f"Level{level_id}-{lv['name']}"
    t = TrainingText.query.filter_by(title=level_title).first()
    if not t:
        t = TrainingText.query.filter_by(language=lv['lang'], category=lv['cat'], difficulty=lv['diff']).first()
    if not t:
        t = TrainingText.query.filter_by(language=lv['lang']).first()
    if not t:
        return jsonify({'error': 'no text'}), 404
    return jsonify({
        'id': t.id, 'title': t.title, 'content': t.content,
        'language': t.language, 'difficulty': t.difficulty,
        'category': t.category, 'level': lv
    })


# ── Leaderboard ──
@leaderboard_bp.route('/')
def index():
    period = request.args.get('period', 'all')
    mode = request.args.get('mode', 'all')
    difficulty = request.args.get('difficulty', 0, type=int)
    entries = Leaderboard.query.filter_by(
        period=period, mode=mode, difficulty=difficulty
    ).order_by(desc(Leaderboard.best_wpm)).limit(100).all()

    user_entry = None
    user_rank = None
    if current_user.is_authenticated:
        for i, e in enumerate(entries):
            if e.user_id == current_user.id:
                user_entry = e
                user_rank = i + 1
                break
        if user_entry is None:
            user_entry = Leaderboard.query.filter_by(
                user_id=current_user.id, period=period, mode=mode, difficulty=difficulty
            ).first()
            if user_entry:
                rank = Leaderboard.query.filter(
                    Leaderboard.period == period,
                    Leaderboard.mode == mode,
                    Leaderboard.difficulty == difficulty,
                    Leaderboard.best_wpm > user_entry.best_wpm
                ).count()
                user_rank = rank + 1

    return render_template('leaderboard.html', entries=entries,
                           period=period, mode=mode, difficulty=difficulty,
                           user_entry=user_entry, user_rank=user_rank)


# ── Stats ──
@stats_bp.route('/')
@login_required
def index():
    records = TrainingRecord.query.filter_by(
        user_id=current_user.id, is_valid=True
    ).order_by(desc(TrainingRecord.created_at)).all()

    thirty_days_ago = datetime.now(timezone.utc) - timedelta(days=30)
    daily_stats = db.session.query(
        func.date(TrainingRecord.created_at).label('day'),
        func.avg(TrainingRecord.wpm).label('avg_wpm'),
        func.avg(TrainingRecord.accuracy).label('avg_acc'),
        func.count().label('count')
    ).filter(
        TrainingRecord.user_id == current_user.id,
        TrainingRecord.is_valid == True,
        TrainingRecord.created_at >= thirty_days_ago
    ).group_by(func.date(TrainingRecord.created_at)).all()

    chart_data = [{
        'date': str(s.day),
        'wpm': round(float(s.avg_wpm or 0), 1),
        'accuracy': round(float(s.avg_acc or 0), 1),
        'count': s.count
    } for s in daily_stats]

    error_analysis = {}
    for r in records[:50]:
        if r.error_chars:
            for ch in r.error_chars:
                if ch.strip():
                    error_analysis[ch] = error_analysis.get(ch, 0) + 1
    top_errors = sorted(error_analysis.items(), key=lambda x: -x[1])[:15]

    return render_template('stats.html', records=records[:50],
                           chart_data=chart_data, top_errors=top_errors)


# ── Diagnosis ──
@stats_bp.route('/diagnosis')
@login_required
def diagnosis():
    records = TrainingRecord.query.filter_by(
        user_id=current_user.id, is_valid=True
    ).order_by(desc(TrainingRecord.created_at)).all()

    error_analysis = {}
    for r in records:
        if r.error_chars:
            for ch in r.error_chars:
                if ch.strip():
                    error_analysis[ch] = error_analysis.get(ch, 0) + 1
    top_errors = sorted(error_analysis.items(), key=lambda x: -x[1])[:20]

    KEYBOARD_ROWS = [
        ['q','w','e','r','t','y','u','i','o','p'],
        ['a','s','d','f','g','h','j','k','l'],
        ['z','x','c','v','b','n','m'],
    ]
    key_errors = {}
    for ch, cnt in error_analysis.items():
        key_errors[ch.lower()] = cnt
    max_err = max(error_analysis.values()) if error_analysis else 1

    error_history = []
    for r in records[:100]:
        if r.error_chars:
            error_history.append({
                'time': r.created_at.strftime('%m-%d %H:%M'),
                'title': r.text_title or '自定义',
                'chars': r.error_chars,
                'count': len([c for c in r.error_chars if c.strip()])
            })

    suggestions = []
    if key_errors:
        weak_keys = sorted(key_errors.items(), key=lambda x: -x[1])[:5]
        suggestions.append(f"重点练习按键: {', '.join([k for k,v in weak_keys])}")
    if error_analysis:
        most_err = sorted(error_analysis.items(), key=lambda x: -x[1])[:3]
        suggestions.append(f"高频错误字符: {', '.join([k for k,v in most_err])}")
    total_errs = sum(error_analysis.values())
    if total_errs > 0:
        suggestions.append(f"累计发现 {total_errs} 个错误字符，建议每天进行错题专练")

    return render_template('diagnosis.html', top_errors=top_errors,
                           keyboard_rows=KEYBOARD_ROWS, key_errors=key_errors,
                           max_err=max_err, error_history=error_history,
                           suggestions=suggestions)


# ── Training Library ──
@train_bp.route('/library')
@login_required
def library():
    LIBRARY_SECTIONS = [
        {"name": "基础键位区", "icon": "\u2328", "desc": "基准键特训、数字键速打、符号组合练习", "exercises": [
            {"title": "基准键位训练", "text_title": "基准键位训练", "mode": "word"},
            {"title": "常用单词速打", "text_title": "常用单词速打", "mode": "word"},
            {"title": "数字键练习", "text_title": "数字键练习", "mode": "word"},
            {"title": "符号组合练习", "text_title": "符号组合练习", "mode": "word"},
        ]},
        {"name": "主题素材区", "icon": "\U0001f4d6", "desc": "经典散文、新闻资讯、文化读物", "exercises": [
            {"title": "英文经典散文", "text_title": "英文经典散文", "mode": "article"},
            {"title": "中文经典散文", "text_title": "中文经典散文", "mode": "article"},
            {"title": "英文新闻摘要", "text_title": "英文新闻摘要", "mode": "article"},
            {"title": "中文科技新闻", "text_title": "中文科技新闻", "mode": "article"},
        ]},
        {"name": "程序员专区", "icon": "\U0001f4bb", "desc": "Python / Java / JS 代码片段、编程语言关键字速打", "exercises": [
            {"title": "Python 基础语法", "text_title": "Python 基础语法", "mode": "code"},
            {"title": "JavaScript ES6+", "text_title": "JavaScript ES6+", "mode": "code"},
            {"title": "Python 数据处理", "text_title": "Python 数据处理", "mode": "code"},
            {"title": "SQL 查询语句", "text_title": "SQL 查询语句", "mode": "code"},
        ]},
        {"name": "限时冲刺区", "icon": "\u23f1", "desc": "30秒 / 60秒 / 120秒固定时长挑战", "exercises": [
            {"title": "30秒极速冲刺", "text_title": "冲刺-英文短文A", "mode": "sprint_30", "sprint": 30},
            {"title": "60秒速度挑战", "text_title": "冲刺-英文短文B", "mode": "sprint_60", "sprint": 60},
            {"title": "120秒耐力赛", "text_title": "冲刺-中文短文", "mode": "sprint_120", "sprint": 120},
        ]},
        {"name": "自定义文本", "icon": "\u270f\ufe0f", "desc": "粘贴任意文字/代码，即刻生成专属训练", "exercises": [
            {"title": "自定义输入", "text_title": "", "mode": "custom"},
        ]},
        {"name": "错题专练区", "icon": "\U0001f3af", "desc": "自动聚合历史错误，生成针对性训练", "exercises": [
            {"title": "错题强化训练", "text_title": "", "mode": "error_review"},
        ]},
    ]
    return render_template('library.html', sections=LIBRARY_SECTIONS)

# ── Workshop ──
@train_bp.route('/workshop')
@login_required
def workshop():
    return render_template('workshop.html')


@train_bp.route('/api/workshop/generate', methods=['POST'])
@login_required
def api_workshop_generate():
    data = request.get_json(silent=True) or {}
    topic = (data.get('topic') or '').strip()
    language = data.get('language', 'zh')
    category = data.get('category', 'article')
    difficulty = data.get('difficulty', 2)
    if not topic:
        return jsonify({'error': '请输入主题后再生成。'}), 400
    if len(topic) > 120:
        return jsonify({'error': '主题过长，建议不超过120字。'}), 400
    api_key = os.environ.get('ZHIPUAI_API_KEY') or current_app.config.get('ZHIPUAI_API_KEY')
    if not api_key:
        return jsonify({'error': 'AI 服务未配置 API Key。'}), 500
    language_hint = 'English' if language == 'en' else 'Chinese'
    category_hint = {'article': 'paragraph/article', 'word': 'word list', 'code': 'code snippet'}.get(category, 'paragraph/article')
    difficulty_hint = {1: 'beginner', 2: 'intermediate', 3: 'advanced'}.get(difficulty, 'intermediate')
    system_prompt = 'You are an AI typing training content generator. Follow the output format exactly: first show thinking, then output JSON in <content> tags.'
    user_prompt = (
        "Generate a " + difficulty_hint + " " + category_hint + " typing text in "
        + language_hint + " about \"" + topic + "\".\n"
        "\n"
        "Format:\n"
        "<thinking>\nBrief 2-3 sentence reasoning about your approach.\n</thinking>\n"
        "<content>\n{"
        "\"title\": \"short title\", "
        "\"content\": \"200-300 chars of training text (Chinese) or 300-450 (English)\", "
        "\"language\": \"" + language + "\", "
        "\"difficulty\": " + str(difficulty) + ", "
        "\"category\": \"" + category + "\"}\n"
        "</content>\n"
        "\n"
        "Content must be plain text with real knowledge facts, no markdown."
    )
    try:
        client = ZhipuAI(api_key=api_key)

        def generate_stream():
            collected = []
            phase = 'thinking'
            try:
                stream = client.chat.completions.create(
                    model='GLM-4-Flash',
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_prompt},
                    ],
                    temperature=0.7,
                    max_tokens=1500,
                    stream=True,
                )
                buffer = ''
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                        token = chunk.choices[0].delta.content
                        collected.append(token)
                        buffer += token
                        if phase == 'thinking':
                            if '</thinking>' in buffer:
                                yield 'data: ' + json.dumps({'type': 'thinking_done'}) + '\n\n'
                                phase = 'content'
                                after = buffer.split('</thinking>', 1)[1]
                                if after.strip():
                                    yield 'data: ' + json.dumps({'type': 'content_chunk', 'text': after}) + '\n\n'
                            else:
                                yield 'data: ' + json.dumps({'type': 'thinking_chunk', 'text': token}) + '\n\n'
                        else:
                            if '</content>' not in token:
                                yield 'data: ' + json.dumps({'type': 'content_chunk', 'text': token}) + '\n\n'

                raw = ''.join(collected).strip()
                try:
                    cs = raw.index('<content>')
                    ce = raw.index('</content>')
                    parsed = json.loads(raw[cs+9:ce].strip())
                except (ValueError, json.JSONDecodeError):
                    try:
                        s = raw.index('{')
                        e = raw.rindex('}') + 1
                        parsed = json.loads(raw[s:e])
                    except Exception:
                        yield 'data: ' + json.dumps({'type': 'error', 'message': 'AI 返回内容解析失败'}) + '\n\n'
                        return
                required = ('title', 'content', 'language', 'difficulty', 'category')
                if not all(k in parsed for k in required):
                    yield 'data: ' + json.dumps({'type': 'error', 'message': 'AI 返回字段不完整'}) + '\n\n'
                    return
                parsed['difficulty'] = int(parsed.get('difficulty', difficulty)) if int(parsed.get('difficulty', difficulty)) in (1,2,3) else difficulty
                parsed['category'] = parsed.get('category', category) if parsed.get('category', category) in ('article','word','code') else category
                parsed['language'] = parsed.get('language', language) if parsed.get('language', language) in ('en','zh') else language
                parsed['id'] = 0
                yield 'data: ' + json.dumps({'type': 'done', 'data': parsed}) + '\n\n'
            except Exception as e:
                yield 'data: ' + json.dumps({'type': 'error', 'message': str(e)}) + '\n\n'

        return Response(generate_stream(), mimetype='text/event-stream',
                       headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
    except Exception as e:
        return jsonify({'error': 'AI 请求失败，请稍后再试。', 'detail': str(e)}), 500


@train_bp.route('/api/review', methods=['POST'])
@login_required
def api_review():
    """AI Training Review Coach - generate personalized review after training"""
    data = request.get_json(silent=True) or {}
    wpm = data.get('wpm', 0)
    accuracy = data.get('accuracy', 0)
    total_time = data.get('total_time', 0)
    total_chars = data.get('total_chars', 0)
    correct_chars = data.get('correct_chars', 0)
    error_chars = data.get('error_chars', '')
    max_combo = data.get('max_combo', 0)
    text_title = data.get('text_title', '')
    language = data.get('language', 'zh')
    difficulty = data.get('difficulty', 1)
    error_char_list = data.get('error_char_list', [])  # [{ch, atCombo}, ...]

    api_key = os.environ.get('ZHIPUAI_API_KEY') or current_app.config.get('ZHIPUAI_API_KEY')
    if not api_key:
        return jsonify({'error': 'AI 服务未配置 API Key。'}), 500

    # Build error analysis string
    error_analysis = ''
    if error_chars:
        error_analysis = f'错误字符: {error_chars}'
    if error_char_list:
        error_details = []
        for item in error_char_list[:20]:
            ch = item.get('ch', '')
            combo = item.get('atCombo', 0)
            if ch.strip():
                error_details.append(f"'{ch}'(连击{combo}时断)")
        if error_details:
            error_analysis += '\n错误详情: ' + ', '.join(error_details)

    wrong_chars = total_chars - correct_chars
    combo_rate = round(max_combo / total_chars * 100, 1) if total_chars > 0 else 0

    system_prompt = (
        '你是一位专业的打字训练教练。根据学员的训练数据，给出专业、具体、有建设性的复盘分析。'
        '用中文回复，语气亲切专业，像一位私人教练。'
        '必须严格按照指定格式输出。'
    )

    user_prompt = (
        f'请分析以下训练数据并给出复盘报告：\n'
        f'\n'
        f'训练主题: {text_title}\n'
        f'语言: {"中文" if language == "zh" else "英文"}\n'
        f'难度: {difficulty}级\n'
        f'WPM(每分钟字数): {wpm}\n'
        f'准确率: {accuracy}%\n'
        f'用时: {total_time}秒\n'
        f'总字数: {total_chars}\n'
        f'正确字数: {correct_chars}\n'
        f'错误字数: {wrong_chars}\n'
        f'最高连击: {max_combo}\n'
        f'连击率: {combo_rate}%\n'
        f'{error_analysis}\n'
        f'\n'
        f'输出格式:\n'
        f'<thinking>\n'
        f'简要分析思路(2-3句话)\n'
        f'</thinking>\n'
        f'<review>\n'
        f'## 本局表现总评\n'
        f'(2-3句话总结优势和问题)\n'
        f'\n'
        f'## 薄弱环节定位\n'
        f'(分析错误字符、连击断点等，定位具体问题)\n'
        f'\n'
        f'## 针对性提升建议\n'
        f'(给出2-3条具体可执行的建议)\n'
        f'\n'
        f'## 下一局目标\n'
        f'(推荐一个具体可量化的目标)\n'
        f'</review>'
    )

    try:
        client = ZhipuAI(api_key=api_key)

        def generate_stream():
            collected = []
            phase = 'thinking'
            try:
                stream = client.chat.completions.create(
                    model='GLM-4-Flash',
                    messages=[
                        {'role': 'system', 'content': system_prompt},
                        {'role': 'user', 'content': user_prompt},
                    ],
                    temperature=0.6,
                    max_tokens=1500,
                    stream=True,
                )
                buffer = ''
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                        token = chunk.choices[0].delta.content
                        collected.append(token)
                        buffer += token
                        if phase == 'thinking':
                            if '</thinking>' in buffer:
                                yield 'data: ' + json.dumps({'type': 'thinking_done'}) + '\n\n'
                                phase = 'review'
                                after = buffer.split('</thinking>', 1)[1]
                                if after.strip():
                                    yield 'data: ' + json.dumps({'type': 'review_chunk', 'text': after}) + '\n\n'
                            else:
                                yield 'data: ' + json.dumps({'type': 'thinking_chunk', 'text': token}) + '\n\n'
                        else:
                            if '</review>' not in token:
                                yield 'data: ' + json.dumps({'type': 'review_chunk', 'text': token}) + '\n\n'

                raw = ''.join(collected).strip()
                # Extract review content
                try:
                    rs = raw.index('<review>')
                    re_idx = raw.index('</review>')
                    review_text = raw[rs+8:re_idx].strip()
                except ValueError:
                    review_text = raw
                yield 'data: ' + json.dumps({'type': 'done', 'review': review_text}) + '\n\n'
            except Exception as e:
                yield 'data: ' + json.dumps({'type': 'error', 'message': str(e)}) + '\n\n'

        return Response(generate_stream(), mimetype='text/event-stream',
                       headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
    except Exception as e:
        return jsonify({'error': 'AI 请求失败。', 'detail': str(e)}), 500


# ── Admin ──

def _admin_log(action, target='', detail=''):
    if current_user.is_authenticated and current_user.is_admin:
        db.session.add(AdminLog(admin_id=current_user.id, action=action, target=target, detail=detail))
        db.session.commit()

@admin_bp.route('/')
@login_required
def index():
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/dashboard')
@login_required
def dashboard():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    from datetime import date
    today = date.today()
    today_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)
    total_users = User.query.count()
    active_today = db.session.query(func.count(func.distinct(TrainingRecord.user_id))).filter(
        TrainingRecord.created_at >= today_start, TrainingRecord.is_valid == True).scalar() or 0
    records_today = TrainingRecord.query.filter(
        TrainingRecord.created_at >= today_start, TrainingRecord.is_valid == True).count()
    total_records = TrainingRecord.query.filter_by(is_valid=True).count()
    avg_wpm = db.session.query(func.avg(TrainingRecord.wpm)).filter_by(is_valid=True).scalar() or 0
    max_wpm = db.session.query(func.max(TrainingRecord.wpm)).filter_by(is_valid=True).scalar() or 0
    text_count = TrainingText.query.count()
    admin_count = User.query.filter_by(is_admin=True).count()

    RANK_TIERS_LIST = [('王者',), ('钻石',), ('黄金',), ('白银',), ('青铜',)]
    tier_dist = []
    for (tier_name,) in RANK_TIERS_LIST:
        cnt = 0
        for u in User.query.all():
            if u.rank_tier[0] == tier_name:
                cnt += 1
        tier_dist.append((tier_name, cnt))

    trend = db.session.query(
        func.date(TrainingRecord.created_at).label('day'),
        func.count().label('count')
    ).filter(TrainingRecord.created_at >= datetime.now(timezone.utc) - timedelta(days=7),
             TrainingRecord.is_valid == True
    ).group_by(func.date(TrainingRecord.created_at)).all()
    trend_data = [{'date': str(t.day), 'count': t.count} for t in trend]

    recent_records = TrainingRecord.query.filter_by(is_valid=True).order_by(desc(TrainingRecord.created_at)).limit(10).all()

    return render_template('admin_dashboard.html',
        stats={'total_users': total_users, 'active_today': active_today, 'records_today': records_today,
               'total_records': total_records, 'avg_wpm': round(float(avg_wpm), 1),
               'max_wpm': round(float(max_wpm), 1), 'text_count': text_count, 'admin_count': admin_count,
               'tier_dist': tier_dist},
        trend_data=trend_data, recent_records=recent_records)


@admin_bp.route('/users')
@login_required
def manage_users():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    users = User.query.order_by(User.created_at.desc()).all()
    user_data = []
    for u in users:
        user_data.append({
            'id': u.id, 'username': u.username, 'nickname': u.nickname, 'email': u.email,
            'is_admin': u.is_admin, 'is_banned': u.is_banned, 'created_at': u.created_at,
            'rank_tier': u.rank_tier, 'best_wpm': u.best_wpm_val, 'record_count': u.record_count
        })
    return render_template('admin_users.html', users=user_data)


@admin_bp.route('/toggle-ban/<int:user_id>', methods=['POST'])
@login_required
def toggle_ban(user_id):
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    user = db.session.get(User, user_id)
    if user and user.id != current_user.id:
        user.is_banned = not user.is_banned
        _admin_log('toggle_ban', user.username, str(user.is_banned))
        flash(f'用户 {user.username} 已{"封禁" if user.is_banned else "解封"}')
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/make-admin/<int:user_id>', methods=['POST'])
@login_required
def make_admin(user_id):
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    user = db.session.get(User, user_id)
    if user:
        user.is_admin = not user.is_admin
        _admin_log('toggle_admin', user.username, str(user.is_admin))
        flash(f'用户 {user.username} 管理员权限已{"授予" if user.is_admin else "撤销"}')
    return redirect(url_for('admin.manage_users'))


@admin_bp.route('/texts')
@login_required
def manage_texts():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    all_texts = TrainingText.query.order_by(TrainingText.created_at.desc()).all()
    return render_template('admin_texts.html', texts=all_texts)


@admin_bp.route('/texts/add', methods=['POST'])
@login_required
def admin_add_text():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    title = request.form.get('title', '').strip()
    content_val = request.form.get('content', '').strip()
    language = request.form.get('language', 'en')
    difficulty = int(request.form.get('difficulty', 1))
    category = request.form.get('category', 'article')
    if title and content_val:
        t = TrainingText(title=title, content=content_val, language=language, difficulty=difficulty, category=category)
        db.session.add(t)
        _admin_log('add_text', title, f'{language}/{difficulty}/{category}')
        flash('素材已添加')
    return redirect(url_for('admin.manage_texts'))


@admin_bp.route('/texts/delete/<int:text_id>', methods=['POST'])
@login_required
def admin_delete_text(text_id):
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    t = db.session.get(TrainingText, text_id)
    if t:
        _admin_log('delete_text', t.title)
        db.session.delete(t)
        db.session.commit()
        flash('素材已删除')
    return redirect(url_for('admin.manage_texts'))


@admin_bp.route('/leaderboard')
@login_required
def manage_leaderboard():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    total_leaderboard = Leaderboard.query.count()
    today_start = datetime.combine(datetime.now(timezone.utc).date(), datetime.min.time()).replace(tzinfo=timezone.utc)
    today_records = TrainingRecord.query.filter(TrainingRecord.created_at >= today_start, TrainingRecord.is_valid == True).count()
    suspicious = TrainingRecord.query.filter(
        TrainingRecord.is_valid == True,
        (TrainingRecord.wpm > 200) | (TrainingRecord.accuracy > 100)
    ).order_by(desc(TrainingRecord.created_at)).limit(20).all()
    recent_records = TrainingRecord.query.filter_by(is_valid=True).order_by(desc(TrainingRecord.created_at)).limit(20).all()
    return render_template('admin_leaderboard.html', total_leaderboard=total_leaderboard,
                           today_records=today_records, suspicious=suspicious, recent_records=recent_records)


@admin_bp.route('/delete-record/<int:record_id>', methods=['POST'])
@login_required
def admin_delete_record(record_id):
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    r = db.session.get(TrainingRecord, record_id)
    if r:
        _admin_log('delete_record', f'record#{record_id}', f'wpm={r.wpm} user={r.user_id}')
        db.session.delete(r)
        db.session.commit()
        flash('记录已删除')
    return redirect(url_for('admin.manage_leaderboard'))


@admin_bp.route('/settings', methods=['GET'])
@login_required
def manage_settings():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    keys = ['site_name', 'site_slogan', 'site_footer', 'lb_refresh', 'max_time', 'max_wpm', 'min_time']
    settings = {k: AdminSetting.get(k) for k in keys}
    return render_template('admin_settings.html', settings=settings)


@admin_bp.route('/settings/save', methods=['POST'])
@login_required
def admin_save_settings():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    for key in ['site_name', 'site_slogan', 'site_footer', 'lb_refresh', 'max_time', 'max_wpm', 'min_time']:
        val = request.form.get(key, '')
        if val:
            AdminSetting.set(key, val)
    _admin_log('update_settings', 'system', str(dict(request.form)))
    flash('设置已保存')
    return redirect(url_for('admin.manage_settings'))


@admin_bp.route('/logs')
@login_required
def manage_logs():
    if not current_user.is_admin:
        return redirect(url_for('main.index'))
    logs = AdminLog.query.order_by(desc(AdminLog.created_at)).limit(100).all()
    return render_template('admin_logs.html', logs=logs)











