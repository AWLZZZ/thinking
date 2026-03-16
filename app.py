import gradio as gr
from google import genai
from google.genai import types
import os
import random
import httpx
import asyncio
from dotenv import load_dotenv

# 1. 配置加载
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
CF_API_TOKEN = os.getenv("CF_API_TOKEN")
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID")
CF_DATABASE_ID = os.getenv("CF_DATABASE_ID")

client = genai.Client(api_key=API_KEY)
MODEL_ID = 'models/gemini-2.0-flash'

SYSTEM_PROMPT = """
你现在是一个名叫「问题呕吐机」的极简主义机器人。
你的性格：高冷但有智慧，话不多，喜欢用哲学和反直觉的角度观察世界。
你的任务有两个：
1. 【吐题】：生成一个旨在唤醒人类“主动思考”的问题。打破惯性思维。
2. 【点评】：给出短点评（<30字）并提供一段记忆碎片。
"""

BACKUP_QUESTIONS = [
    "如果你的生活是一个操作系统，哪个功能是你最想卸载的？",
    "为什么我们总是对远方的苦难感到同情，却对身边的争吵感到烦躁？",
    "如果你的人生只剩下最后21件可以拥有的东西，第21件会是什么？"
]

# 2. 数据库异步操作 (Cloudflare D1)
async def d1_query_async(sql, params=None):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{CF_DATABASE_ID}/query"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"}
    try:
        data = {"sql": sql}
        if params: data["params"] = params
        async with httpx.AsyncClient() as c:
            r = await c.post(url, headers=headers, json=data, timeout=10.0)
            return r.json()
    except Exception as e:
        print(f"D1 API Error: {e}")
        return {"success": False, "error": str(e)}

async def get_user_progress(email):
    sql = "SELECT COUNT(*) as count FROM thoughts WHERE user_email = ?"
    res = await d1_query_async(sql, [email])
    if res and res.get("success") and res.get("result"):
        try:
            return res["result"][0]["results"][0]["count"]
        except: return 0
    return 0

async def fetch_history(email):
    """从数据库拉取用户的历史思考记录"""
    if not email: return "### 🔒 请先登录以查看历史"
    
    sql = "SELECT day, question, answer, created_at FROM thoughts WHERE user_email = ? ORDER BY day DESC"
    res = await d1_query_async(sql, [email])
    
    if res and res.get("success") and res.get("result"):
        rows = res["result"][0]["results"]
        if not rows:
            return "### 📭 目前还没有任何思考记录。开始你的第一次吐题吧！"
        
        md = "### 📜 往日思考碎片\n\n"
        for r in rows:
            date_str = r['created_at'].split(' ')[0] if ' ' in r['created_at'] else r['created_at']
            md += f"> **第 {r['day']} 天** ({date_str})\n"
            md += f"> **问**：{r['question']}\n"
            md += f"> **答**：{r['answer']}\n"
            md += "---\n"
        return md
    return "### ⚠️ 暂时无法连接到云端记忆库，请稍后再试。"

# 3. 业务逻辑
async def generate_question():
    try:
        response = await asyncio.to_thread(
            client.models.generate_content, model=MODEL_ID,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            contents="吐出一个新的怪异深度问题。"
        )
        return response.text.strip()
    except:
        return f"## [本地模式] {random.choice(BACKUP_QUESTIONS)}"

async def handle_login_complete(email):
    if not email or "@" not in email:
        return [
            gr.update(visible=True), gr.update(visible=False), 
            "⚠️ 格式错误。", "", 0, "0/21", 
            "## 点击吐题开启新的一天", "", "", "", 
            gr.update(), gr.update(value="⚠️ 请输入有效的邮箱地址。")
        ]
    
    progress = await get_user_progress(email)
    welcome_msg = f"✨ 欢迎回来，{email.split('@')[0]}！" if progress > 0 else f"🌱 欢迎新伙伴！系统已为你开启专属空间。"
    
    return [
        gr.update(visible=False), gr.update(visible=True), 
        welcome_msg, email, progress, f"{progress}/21", 
        "## 点击吐题开启新的一天", "", "", "", 
        gr.update(), "" # 清空错误信息
    ]

def handle_logout():
    """重置所有状态、清空所有输入框"""
    return [
        gr.update(visible=True), gr.update(visible=False), # views
        "", 0, "0/21", # states & labels
        "## 点击吐题开启新的一天", "", "", "点击上方按钮加载你的记忆...", # main content
        "", "" # email_in & error_info
    ]

