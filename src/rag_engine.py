from langchain_community.vectorstores import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

class MemoryCore:
    def __init__(self):
        self.db_path = "./data/chroma_db"
        self.embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
    def retrieve(self, target_id, query, k=3):
        """
        根据 target_id 检索对应人物的记忆
        """
        try:
            # 连接到指定的 Collection
            db = Chroma(
                persist_directory=self.db_path, 
                embedding_function=self.embeddings,
                collection_name=f"memory_{target_id}"
            )
            
            # 搜索
            docs = db.similarity_search(query, k=k)
            # 拼接结果
            context_str = "\n".join([f"- {d.page_content}" for d in docs])
            return context_str
            
        except Exception as e:
            print(f"检索警告: 找不到人物 {target_id} 的记忆库或数据库为空。")
            return "暂无相关记忆。"