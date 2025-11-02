from flask import Flask
from models import db  # 导入我们刚刚创建的 db 对象
from api.concubine_api import concubine_bp
from api.auth_api import auth_bp
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_apscheduler import APScheduler
import os
from dotenv import load_dotenv

load_dotenv()

def create_app():
    app = Flask(__name__)
    # --- 0. 配置调度器 ---
    # 我们告诉调度器，我们的任务定义在 'jobs.py' 文件里
    db_url = os.getenv('DATABASE_URL')
    app.config['SCHEDULER_JOBSTORES'] = {
        'default': {
            'type': 'sqlalchemy',
            'url': db_url
        }
    }
    app.config['SCHEDULER_API_ENABLED'] = True
    # --- 1. 配置数据库 ---
    # 格式: 'mysql+mysqlclient://<用户名>:<密码>@<主机地址>:<端口>/<数据库名>'
    # (如果你用 PyMySQL, 驱动是 mysql+pymysql)
    # (重要：请先在 MySQL 中手动创建好 'emperor_simulator' 这个数据库)
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False  # 关闭不必要的性能开销

    # --- 2. 配置豆包 AI ---
    # (重要：请替换成你自己的 API Key，最好使用环境变量)
    app.config['DOUBAO_API_KEY'] = os.getenv('DOUBAO_API_KEY')
    app.config['DOUBAO_API_URL'] = 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'
    app.config['DOUBAO_DEFAULT_MODEL'] = 'doubao-1.5-lite-32k-250115'

    # --- 3. 配置JWT密钥 ---
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')
    jwt = JWTManager(app) #初始化

    # --- 4. 关联 app 与 db ---
    db.init_app(app)

    migrate = Migrate(app, db)

    # --- 5. 初始化并启动调度器 ---
    scheduler = APScheduler()
    scheduler.init_app(app)

    if not scheduler.get_job('decrease_intimacy_job'):
        # 注册任务
        scheduler.add_job(
            id='decrease_intimacy_job',  # 任务的唯一 ID
            func='jobs:decrease_intimacy_job',  # 任务的路径: '文件名:函数名'
            trigger='interval',  # 触发器类型：间隔
            hours=24  # 间隔时间：每 24 小时
            # (为了测试，你可以先改成 seconds=30，即每 30 秒运行一次)
        )

    scheduler.start()  # ⬅️ 启动调度器

    # --- 6. 注册蓝图 (Blueprints) ---
    app.register_blueprint(concubine_bp, url_prefix='/api')
    app.register_blueprint(auth_bp, url_prefix='/api')

    @app.route('/')
    def index():
        return "皇帝模拟器后端 API 正在运行！"

    return app


# --- 主程序入口 ---
if __name__ == '__main__':
    app = create_app()

    app.run(debug=True)  # 以调试模式运行