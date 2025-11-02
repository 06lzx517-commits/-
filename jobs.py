from models import db, EmperorConcubine
from datetime import datetime, timezone, timedelta
from app import create_app  # 导入 create_app 工厂函数


# -----------------------------------------------
# ⬇️ 这是我们的核心“冷落”逻辑 ⬇️
# -----------------------------------------------
def decrease_intimacy_job():
    """
    一个定时任务，用于降低长时间未互动的妾室的亲密度。
    """

    # ⚠️ 定时任务运行在 Flask 主程序之外，
    # 它需要“手动”创建一个 app 上下文才能访问数据库。
    app = create_app()
    with app.app_context():

        print(f"[{datetime.now(timezone.utc)}] 正在执行“冷落”任务...")

        # 1. 定义“冷落”的时间门槛，比如 7 天
        neglect_threshold = datetime.now(timezone.utc) - timedelta(days=7)

        # 2. 定义每次扣除的点数
        INTIMACY_DECREASE = 1

        try:
            # 3. 查找所有需要被“冷落”的记录
            #    条件: status 为 'unlocked'
            #    并且 last_interact_at 早于 7 天前
            relations_to_neglect = db.session.query(EmperorConcubine).filter(
                EmperorConcubine.status == 'unlocked',
                EmperorConcubine.last_interact_at < neglect_threshold
            ).all()

            if not relations_to_neglect:
                print("    -> 没有需要冷落的妾室。")
                return

            print(f"    -> 找到了 {len(relations_to_neglect)} 位需要冷落的妾室。")

            # 4. 循环扣除亲密度
            for relation in relations_to_neglect:
                # 确保亲密度不会低于 0
                if relation.intimacy > 0:
                    relation.intimacy -= INTIMACY_DECREASE
                    # (我们不更新 last_interact_at，因为玩家并没有互动)
                    db.session.add(relation)

            # 5. 提交数据库
            db.session.commit()
            print("    -> “冷落”任务执行完毕，亲密度已更新。")

        except Exception as e:
            db.session.rollback()
            print(f"    -> [错误] “冷落”任务执行失败: {e}")