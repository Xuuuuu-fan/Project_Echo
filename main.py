import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from src.rag_engine import MemoryCore
from openai import OpenAI  # 引入真正的 AI 客户端

app = FastAPI(title="Project Echo MVP 2.0")

# --- 允许跨域 ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

memory_core = MemoryCore()

# 👇【配置区】请在这里填入你的 API Key 👇
# 推荐使用 DeepSeek (便宜且聪明)，去 https://platform.deepseek.com 申请
API_KEY = "sk-c6fcd514750442f2858d90c454b2b93c" 
BASE_URL = "https://api.deepseek.com"     

client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

class ChatRequest(BaseModel):
    target_id: str
    query: str

@app.post("/chat")
async def chat_endpoint(req: ChatRequest):
    print(f"🔍 [RAG] 正在检索 {req.target_id} 的记忆...")
    # 1. 找记忆
    context = memory_core.retrieve(req.target_id, req.query)
    
    # 2. 拼提示词 (Prompt)
    system_prompt = f"""
    你现在通过扮演技术完全沉浸在以下角色中：
    角色ID: {req.target_id}
    
    【核心记忆数据】:
    {context}
    
    【指令】:
    1. 必须基于【核心记忆数据】回答，如果记忆里有具体细节，要精准引用。
    2. 模仿该角色的语气（如果是grandpa，要慈祥、老派、可能有点唠叨）。
    3. 不要说“根据记忆”、“我记得资料里说”这种出戏的话，要直接用第一人称自然表达。
    """
    
    print(f"🤖 [LLM] 正在请求云端大脑生成回复...")
    
    try:
        # 3. 调用真模型
        response = client.chat.completions.create(
            model="deepseek-chat",  # 如果用 Kimi 改为 "moonshot-v1-8k"
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": req.query}
            ],
            temperature=0.7,
            stream=False
        )
        reply_text = response.choices[0].message.content
        
    except Exception as e:
        reply_text = f"连接大脑失败: {e} (请检查 main.py 里的 API Key)"

    return {
        "target_id": req.target_id,
        "reply": reply_text,
        "used_memory": context
    }


# ... (上面的 import 和 app 定义保持不变)

# --- 新增：获取人物列表 API ---
@app.get("/characters")
async def get_characters():
    """动态扫描 data/raw 文件夹获取可用人物"""
    raw_dir = "./data/raw"
    if not os.path.exists(raw_dir):
        return {"characters": []}
    
    # 获取所有子文件夹的名字
    chars = [
        f.name for f in os.scandir(raw_dir) 
        if f.is_dir() and not f.name.startswith(".") # 排除隐藏文件夹
    ]
    return {"characters": chars}

# ... (下面的 chat 接口保持不变)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)