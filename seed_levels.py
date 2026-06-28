from app import create_app
from app.database import db, TrainingText

app = create_app()
with app.app_context():
    # Delete old texts that match level titles
    level_titles = [
        'Level1-初识键盘', 'Level2-键位熟悉', 'Level3-速度起步',
        'Level4-英文短句', 'Level5-常用单词', 'Level6-中等段落',
        'Level7-中文文章', 'Level8-自然散文', 'Level9-综合提速',
        'Level10-深度阅读', 'Level11-代码特训', 'Level12-王者挑战',
    ]
    for title in level_titles:
        t = TrainingText.query.filter_by(title=title).first()
        if t:
            db.session.delete(t)

    levels = [
        # 青铜段
        {
            'title': 'Level1-初识键盘',
            'content': 'asdf jkl; asdf jkl; fjdk sl;a fjdk sl;a fjdk sl;a asdf jkl; fdsa ;lkj fdsa ;lkj asdf jkl; ask; fjds a;lk fjds a;lk ask; fjds asdf jkl; fjdk sl;a fdsa ;lkj',
            'language': 'en', 'difficulty': 1, 'category': 'word',
        },
        {
            'title': 'Level2-键位熟悉',
            'content': 'qwer uiop asdf ghjk zxcv nm qwer uiop asdf ghjk zxcv nm qaz wsx edc rfv tgb yhn ujm qaz wsx edc rfv tgb yhn ujm qwerty uiop asdfgh jklz xcvbn',
            'language': 'en', 'difficulty': 1, 'category': 'word',
        },
        {
            'title': 'Level3-速度起步',
            'content': 'the quick brown fox jumps over lazy dog the quick brown fox jumps over lazy dog pack my box with five dozen liquor jugs how vexingly quick daft zebras jump the five boxing wizards jump quickly',
            'language': 'en', 'difficulty': 1, 'category': 'word',
        },
        # 白银段
        {
            'title': 'Level4-英文短句',
            'content': 'I am a student and I like to read books every day. She went to the store to buy some fresh vegetables for dinner. The weather is nice today so we should go for a walk in the park.',
            'language': 'en', 'difficulty': 1, 'category': 'article',
        },
        {
            'title': 'Level5-常用单词',
            'content': 'about after again another begin below between change city close could dance every family group large mother never often place point right small still thing under where woman world write',
            'language': 'en', 'difficulty': 1, 'category': 'word',
        },
        {
            'title': 'Level6-中等段落',
            'content': 'Learning to type efficiently is a valuable skill in today digital world. Practice makes perfect when you focus on accuracy first and speed will follow naturally. Try to keep your fingers on the home row and develop muscle memory for each key position.',
            'language': 'en', 'difficulty': 2, 'category': 'article',
        },
        # 黄金段
        {
            'title': 'Level7-中文文章',
            'content': '在现代社会中，掌握打字技能已经成为每个人必备的基本能力。无论是学生写作业、职场人处理文档，还是程序员编写代码，快速准确的打字都能大大提高工作效率。每天坚持练习十五分钟，一个月后你就会发现明显的进步。',
            'language': 'zh', 'difficulty': 2, 'category': 'article',
        },
        {
            'title': 'Level8-自然散文',
            'content': '清晨的第一缕阳光透过窗帘的缝隙洒进房间，带来了一天中最温柔的问候。推开窗户，清新的空气扑面而来，远处的山峦在晨雾中若隐若现。鸟儿在枝头欢快地歌唱，仿佛在庆祝新一天的到来。大自然用它独特的方式提醒我们，每一天都是崭新的开始。',
            'language': 'zh', 'difficulty': 2, 'category': 'article',
        },
        {
            'title': 'Level9-综合提速',
            'content': 'Technology continues to reshape our world at an unprecedented pace. From artificial intelligence to quantum computing, breakthrough innovations are transforming industries and creating new possibilities. Adapting to these changes requires continuous learning and a willingness to embrace new tools and methodologies.',
            'language': 'en', 'difficulty': 2, 'category': 'article',
        },
        # 钻石段
        {
            'title': 'Level10-深度阅读',
            'content': '人工智能技术的飞速发展正在深刻改变着医疗、教育、金融等各个行业。深度学习算法能够从海量数据中识别复杂的模式，辅助医生进行疾病诊断，帮助教师制定个性化教学方案。然而，这些技术进步也带来了关于数据隐私、算法偏见和就业结构变化等深层次的社会问题，需要我们在推进技术创新的同时认真思考和妥善应对。',
            'language': 'zh', 'difficulty': 3, 'category': 'article',
        },
        {
            'title': 'Level11-代码特训',
            'content': 'def binary_search(arr, target):\n    left, right = 0, len(arr) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1',
            'language': 'en', 'difficulty': 3, 'category': 'code',
        },
        # 王者段
        {
            'title': 'Level12-王者挑战',
            'content': 'class EventEmitter:\n    def __init__(self):\n        self._events = {}\n    \n    def on(self, event, callback):\n        if event not in self._events:\n            self._events[event] = []\n        self._events[event].append(callback)\n        return self\n    \n    def emit(self, event, *args, **kwargs):\n        if event in self._events:\n            for callback in self._events[event]:\n                callback(*args, **kwargs)\n        return self\n    \n    def off(self, event, callback=None):\n        if event in self._events:\n            if callback:\n                self._events[event] = [cb for cb in self._events[event] if cb != callback]\n            else:\n                del self._events[event]\n        return self',
            'language': 'en', 'difficulty': 3, 'category': 'code',
        },
    ]

    added = 0
    for t in levels:
        exists = TrainingText.query.filter_by(title=t['title']).first()
        if not exists:
            db.session.add(TrainingText(**t))
            added += 1
    db.session.commit()
    print(f'Added {added} level texts')