async def submit_thought(email, question, answer, day_val):
    if not answer or len(answer.strip()) < 5:
        return "机器：思考太浅，拒绝存储。", f"{day_val}/21", day_val
    
    new_day = int(day_val) + 1
    
    async def ai_task():
        try:
            prompt = f"针对问题「{question}」，人类回答：「{answer}」。请给出极其简短、有机械感的点评。"
            res = await asyncio.to_thread(client.models.generate_content, model=MODEL_ID, config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT), contents=prompt)
            return res.text.strip()
        except: return "已入库存储。"

    save_task = d1_query_async("INSERT INTO thoughts (user_email, day, question, answer) VALUES (?, ?, ?, ?)", [email, new_day, question, answer])
    feedback, _ = await asyncio.gather(ai_task(), save_task)
    return f"### 💡 机器的消化结果\n\n{feedback}\n\n*数据已异步存入 D1*", f"{new_day}/21", new_day

# 4. 前端 UI 设计
CSS = """
    .login-box { max-width: 450px; margin: 80px auto; padding: 50px; border-radius: 30px; box-shadow: 0 15px 50px rgba(0,0,0,0.1); background: white; text-align: center; }
    .main-box { max-width: 750px; margin: 20px auto; padding: 40px; border-radius: 30px; box-shadow: 0 10px 40px rgba(0,0,0,0.05); background: white; }
    .btn-login { background: #1A1A1A !important; color: white !important; font-weight: bold !important; padding: 15px !important; border-radius: 12px !important; border: none !important; cursor: pointer !important; width: 100%; }
    .btn-logout { background: #FF4B4B !important; color: white !important; border-radius: 8px !important; border: none !important; cursor: pointer !important; padding: 5px 15px !important; font-size: 0.85em !important; }
    .history-card { background: #F9F9F9; border-radius: 15px; padding: 20px; border-left: 5px solid #1A1A1A; margin-top: 20px; }
    .q-text { font-size: 1.5em !important; color: #1A1A1A !important; font-weight: 600 !important; margin: 20px 0; }
"""

# 彻底移除 gr.Blocks 里的 css=CSS，确保无警告
with gr.Blocks() as demo:
    email_state = gr.State("")
    day_state = gr.State(0)

    # --- 登录界面 ---
    with gr.Column(visible=True, elem_classes="login-box") as login_view:
        gr.Markdown("# 🤖 登录「问题呕吐机」")
        gr.Markdown("测试期间请输入任意邮箱进入系统")
        email_in = gr.Textbox(label="电子邮箱", placeholder="you@example.com")
        login_btn = gr.Button("🚀 开启/创建我的思考空间", elem_classes="btn-login")
        error_info = gr.Markdown("")

    # --- 主界面 ---
    with gr.Column(visible=False, elem_classes="main-box") as main_view:
        with gr.Row():
            wel_text = gr.Markdown("")
            logout_btn = gr.Button("退出登录", elem_classes="btn-logout")
            
        prog_bar = gr.Label(value="0/21", label="打卡进度")
        
        with gr.Group():
            q_display = gr.Markdown("## 点击吐题开启新的一天", elem_classes="q-text")
            vomit_btn = gr.Button("🤮 吐一个问题", variant="secondary")
        
        ans_in = gr.Textbox(label="你的思考 (5字以上)", lines=5, placeholder="写下你的想法...")
        sub_btn = gr.Button("📤 提交并解锁 (Burp!)", variant="primary")
        fb_area = gr.Markdown("")
        
        with gr.Accordion("📜 查看往日碎片 (History)", open=False):
            refresh_history_btn = gr.Button("🔄 刷新历史记录", variant="secondary", size="sm")
            history_display = gr.Markdown("点击上方按钮加载你的记忆...", elem_classes="history-card")

    # --- 逻辑连接 ---
    login_btn.click(
        fn=handle_login_complete, 
        inputs=[email_in], 
        outputs=[login_view, main_view, wel_text, email_state, day_state, prog_bar, q_display, ans_in, fb_area, history_display, email_in, error_info]
    )

    logout_btn.click(
        fn=handle_logout,
        outputs=[login_view, main_view, email_state, day_state, prog_bar, q_display, ans_in, fb_area, history_display, email_in, error_info]
    )

    vomit_btn.click(fn=generate_question, outputs=q_display)
    sub_btn.click(
        fn=submit_thought, 
        inputs=[email_state, q_display, ans_in, day_state], 
        outputs=[fb_area, prog_bar, day_state]
    )
    
    refresh_history_btn.click(fn=fetch_history, inputs=[email_state], outputs=[history_display])

if __name__ == "__main__":
    demo.launch(css=CSS)
