# 🧠 使用你的大脑 (Thinking Machine V5.1)

> 别只是看，去思考。这是一个为极简主义者设计的 21 天深度思考打卡实验。

### ✨ 产品特性
*   **Apple 级质感**：基于 Vite + Vue 3 + Tailwind CSS 的极简审美设计。
*   **边缘计算**：数据存储在 Cloudflare 全球分布式的 D1 数据库中，读写极快。
*   **大脑共鸣**：通过 Gemini 2.0 Flash 模型为您提供高冷且具启发性的每日思考题。
*   **时空胶囊**：随时回望过去的每一次思考。

### 🚀 快速启动

#### 1. 克隆并配置
```bash
git clone https://github.com/YOUR_NAME/thinking.git
cd thinking
cp .env.example .env # 然后填入你的 API Key
```

#### 2. 使用 Docker 一键运行 (推荐)
```bash
docker-compose up --build
```
浏览器访问: `http://localhost:8888`

#### 3. 本地手动运行
**后端:**
```bash
uv run python backend/main.py
```
**前端:**
```bash
cd frontend && npm install && npm run dev
```

---

### 🎨 技术栈
- **Frontend**: Vue 3, Vite, Tailwind CSS, Lucide Icons
- **Backend**: Python FastAPI, google-genai
- **Database**: Cloudflare D1 (SQLite on Edge)
- **Deployment**: Docker, docker-compose
