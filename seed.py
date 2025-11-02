from app import create_app
from models import db, Emperor, Concubine, EmperorConcubine
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash


def seed_database():
    """清空并填充数据库以进行测试"""
    app = create_app()
    with app.app_context():
        print("正在清空旧数据 (不清空表结构)...")

        # 我们必须按“外键”依赖的倒序来清空
        try:
            db.session.query(EmperorConcubine).delete()
            db.session.query(Concubine).delete()
            db.session.query(Emperor).delete()
            db.session.commit()
            print("旧数据清空完毕。")
        except Exception as e:
            db.session.rollback()
            print(f"清空数据时出错: {e}。可能表还未创建？请先运行 'flask db upgrade'。")
            return

        print("正在填充新数据...")

        # --- 1. 创建皇帝 ---
        hashed_pw = generate_password_hash('password123', method='pbkdf2:sha256')
        emperor1 = Emperor(username='test_emperor', password_hash=hashed_pw)
        db.session.add(emperor1)

        # --- 2. 创建妾室“图鉴” ---
        concubine1 = Concubine(
            name='甄嬛',
            title='贵人',
            personality_prompt='你是一个聪明、谨慎、善于诗词的女子。你对皇帝的感情很复杂，既有爱慕也有防备。你说话总是点到为止，富有深意。',
            unlock_requirement=0
        )
        concubine2 = Concubine(
            name='眉庄',
            title='贵人',
            personality_prompt='你是一个端庄、稳重、外冷内热的女子。你对皇帝很尊敬，但内心有自己的骄傲。你喜欢谈论书籍和菊花。',
            unlock_requirement=50  # 设定一个解锁门槛
        )
        db.session.add_all([concubine1, concubine2])

        # 提交以获取 emperor1 和 concubine1/2 的 ID，相当于用print来测试了
        db.session.commit()
        print(f"皇帝 ID: {emperor1.id} (应该是 1)")
        print(f"甄嬛 ID: {concubine1.id} (应该是 1)")
        print(f"眉庄 ID: {concubine2.id} (应该是 2)")

        # --- 3. 建立“关系” (解锁甄嬛) ---
        relation1 = EmperorConcubine(
            emperor_id=emperor1.id,
            concubine_id=concubine1.id,
            intimacy=10,
            status='unlocked',  # 甄嬛是解锁状态
            last_interact_at=datetime.now(timezone.utc)
        )

        # 眉庄是锁定的 (我们在 EmperorConcubine 模型中设置了 status 默认是 'locked')
        relation2 = EmperorConcubine(
            emperor_id=emperor1.id,
            concubine_id=concubine2.id
        )
        db.session.add_all([relation1, relation2])

        # --- 4. 最终提交 ---
        db.session.commit()

        print("=" * 30)
        print("数据库填充成功！")
        print(f"皇帝 '{emperor1.username}' (ID: {emperor1.id}) 已创建。")
        print(f"妾室 '{concubine1.name}' (ID: {concubine1.id}) 已为该皇帝解锁。")
        print(f"妾室 '{concubine2.name}' (ID: {concubine2.id}) 处于锁定状态。")
        print("=" * 30)


if __name__ == '__main__':
    seed_database()