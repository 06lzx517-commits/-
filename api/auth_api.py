from flask import Blueprint, request, jsonify
from models import db, Emperor
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required

auth_bp = Blueprint('auth_api', __name__)


# -----------------
# 1. 注册 API
# -----------------
@auth_bp.route('/auth/register', methods=['POST'])
def register():
    """ 注册一个新皇帝 """
    data = request.json
    username = data.get('username')
    password = data.get('password')
    display_name = data.get('display_name')

    if not username or not password or not display_name:
        return jsonify({"error": "必须提供用户名和密码和你要取的皇帝名字"}), 400

    # 检查皇帝是否已存在
    if db.session.query(Emperor).filter_by(username=username).first():
        return jsonify({"error": "该用户名已被注册"}), 400

    # 创建新皇帝
    # 我们使用 seed.py 中相同的哈希方法
    hashed_pw = generate_password_hash(password, method='pbkdf2:sha256')

    new_emperor = Emperor(
        username=username,
        display_name=display_name,
        password_hash=hashed_pw
    )

    try:
        db.session.add(new_emperor)
        db.session.commit()
        return jsonify({"message": f"皇帝 {display_name}(账号{username}) 注册成功！"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"注册时出错: {e}"}), 500


# -----------------
# 2. 登录 API
# -----------------
@auth_bp.route('/auth/login', methods=['POST'])
def login():
    """ 皇帝登录并获取 JWT 令牌 """
    data = request.json
    username = data.get('username')
    password = data.get('password')

    if not username or not password:
        return jsonify({"error": "必须提供用户名和密码"}), 400

    # 1. 查找皇帝
    emperor = db.session.query(Emperor).filter_by(username=username).first()

    # 2. 验证皇帝是否存在，并检查密码哈希值
    if not emperor or not check_password_hash(emperor.password_hash, password):
        return jsonify({"error": "用户名或密码错误"}), 401  # 401 Unauthorized

    # 3. 密码正确！创建 JWT 令牌
    # 我们把皇帝的 ID 作为 "identity" 存入令牌
    access_token = create_access_token(identity=str(emperor.id))

    return jsonify({
        "message": f"欢迎回来, {username}！",
        "access_token": access_token
    }), 200