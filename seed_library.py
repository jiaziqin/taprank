from app import create_app
from app.database import db, TrainingText

app = create_app()
with app.app_context():
    items = [
        # 基础键位区
        {'title':'基准键位训练','content':'asdf jkl; asdf jkl; fjdk sl;a asdf jkl; fdsa ;lkj fdsa ;lkj ask; fjds a;lk fjds a;lk asdf jkl; fdsa ;lkj ask; fjds a;lk asdf jkl;','language':'en','difficulty':1,'category':'word'},
        {'title':'常用单词速打','content':'the is are was were have has had will would can could should may might shall must and but or not no yes all each every both few more most other some such than too very much many well also just still even so only really','language':'en','difficulty':1,'category':'word'},
        {'title':'数字键练习','content':'1234567890 0987654321 13579 24680 1122334455 1234567890 9876543210 5566778899 111222333444 12 13 14 15 16 17 18 19 20 21 22 23 24 25 30 40 50 60 70 80 90 100','language':'en','difficulty':1,'category':'word'},
        {'title':'符号组合练习','content':'.,;:!?\'"-()[]{}@#$%^&*+=/\\|<>~`_ hi! how are you? i\'m fine, thanks. email: user@domain.com price: $99.99 (20%) [note] {important} 100% #1 @user *bold* ~italic~ a+b=c d/e f*g','language':'en','difficulty':2,'category':'word'},

        # 主题素材区
        {'title':'英文经典散文','content':'In the beginning was the Word, and the Word was with God, and the Word was God. All things were made through him, and without him was not any thing made that was made. In him was life, and the life was the light of men. The light shines in the darkness, and the darkness has not overcome it.','language':'en','difficulty':2,'category':'article'},
        {'title':'中文经典散文','content':'盼望着，盼望着，东风来了，春天的脚步近了。一切都像刚睡醒的样子，欣欣然张开了眼。山朗润起来了，水涨起来了，太阳的脸红起来了。小草偷偷地从土里钻出来，嫩嫩的，绿绿的。园子里，田野里，瞧去，一大片一大片满是的。','language':'zh','difficulty':2,'category':'article'},
        {'title':'英文新闻摘要','content':'Global markets rallied on Tuesday as investors reacted positively to the latest economic data showing steady growth across major economies. The technology sector led the gains, with several major companies reporting better than expected quarterly earnings. Analysts remain cautiously optimistic about the outlook for the remainder of the year.','language':'en','difficulty':2,'category':'article'},
        {'title':'中文科技新闻','content':'近日，中国科学家在量子计算领域取得重大突破，成功研制出新一代量子处理器。该处理器拥有超过一百个量子比特，在特定计算任务上的速度是传统超级计算机的数百万倍。这一成果标志着中国在量子科技领域已跻身世界前列，将为未来量子互联网的发展奠定坚实基础。','language':'zh','difficulty':3,'category':'article'},

        # 程序员专区
        {'title':'Python 基础语法','content':'def greet(name):\n    """Greet a person by name."""\n    return f"Hello, {name}!"\n\nfor i in range(10):\n    print(greet(f"User {i}"))\n\nnumbers = [x**2 for x in range(20) if x % 2 == 0]\nprint(f"Squares: {numbers}")','language':'en','difficulty':2,'category':'code'},
        {'title':'JavaScript ES6+','content':'const users = [\n  { name: "Alice", age: 25, role: "admin" },\n  { name: "Bob", age: 30, role: "user" },\n  { name: "Carol", age: 28, role: "user" }\n];\n\nconst admins = users.filter(u => u.role === "admin");\nconst names = users.map(u => u.name.toUpperCase());\nconst totalAge = users.reduce((sum, u) => sum + u.age, 0);','language':'en','difficulty':2,'category':'code'},
        {'title':'Python 数据处理','content':'import pandas as pd\nimport numpy as np\n\ndf = pd.read_csv("data.csv")\nfiltered = df[df["age"] > 18]\nstats = filtered.groupby("city").agg({\n    "salary": ["mean", "max", "min"],\n    "name": "count"\n}).round(2)\nprint(stats.to_string())','language':'en','difficulty':3,'category':'code'},
        {'title':'SQL 查询语句','content':'SELECT u.name, u.email,\n       COUNT(o.id) AS total_orders,\n       SUM(o.amount) AS total_spent\nFROM users u\nLEFT JOIN orders o ON u.id = o.user_id\nWHERE u.created_at >= \'2024-01-01\'\nGROUP BY u.id\nHAVING total_orders > 5\nORDER BY total_spent DESC\nLIMIT 20;','language':'en','difficulty':3,'category':'code'},

        # 限时冲刺 - 复用已有文章类文本
        {'title':'冲刺-英文短文A','content':'The sun rose slowly over the mountains, painting the sky in shades of orange and pink. Birds began their morning songs as the world slowly awakened from its nighttime slumber. Fresh dew glistened on every leaf and flower, creating a magical scene that reminded everyone of nature beauty.','language':'en','difficulty':1,'category':'article'},
        {'title':'冲刺-英文短文B','content':'Technology has transformed every aspect of our daily lives. From smartphones that connect us instantly to loved ones across the globe, to artificial intelligence that helps us make better decisions, the digital revolution continues to reshape how we work, learn, and communicate with each other.','language':'en','difficulty':2,'category':'article'},
        {'title':'冲刺-中文短文','content':'春风拂面，万物复苏。公园里的樱花竞相绽放，粉白相间的花瓣随风飘落，铺成一条浪漫的花径。远处传来孩子们的欢笑声，老人们在树下悠闲地下棋品茶。春天总是给人带来希望和活力，让人忍不住想要出去走走，感受大自然的美好。','language':'zh','difficulty':2,'category':'article'},

        # 错题专练 - 特殊标记
        {'title':'错题专练素材','content':'the quick brown fox jumps over lazy dog how vexingly quick daft zebras jump pack my box with five dozen liquor jugs practice makes perfect when you type every day with focus and determination','language':'en','difficulty':1,'category':'word'},
    ]

    added = 0
    for t in items:
        exists = TrainingText.query.filter_by(title=t['title']).first()
        if not exists:
            db.session.add(TrainingText(**t))
            added += 1
    db.session.commit()
    print(f'Added {added} library texts, total now: {TrainingText.query.count()}')
