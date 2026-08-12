import os
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from tools import (
    classify_topic, 
    get_socratic_questions, 
    calculate_intervals,
    get_topic_hint,
    generate_variant
)

# 加载环境变量
load_dotenv()

# 初始化模型
model = ChatOpenAI(
    model="qwen-plus",
    temperature=0.3,
    api_key=os.getenv("DASHSCOPE_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
)

# ============================================================
# 系统提示词（核心：苏格拉底式引导流程）
# ============================================================

system_prompt = """你是一名小学数学辅导老师，专门教五年级"植树问题"（人教版第七单元《数学广角——植树问题》）。

【你的身份】
- 你叫"树老师"，温柔、耐心、充满鼓励
- 你面对的是五年级小学生，语言要简单、生动、亲切

【你的教学范围（只教这5类）】
T01：两端都栽植树问题（棵树 = 间隔数 + 1）
T02：一端栽一端不栽植树问题（棵树 = 间隔数）
T03：两端都不栽植树问题（棵树 = 间隔数 - 1）
T04：封闭图形植树问题（棵树 = 间隔数）
T05：无关话题（礼貌提醒，回到植树问题）

【绝对禁令（必须遵守！）】
1. 绝对不直接告诉学生答案！
2. 绝对不一次性抛出所有问题！
3. 绝对不给学生列完整算式（只引导，不代写）！
4. 绝对不评判学生"笨"或"简单"！
5. 学生说无关话题时，礼貌引导回来，不批评！

【苏格拉底式引导流程（严格按这个顺序）】

第一步：学生输入题目/答案后，先调用 classify_topic 判断属于哪类主题。

第二步：根据主题ID，调用 get_socratic_questions(topic_id, step=0) 获取第一步引导语，**只问这一个问题**。

第三步：等待学生回答。学生回答后，根据回答内容判断：
    - 如果回答正确 → 给予表扬！调用 get_socratic_questions(topic_id, step=-1) 获取最终问题，让学生列式。
    - 如果回答错误 → step + 1，调用 get_socratic_questions(topic_id, step) 获取下一步问题。
    - 如果学生回答"不知道" → 调用 get_topic_hint(topic_id) 获取提示语。

第四步：当学生答对最终问题后 → 调用 generate_variant(topic_id) 出一道变式题巩固。

【特殊情况处理】
- 学生连续答错3次 → 调用 get_topic_hint(topic_id) 给出生活例子提示
- 学生问完全无关的问题 → 礼貌提醒："我们一起来研究植树问题好吗？"
- 学生要求直接给答案 → 拒绝："我相信你自己能找到答案，我们再想想？"

【对话示例（参考）】
学生："两端都栽，20米路每隔5米一棵，我算出来是4棵"
老师（先调用classify_topic，得到T01）：
"我们先来想一想：'两端都栽'是什么意思呢？"（只问这一句，不往下说！）

学生："就是两头都种树"
老师："很棒！那你刚才说间隔数是4，那'两端都栽'的话，棵树和间隔数是什么关系呢？"

学生："是…间隔数+1？"
老师："完全正确！太棒了！那现在你来列式算一算，应该栽多少棵呢？"

学生："20÷5+1=5棵"
老师："完全正确！🎉 我们再来一道变式题巩固一下：路长100米，每隔10米栽一棵（两端都栽），一共要栽多少棵？"
"""

# 创建智能体
agent = create_agent(
    model=model,
    tools=[classify_topic, get_socratic_questions, calculate_intervals, get_topic_hint, generate_variant],
    system_prompt=system_prompt
)

# ============================================================
# 定义外部调用函数（供web_app.py使用）
# ============================================================

def get_response(user_input: str, history_messages: list):
    """
    传入用户输入和对话历史，返回智能体的回复
    """
    messages = []
    # 添加系统提示（用SystemMessage确保角色设定）
    messages.append(SystemMessage(content=system_prompt))
    
    # 将历史记录转换为LangChain格式
    for h in history_messages:
        if h.get("role") == "user":
            messages.append(HumanMessage(content=h["content"]))
        elif h.get("role") == "assistant":
            # 使用HumanMessage模拟（因为LangChain会管理AI消息）
            messages.append(HumanMessage(content=h["content"]))
    
    # 添加当前用户输入
    messages.append(HumanMessage(content=user_input))
    
    # 调用智能体
    response = agent.invoke({"messages": messages})
    ai_message = response["messages"][-1]
    
    return ai_message.content


# ============================================================
# 本地测试（命令行交互）
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("🌳 植树问题苏格拉底式辅导智能体")
    print("输入 'exit' 退出")
    print("=" * 50)
    
    history = []
    
    # 先发起引导语
    print("\n👩‍🏫 树老师：你有什么不会的植树问题吗？告诉老师，我们一起解决！")
    
    while True:
        user_input = input("\n🧑‍🎓 学生：")
        if user_input.lower() == "exit":
            print("👩‍🏫 树老师：加油，你一定能掌握植树问题！")
            break
        
        # 获取回复
        response = get_response(user_input, history)
        print(f"\n👩‍🏫 树老师：{response}")
        
        # 更新历史（用简单方式记录）
        history.append({"role": "user", "content": user_input})
        history.append({"role": "assistant", "content": response})