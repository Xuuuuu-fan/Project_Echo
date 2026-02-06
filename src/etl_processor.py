import json
import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

# 全局配置：使用轻量级 Embedding 模型 (CPU 友好)
EMBEDDING_MODEL = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
VECTOR_DB_PATH = "./data/chroma_db"

class ETLProcessor:
    def __init__(self):
        pass

    def process_chat_for_finetune(self, input_path, output_path, target_sender_id):
        """
        功能1：清洗 JSON 聊天记录，生成微调 (Fine-tuning) 数据集
        """
        print(f"🔄 正在处理聊天记录: {input_path}...")
        try:
            with open(input_path, 'r', encoding='utf-8') as f:
                chats = json.load(f)
        except Exception as e:
            print(f"❌ 读取文件失败: {e}")
            return

        training_data = []
        
        # 简单清洗逻辑
        for i in range(1, len(chats)):
            curr = chats[i]
            prev = chats[i-1]
            
            # 逻辑：必须是目标人物发的，且上一条是别人发的
            if curr['sender'] == target_sender_id and prev['sender'] != target_sender_id:
                # 过滤无效内容
                if len(curr['content']) < 2 or "红包" in curr['content']:
                    continue
                
                # Alpaca 数据格式
                entry = {
                    "instruction": f"请模仿用户 {target_sender_id} 的语气和口癖进行回复。",
                    "input": prev['content'],
                    "output": curr['content']
                }
                training_data.append(entry)

        # 保存
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(training_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ 微调数据已生成: {output_path} (共 {len(training_data)} 条)")

    def ingest_memory_to_rag(self, txt_path, target_id):
        """
        功能2：读取 TXT 记忆，切片并存入向量库 (隔离存储)
        """
        print(f"🧠 正在植入记忆: {txt_path} -> ID: {target_id}")
        
        # 1. 加载文本
        loader = TextLoader(txt_path, encoding='utf-8')
        documents = loader.load()
        
        # 2. 切片 (Chunking)
        text_splitter = RecursiveCharacterTextSplitter(chunk_size=300, chunk_overlap=50)
        chunks = text_splitter.split_documents(documents)
        
        # 3. 存入 ChromaDB (使用 target_id 作为 collection_name 实现多人物隔离)
        Chroma.from_documents(
            documents=chunks,
            embedding=EMBEDDING_MODEL,
            persist_directory=VECTOR_DB_PATH,
            collection_name=f"memory_{target_id}" # 关键：不同人存不同集合
        )
        print(f"✅ 记忆植入成功！Collection: memory_{target_id}")

# --- 测试用 ---
if __name__ == "__main__":
    etl = ETLProcessor()
    # 假设你已经在 data/raw/ 下放了文件
    # etl.process_chat_for_finetune("./data/raw/chat_grandpa.json", "./data/processed/grandpa.json", "爷爷")
    # etl.ingest_memory_to_rag("./data/raw/memory_grandpa.txt", "grandpa")