from flask import Blueprint, request, jsonify, current_app
from models import db, Emperor, Concubine, EmperorConcubine
from services.doubao_service import get_doubao_reply
from datetime import datetime, timezone
from sqlalchemy.sql import func
from flask_jwt_extended import jwt_required, get_jwt_identity

# 1. 创建一个蓝图对象
concubine_bp = Blueprint('concubine_api', __name__)


# 2. 定义我们的聊天 API 路由
@concubine_bp.route('/concubine/chat', methods=['POST'])
@jwt_required()
def chat_with_concubine():
    # --- 1. 获取前端发来的 JSON 数据 ---
    data = request.json
    if not data or 'concubine_id' not in data or 'message' not in data:
        return jsonify({"error": "缺少参数: 'concubine_id' 和 'message' 是必需的"}), 400

    try:
        concubine_id = int(data.get('concubine_id'))
        user_message = data.get('message')
    except ValueError:
        return jsonify({"error": "参数格式错误: 'concubine_id' 必须是整数"}), 400

    # --- 2. 身份认证  ---
    current_emperor_id = get_jwt_identity()

    # --- 3. 查询数据库，确认关系 ---
    # 查找“皇帝1”和“妾室X”之间的“关系”记录
    relation = db.session.query(EmperorConcubine).filter_by(
        emperor_id=current_emperor_id,
        concubine_id=concubine_id
    ).first()

    if not relation:
        return jsonify({"error": "臣妾尚且为一介草民"}), 404  # Not Found

    if relation.status != 'unlocked':
        return jsonify({"error": "皇上 我还不属于您哦"}), 403  # Forbidden

    # --- 4. 获取妾室的 AI 设定 (Personality Prompt) ---
    # "relation.concubine" 会自动通过 SQLAlchemy 关系反向查到 Concubine 表
    concubine_info = relation.concubine
    if not concubine_info:
        return jsonify({"error": "内部错误：找不到妾室的基础信息"}), 500

    system_prompt = concubine_info.personality_prompt

    # --- 5. 调用豆包 AI 服务 ---
    model_name = current_app.config.get('DOUBAO_DEFAULT_MODEL')
    ai_reply = get_doubao_reply(system_prompt, user_message, model_name)

    if ai_reply is None:
        return jsonify({"error": "AI 服务调用失败，请稍后再试"}), 503  # Service Unavailable

    # --- 6. 更新数据库：增加亲密度、更新互动时间 ---
    INTIMACY_INCREASE = 5  # 每次对话固定增加 5 点亲密度

    try:
        relation.intimacy += INTIMACY_INCREASE
        relation.last_interact_at = datetime.now(timezone.utc)

        db.session.commit()  # 提交事务
    except Exception as e:
        db.session.rollback()  # 出错时回滚
        print(f"Database update error: {e}")
        return jsonify({"error": "数据库更新失败"}), 500

    # --- 7. 返回成功响应 ---
    return jsonify({
        "reply_message": ai_reply,
        "new_intimacy": relation.intimacy,
        "intimacy_increased_by": INTIMACY_INCREASE
    }), 200


@concubine_bp.route('/emperor/concubines', methods=['GET'])
@jwt_required()
def get_emperor_concubines():
    """
    获取当前皇帝已解锁的妾室列表
    """

    # --- 1. 身份认证 ---
    current_emperor_id = get_jwt_identity()

    # --- 2. 查询数据库 ---
    # 我们需要查找所有属于皇帝1，并且状态为 'unlocked' 的“关系”记录
    try:
        unlocked_relations = db.session.query(EmperorConcubine).filter_by(
            emperor_id=current_emperor_id,
            status='unlocked'  # ⬅️ 关键过滤条件
        ).all()

        # --- 3. 格式化输出 ---
        # 我们要把查询结果（包含很多数据库内部信息）
        # 转换成前端需要的、干净的 JSON 列表

        response_list = []
        for relation in unlocked_relations:
            # "relation.concubine" 会通过 SQLAlchemy 自动抓取关联的妾室信息
            concubine_info = relation.concubine

            if concubine_info:
                response_list.append({
                    "concubine_id": concubine_info.id,
                    "name": concubine_info.name,
                    "title": concubine_info.title,
                    "intimacy": relation.intimacy,  # 亲密度在“关系表”上
                    "avatar_url": concubine_info.avatar_url
                })

        # --- 4. 返回 JSON 列表 ---
        return jsonify(response_list), 200

    except Exception as e:
        print(f"Database query error: {e}")
        return jsonify({"error": "查询数据库时出错"}), 500


@concubine_bp.route('/concubine/check-unlock', methods=['POST'])
@jwt_required()
def check_concubine_unlock():
    """
    检查是否有新的妾室达到了解锁条件。
    """

    # --- 1. 身份认证  ---
    current_emperor_id = get_jwt_identity()

    try:
        # --- 2. 计算皇帝当前的“总亲密度” ---
        # 我们查询所有 'unlocked' 的关系，并使用 func.sum() 计算亲密度总和
        total_intimacy_query = db.session.query(
            func.sum(EmperorConcubine.intimacy)
        ).filter_by(
            emperor_id=current_emperor_id,
            status='unlocked'  # 只计算已解锁的
        ).scalar()  # .scalar() 会直接返回计算结果（或 None）

        # 如果皇帝还没有任何解锁的妾室，total_intimacy_query 可能是 None
        total_intimacy = total_intimacy_query or 0

        # --- 3. 查找所有“待解锁”的妾室 ---
        # 我们查找所有 'locked' 的关系
        locked_relations = db.session.query(EmperorConcubine).filter_by(
            emperor_id=current_emperor_id,
            status='locked'  # 只查找锁定的
        ).all()

        if not locked_relations:
            return jsonify({"message": "没有更多待解锁的妾室了"}), 200

        newly_unlocked_list = []  # 存放本次新解锁的妾室

        # --- 4. 循环检查门槛 ---
        for relation in locked_relations:
            # "relation.concubine" 会自动抓取妾室“图鉴”信息
            concubine_info = relation.concubine

            # 检查总亲密度是否达到了图鉴中的解锁要求
            if total_intimacy >= concubine_info.unlock_requirement:
                # 达到了！更新状态
                relation.status = 'unlocked'  # ⬅️ 核心逻辑
                db.session.add(relation)

                # 添加到返回列表中
                newly_unlocked_list.append({
                    "concubine_id": concubine_info.id,
                    "name": concubine_info.name,
                    "title": concubine_info.title,
                    "message": f"恭喜皇上，{concubine_info.name} 现已解锁！"
                })

        # --- 5. 提交数据库更改 ---
        if newly_unlocked_list:
            db.session.commit()  # 只有在真正解锁了新妾室时才提交
            return jsonify(newly_unlocked_list), 200
        else:
            # 总亲密度还不够，没有解锁任何新妾室
            return jsonify({"message": f"总亲密度 {total_intimacy}，尚未达到新妾室的解锁要求"}), 200

    except Exception as e:
        db.session.rollback()
        print(f"Check unlock error: {e}")
        return jsonify({"error": "检查解锁时出错"}), 500