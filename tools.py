from langchain.tools import tool
import re

# ============================================================
# 1. 主题规则库
# ============================================================

TOPIC_RULES = {
    "T01": {
        "name": "两端都栽植树问题",
        "keywords": ["两端都栽", "两端都种", "两头都栽", "两头都种", "开头结尾都栽", "起点终点都种"],
        "formula": "棵树 = 间隔数 + 1",
        "hint": "两端都栽时，棵树比间隔数多1",
        "example": "手指和指缝的关系：5个手指有4个指缝",
        "step_questions": [
            "我们先来想一想：'两端都栽'是什么意思呢？",
            "你能告诉我，这条路上有几个'间隔'吗？",
            "那'两端都栽'的话，棵树和间隔数是什么关系呢？",
            "所以正确的算式应该怎么写呢？"
        ],
        "final_question": "现在你来列算式，算一算一共要栽多少棵树？"
    },
    "T02": {
        "name": "一端栽一端不栽植树问题",
        "keywords": ["一端栽", "一端不栽", "一头栽", "另一头不栽", "起点栽终点不栽", "门口", "建筑物", "只栽一端"],
        "formula": "棵树 = 间隔数",
        "hint": "一端栽一端不栽时，棵树等于间隔数",
        "example": "排队时，从第一个人到最后一个之间有n个间隔，人数也是n",
        "step_questions": [
            "'一端栽一端不栽'和'两端都栽'有什么不同呢？",
            "这种情况下，树的棵数和间隔数是什么关系？",
            "比'两端都栽'少了几棵树？为什么少呢？"
        ],
        "final_question": "现在你来算算，一共要栽多少棵树？"
    },
    "T03": {
        "name": "两端都不栽植树问题",
        "keywords": ["两端都不栽", "两头都不栽", "两头不种", "开头结尾都不栽", "桥墩", "楼房", "障碍物"],
        "formula": "棵树 = 间隔数 - 1",
        "hint": "两端都不栽时，棵树比间隔数少1",
        "example": "4个同学站成一排，中间有3个空位，树就像空位一样",
        "step_questions": [
            "'两端都不栽'是什么意思呢？",
            "那间隔数是多少？树应该种在哪里？",
            "和'两端都栽'相比，棵树少了多少？为什么少？"
        ],
        "final_question": "现在你来列式算一算吧！"
    },
    "T04": {
        "name": "封闭图形植树问题",
        "keywords": ["圆形", "花坛", "池塘", "环形", "跑道", "操场", "围成", "一圈", "封闭", "正方形", "长方形"],
        "formula": "棵树 = 间隔数",
        "hint": "封闭图形中，棵树等于间隔数（首尾相接，没有端点）",
        "example": "钟表上12个数字有12个间隔，首尾相连",
        "step_questions": [
            "封闭图形和直线型有什么不同呢？",
            "在封闭图形中，'起点'和'终点'在哪里？",
            "那棵树和间隔数应该是什么关系呢？"
        ],
        "final_question": "你来列式计算一下吧！"
    },
    "T05": {
        "name": "无关话题",
        "keywords": [],
        "formula": "",
        "hint": "",
        "example": "",
        "step_questions": [],
        "final_question": ""
    }
}

# ============================================================
# 2. 核心分类逻辑（普通函数，可直接调用）
# ============================================================

def classify_topic_logic(student_input: str) -> str:
    """
    根据学生输入，判断属于哪一类植树问题。
    返回：主题ID：主题名称（如 "T01：两端都栽植树问题"）
    """
    planting_keywords = ["栽", "种", "树", "间隔", "棵", "两端", "封闭", "圆形", "环形", "花坛", "跑道", "操场"]
    has_planting = any(kw in student_input for kw in planting_keywords)
    
    if not has_planting:
        return "T05：无关话题（非植树问题内容）"
    
    if any(kw in student_input for kw in TOPIC_RULES["T04"]["keywords"]):
        return "T04：封闭图形植树问题"
    elif any(kw in student_input for kw in TOPIC_RULES["T01"]["keywords"]):
        return "T01：两端都栽植树问题"
    elif any(kw in student_input for kw in TOPIC_RULES["T02"]["keywords"]):
        return "T02：一端栽一端不栽植树问题"
    elif any(kw in student_input for kw in TOPIC_RULES["T03"]["keywords"]):
        return "T03：两端都不栽植树问题"
    else:
        return "T01：两端都栽植树问题"

# ============================================================
# 3. LangChain 工具包装（供 agent.py 使用）
# ============================================================

@tool
def classify_topic(student_input: str) -> str:
    """LangChain 工具：根据学生输入判断主题类型"""
    return classify_topic_logic(student_input)

# ============================================================
# 4. 获取苏格拉底提问链
# ============================================================

@tool
def get_socratic_questions(topic_id: str, step: int = 0) -> str:
    """
    根据主题ID和当前步骤，获取对应的引导性问题。
    topic_id: 主题ID（T01/T02/T03/T04/T05）
    step: 当前是第几步（从0开始），-1表示返回最终问题
    返回：引导语或最终问题
    """
    if topic_id == "T05":
        return "嗯…你说的这个话题好像和植树问题不太一样呢。我们一起来研究植树问题好吗？你有不会的植树题目吗？"
    
    rules = TOPIC_RULES.get(topic_id)
    if not rules:
        return "请告诉我你的题目，老师帮你看看。"
    
    questions = rules.get("step_questions", [])
    
    if step < 0:
        return rules.get("final_question", "现在你来列式计算吧！")
    
    if step < len(questions):
        return questions[step]
    else:
        return rules.get("final_question", "现在你来列式计算吧！")

# ============================================================
# 5. 计算间隔数
# ============================================================

@tool
def calculate_intervals(total_length: float, interval_length: float) -> str:
    """
    计算植树问题中的间隔数。
    """
    if interval_length <= 0:
        return "间隔长度必须大于0"
    return f"间隔数 = {total_length} ÷ {interval_length} = {int(total_length / interval_length)}"

# ============================================================
# 6. 获取主题提示
# ============================================================

@tool
def get_topic_hint(topic_id: str) -> str:
    """
    获取某个主题的提示信息（用于学生连续答错3次时触发）
    """
    if topic_id == "T05":
        return "我们可以聊植树问题哦！"
    
    rules = TOPIC_RULES.get(topic_id)
    if not rules:
        return "加油，再想想！"
    
    return rules.get("hint", "再想想公式是什么？")

# ============================================================
# 7. 生成变式题
# ============================================================

@tool
def generate_variant(topic_id: str) -> str:
    """
    根据主题生成一道同源变式题
    """
    variants = {
        "T01": "路长100米，每隔10米栽一棵（两端都栽），一共要栽多少棵？",
        "T02": "路长120米，每隔12米栽一棵（一端栽一端不栽），一共要栽多少棵？",
        "T03": "路长150米，每隔15米栽一棵（两端都不栽），一共要栽多少棵？",
        "T04": "圆形花坛周长80米，每隔8米栽一棵，一共要栽多少棵？"
    }
    return variants.get(topic_id, "我们再来做一道类似的题目吧！")