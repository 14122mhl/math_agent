# ============================================================
# 文件名：app.py
# 功能：Flask 后端服务，处理登录、对话、CSV 日志存储
#       日志按日期分目录，每个学生每天一个独立文件
# ============================================================

import os
import csv
import re
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from dotenv import load_dotenv
from agent import get_response
from tools import classify_topic_logic as classify_topic

# 加载环境变量
load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app)

# 日志目录
LOG_DIR = "dialogue_logs"
if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

# ============================================================
# 1. 登录校验函数
# ============================================================

def validate_school(school):
    if not school or not school.strip():
        return False, "🏫 学校名称不能为空哦！"
    if not re.match(r'^[\u4e00-\u9fa5]+$', school.strip()):
        return False, "🏫 学校名称只能使用中文哦！"
    return True, ""

def validate_class(cls):
    if not cls or not cls.strip():
        return False, "📚 班级不能为空哦！"
    pattern = r'^[一二三四五六]年级[0-9]+班$'
    if not re.match(pattern, cls.strip()):
        return False, "📚 班级格式不对哦！请写：'五年级1班' 这样的格式"
    return True, ""

def validate_name(name):
    if not name or not name.strip():
        return False, "👦 姓名不能为空哦！"
    if not re.match(r'^[\u4e00-\u9fa5]{2,4}$', name.strip()):
        return False, "👦 姓名需要2-4个中文汉字哦！"
    return True, ""

def validate_student_id(sid):
    if not sid or not sid.strip():
        return False, "🔢 学号不能为空哦！"
    if not re.match(r'^[0-9]{6}$', sid.strip()):
        return False, "🔢 学号需要是6位纯数字哦！"
    return True, ""

# ============================================================
# 2. CSV 日志写入函数（每个学生每天独立文件）
# ============================================================

def write_log(school, cls, name, student_id, user_msg, ai_reply, topic_type):
    """
    写入对话日志：每个学生、每天一个独立的 CSV 文件
    目录结构：dialogue_logs/日期/学校_班级_姓名_学号.csv
    """
    today = datetime.now().strftime("%Y-%m-%d")
    
    # 按日期创建子目录
    daily_dir = os.path.join(LOG_DIR, today)
    if not os.path.exists(daily_dir):
        os.makedirs(daily_dir)
    
    # 生成文件名
    safe_school = re.sub(r'[\\/*?:"<>|]', '_', school)
    safe_cls = re.sub(r'[\\/*?:"<>|]', '_', cls)
    safe_name = re.sub(r'[\\/*?:"<>|]', '_', name)
    safe_sid = re.sub(r'[\\/*?:"<>|]', '_', student_id)
    
    filename = f"{safe_school}_{safe_cls}_{safe_name}_{safe_sid}.csv"
    filepath = os.path.join(daily_dir, filename)
    
    file_exists = os.path.exists(filepath)
    
    with open(filepath, 'a', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow([
                "对话时间", "学生提问", "AI回复", "题型分类",
                "学校", "班级", "姓名", "学号"
            ])
        
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        writer.writerow([
            now, user_msg, ai_reply, topic_type,
            school, cls, name, student_id
        ])
    
    return filepath

# ============================================================
# 3. 路由：登录页
# ============================================================

@app.route('/')
def login_page():
    return render_template('login.html')

# ============================================================
# 4. 路由：登录校验 API
# ============================================================

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json()
    school = data.get('school', '').strip()
    cls = data.get('class', '').strip()
    name = data.get('name', '').strip()
    student_id = data.get('student_id', '').strip()
    
    errors = []
    
    valid, msg = validate_school(school)
    if not valid:
        errors.append(msg)
    
    valid, msg = validate_class(cls)
    if not valid:
        errors.append(msg)
    
    valid, msg = validate_name(name)
    if not valid:
        errors.append(msg)
    
    valid, msg = validate_student_id(student_id)
    if not valid:
        errors.append(msg)
    
    if errors:
        return jsonify({"success": False, "errors": errors})
    
    session['school'] = school
    session['class'] = cls
    session['name'] = name
    session['student_id'] = student_id
    
    return jsonify({
        "success": True,
        "school": school,
        "class": cls,
        "name": name,
        "student_id": student_id
    })

# ============================================================
# 5. 路由：对话页
# ============================================================

@app.route('/chat')
def chat_page():
    if not session.get('name'):
        return render_template('login.html')
    return render_template('chat.html', 
                           name=session.get('name'),
                           school=session.get('school'),
                           cls=session.get('class'),
                           student_id=session.get('student_id'))

# ============================================================
# 6. 路由：对话 API
# ============================================================

@app.route('/api/chat', methods=['POST'])
def api_chat():
    data = request.get_json()
    user_message = data.get('message', '').strip()
    
    school = session.get('school', '未知学校')
    cls = session.get('class', '未知班级')
    name = session.get('name', '未知姓名')
    student_id = session.get('student_id', '000000')
    
    if not user_message:
        return jsonify({"error": "消息不能为空"}), 400
    
    # 1. 主题分类
    topic_result = classify_topic(user_message)
    if "：" in topic_result:
        topic_type = topic_result.split("：")[1]
    else:
        topic_type = topic_result
    
    # 2. 获取对话历史
    history = data.get('history', [])
    
    # 3. 调用智能体
    try:
        ai_reply = get_response(user_message, history)
    except Exception as e:
        ai_reply = f"系统出了一点小问题（{e}），请告诉老师帮你看看。"
    
    # 4. 写入 CSV 日志（按学生+日期自动分文件）
    try:
        filepath = write_log(school, cls, name, student_id, user_message, ai_reply, topic_type)
        print(f"📝 日志已写入：{filepath}")
    except Exception as e:
        print(f"❌ 日志写入失败：{e}")
    
    return jsonify({
        "reply": ai_reply,
        "topic": topic_type
    })

# ============================================================
# 7. 路由：开启新对话
# ============================================================

@app.route('/api/new_conversation', methods=['POST'])
def api_new_conversation():
    return jsonify({"success": True})

# ============================================================
# 8. 启动服务
# ============================================================

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)