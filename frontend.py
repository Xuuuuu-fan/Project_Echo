import streamlit as st
import requests

# --- 全局配置 ---
API_BASE = "http://127.0.0.1:8000"
CHAT_URL = f"{API_BASE}/chat"       # 聊天接口
LIST_URL = f"{API_BASE}/characters" # 获取人物列表接口

st.set_page_config(page_title="Project Echo", page_icon="🧬")

# --- 侧边栏：人物设置 ---
with st.sidebar:
    st.header("🧬 人格控制台")
    
    # 1. 动态获取人物列表
    try:
        res = requests.get(LIST_URL)
        if res.status_code == 200:
            char_list = res.json().get("characters", [])
        else:
            st.error("获取人物列表失败")
            char_list = ["grandpa"] # 降级默认值
    except:
        st.warning("后端未连接 (main.py)，使用默认列表")
        char_list = ["grandpa"]

    if not char_list:
        st.warning("未发现人物数据，请先运行 run_folder_batch.py")
        char_list = ["default"]

    # 2. 人物选择器
    target_id = st.selectbox(
        "选择对话对象",
        char_list,
        index=0
    )
    
    st.markdown("---")
    
    # 清除历史按钮
    if st.button("🗑️ 清空当前对话"):
        st.session_state.messages = []
        st.rerun()

    st.info(f"当前连接: {target_id}")

# --- 主界面：初始化聊天历史 ---
st.title(f"💬 与 {target_id} 对话中")

if "messages" not in st.session_state:
    st.session_state.messages = []

# 渲染历史消息
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "memory" in message and message["memory"]:
            with st.expander("🧠 激活的记忆回路"):
                st.info(message["memory"])

# --- 聊天交互逻辑 ---
if prompt := st.chat_input("说点什么..."):
    # 1. 显示用户消息
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # 2. 调用后端 API
    try:
        with st.spinner(f"正在连接 {target_id} 的意识..."):
            payload = {
                "target_id": target_id,
                "query": prompt
            }
            # ✅ 修复点：这里统一使用 CHAT_URL
            response = requests.post(CHAT_URL, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                reply_text = data.get("reply", "...")
                used_memory = data.get("used_memory", "")
                
                # 3. 显示 AI 回复
                with st.chat_message("assistant"):
                    st.markdown(reply_text)
                    if used_memory:
                        with st.expander("🧠 激活的记忆回路"):
                            st.info(used_memory)
                
                # 保存到历史
                st.session_state.messages.append({
                    "role": "assistant", 
                    "content": reply_text,
                    "memory": used_memory
                })
            else:
                st.error(f"API 错误: {response.status_code} - {response.text}")
                
    except Exception as e:
        st.error(f"无法连接到后端服务器。\n1. 请确认 main.py 是否正在运行。\n2. 错误信息: {e}")