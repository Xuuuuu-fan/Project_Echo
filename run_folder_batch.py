import os
import sys
import json
import glob

# 确保能找到 src 模块
sys.path.append(os.getcwd())
from src.etl_processor import ETLProcessor

# --- ⚙️ 名字映射配置 ---
# key必须和文件夹名字一致
NAME_MAPPING = {
    "grandpa": "grandpa", 
    "girlfriend": "宝贝",
    "elon": "Elon Musk"
}
# --------------------

def merge_json_files(json_files):
    """合并多个聊天记录文件"""
    merged_data = []
    for fpath in json_files:
        try:
            with open(fpath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    merged_data.extend(data)
                else:
                    print(f"⚠️ 警告: {fpath} 格式不对，跳过")
        except Exception as e:
            print(f"❌ 读取错误 {fpath}: {e}")
    return merged_data

def main():
    etl = ETLProcessor()
    raw_root = "data/raw"
    processed_dir = "data/processed"
    
    print("🚀 启动 Project Echo (文件夹模式) 批处理...\n")

    # 1. 遍历 raw 下的每个子文件夹（即人物ID）
    # os.listdir 只能列出名字，我们需要过滤出文件夹
    subfolders = [f.name for f in os.scandir(raw_root) if f.is_dir()]
    
    if not subfolders:
        print("❌ 错误: data/raw/ 下没有找到文件夹！请按新结构整理文件。")
        return

    print(f"📋 检测到 {len(subfolders)} 个人物: {subfolders}")

    for char_id in subfolders:
        print(f"\n👤 正在处理: [ {char_id} ]")
        char_path = os.path.join(raw_root, char_id)
        
        # --- A. 处理记忆 (找到该目录下所有 .txt) ---
        txt_files = glob.glob(os.path.join(char_path, "*.txt"))
        if txt_files:
            print(f"   └── 发现 {len(txt_files)} 个记忆文件，正在批量植入...")
            for txt_f in txt_files:
                # 循环调用 ingest，向量库会自动追加内容
                etl.ingest_memory_to_rag(txt_f, char_id)
        else:
            print("   └── (无记忆文件)")

        # --- B. 处理聊天 (找到该目录下所有 .json 并合并) ---
        json_files = glob.glob(os.path.join(char_path, "*.json"))
        if json_files:
            print(f"   └── 发现 {len(json_files)} 个聊天记录，正在合并提取...")
            
            # 1. 临时合并
            all_chats = merge_json_files(json_files)
            
            # 2. 保存一个临时的大 json 给 ETL 用
            temp_merged_path = os.path.join(processed_dir, f"temp_merged_{char_id}.json")
            os.makedirs(processed_dir, exist_ok=True)
            with open(temp_merged_path, 'w', encoding='utf-8') as f:
                json.dump(all_chats, f, ensure_ascii=False)
            
            # 3. 调用原有的清洗逻辑
            real_name = NAME_MAPPING.get(char_id, char_id)
            final_output = os.path.join(processed_dir, f"finetune_{char_id}.json")
            
            etl.process_chat_for_finetune(temp_merged_path, final_output, real_name)
            
            # (可选) 删除临时文件
            os.remove(temp_merged_path)
        else:
            print("   └── (无聊天记录)")

    print("\n" + "="*50)
    print("✅ 所有人物数据处理完毕！")

if __name__ == "__main__":
    main()