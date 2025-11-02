import requests
from flask import current_app  # 用于获取 app.config 中的配置


def get_doubao_reply(system_prompt, user_message, model_name="doubao-1.5-lite-32k-250115"):
    """
    调用豆包 AI API 获取回复

    :param system_prompt: 系统提示词 (即妾室的 personality_prompt)
    :param user_message: 用户的消息 (即皇帝说的话)
    :param model_name: 你在火山方舟选择的模型 ID
    :return: AI 的回复文本 (str)，如果失败则返回 None
    """

    # 1. 从 Flask app 配置中获取 API Key 和 URL
    #    我们稍后会在 app.py 中更新这些配置
    api_key = current_app.config.get('DOUBAO_API_KEY')
    api_url = current_app.config.get('DOUBAO_API_URL')

    if not api_key or not api_url:
        print("错误：DOUBAO_API_KEY 或 DOUBAO_API_URL 未在 app.config 中设置。")
        return None

    # 2. 构建请求 Headers (头部)
    #    这对应 curl -H "Authorization: Bearer ..."
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {api_key}'
    }

    # 3. 构建请求 Body (数据体)
    #    这对应 curl -d '{"model": ..., "messages": ...}'
    #    [核心] 我们把 "妾室性格" 放在 system role 中，把 "皇帝的话" 放在 user role 中
    payload = {
        "model": model_name,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_message
            }
        ],
        "stream": False  # 我们需要一次性返回，而不是流式返回
    }

    try:
        # 4. 发送 POST 请求
        response = requests.post(api_url, headers=headers, json=payload, timeout=30)

        # 5. 检查响应状态
        response.raise_for_status()  # 如果状态码不是 2xx，将抛出异常

        # 6. 解析 JSON 响应并返回 AI 的回复
        response_json = response.json()

        # 根据豆包的标准格式，回复在 "choices" 列表的第一个元素的 "message" 的 "content" 中
        if response_json.get("choices") and response_json["choices"][0].get("message"):
            ai_reply = response_json["choices"][0]["message"].get("content")
            return ai_reply.strip()
        else:
            print("错误：API 响应中未找到预期的 'content' 字段。")
            print("完整响应:", response_json)
            return None

    except requests.exceptions.HTTPError as http_err:
        print(f"HTTP 错误: {http_err}")
        print(f"响应内容: {response.text}")
        return None
    except requests.exceptions.RequestException as req_err:
        print(f"请求异常: {req_err}")
        return None
    except Exception as e:
        print(f"发生未知错误: {e}")
        return None