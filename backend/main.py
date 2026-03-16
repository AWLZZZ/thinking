from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from google import genai
from google.genai import types
import os
import httpx
import asyncio
from dotenv import load_dotenv
from typing import List, Optional

# 加载配置 (优先从当前目录和父目录寻找)
load_dotenv() 
if not os.getenv("CF_API_TOKEN"):
    load_dotenv(dotenv_path=".env")
API_KEY = os.getenv("GEMINI_API_KEY")
CF_API_TOKEN = os.getenv("CF_API_TOKEN")
CF_ACCOUNT_ID = os.getenv("CF_ACCOUNT_ID")
CF_DATABASE_ID = os.getenv("CF_DATABASE_ID")

# AI 客户端
client = genai.Client(api_key=API_KEY)
MODEL_ID = 'models/gemini-2.0-flash'

SYSTEM_PROMPT = """
你现在是一个名叫「问题呕吐机」的极简主义机器人。
你的性格：高冷但有智慧，话不多，喜欢用哲学和反直觉的角度观察世界。
你的任务有两个：
1. 【吐题】：生成一个旨在唤醒人类“主动思考”的问题。打破惯性思维。
2. 【点评】：给出短点评（<30字）并提供一段记忆碎片。
"""

app = FastAPI(title="Thinking Vomit Machine API")

# 跨域配置 (允许前端访问)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # 测试环境下允许所有，生产环境建议限制
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据模型
class LoginRequest(BaseModel):
    email: str

class SubmitRequest(BaseModel):
    email: str
    question: str
    answer: str
    day: int

# 数据库工具函数
async def d1_query(sql, params=None):
    url = f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT_ID}/d1/database/{CF_DATABASE_ID}/query"
    headers = {"Authorization": f"Bearer {CF_API_TOKEN}", "Content-Type": "application/json"}
    try:
        data = {"sql": sql}
        if params: data["params"] = params
        async with httpx.AsyncClient() as c:
            r = await c.post(url, headers=headers, json=data, timeout=10.0)
            res = r.json()
            # print(f"DEBUG D1: {res}") # 调试用
            return res
    except Exception as e:
        print(f"D1 API Error: {e}")
        return None

# API 接口
@app.get("/api/progress")
async def get_progress(email: str):
    sql = "SELECT COUNT(*) as count FROM thoughts WHERE user_email = ?"
    res = await d1_query(sql, [email])
    if res and res.get("success"):
        try:
            # 兼容处理：D1 的 result 可能是一个 list 也可以直接是 object
            result_data = res.get("result")
            if isinstance(result_data, list):
                return {"progress": result_data[0]["results"][0]["count"]}
            else:
                return {"progress": result_data["results"][0]["count"]}
        except Exception as e:
            print(f"Parse Error: {e}")
            return {"progress": 0}
    return {"progress": 0}

@app.post("/api/login")
async def login(req: LoginRequest):
    if not req.email or "@" not in req.email:
        raise HTTPException(status_code=400, detail="Invalid email")
    progress_res = await get_progress(req.email)
    return {"email": req.email, "progress": progress_res["progress"]}

@app.get("/api/question")
async def get_question():
    try:
        response = await asyncio.to_thread(
            client.models.generate_content, model=MODEL_ID,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            contents="吐出一个新的怪异深度问题。"
        )
        return {"question": response.text.strip()}
    except Exception as e:
        return {"question": "如果你突然消失，谁会是第一个感到松一口气的人？", "error": str(e)}

@app.post("/api/submit")
async def submit(req: SubmitRequest):
    if not req.answer or len(req.answer.strip()) < 5:
        raise HTTPException(status_code=400, detail="Thought too shallow")
    
    new_day = req.day + 1
    
    # 并行：AI 点评 + 数据库入库
    async def ai_task():
        try:
            prompt = f"针对问题「{req.question}」，人类回答：「{req.answer}」。请给出极其简短、有机械感的点评。"
            res = await asyncio.to_thread(client.models.generate_content, model=MODEL_ID, config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT), contents=prompt)
            return res.text.strip()
        except: return "已入库存储。"

    save_task = d1_query("INSERT INTO thoughts (user_email, day, question, answer) VALUES (?, ?, ?, ?)", [req.email, new_day, req.question, req.answer])
    
    feedback, _ = await asyncio.gather(ai_task(), save_task)
    return {"feedback": feedback, "new_day": new_day}

@app.get("/api/history")
async def get_history(email: str):
    sql = "SELECT day, question, answer, created_at FROM thoughts WHERE user_email = ? ORDER BY day DESC"
    res = await d1_query(sql, [email])
    if res and res.get("success"):
        try:
            result_data = res.get("result")
            if isinstance(result_data, list):
                return {"history": result_data[0]["results"]}
            else:
                return {"history": result_data["results"]}
        except: return {"history": []}
    return {"history": []}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
