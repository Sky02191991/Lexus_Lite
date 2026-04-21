import json
import requests
import os
from tqdm import tqdm  # 導入進度條套件

# --- 路徑自動化設定 (不改變邏輯參數，僅修改路徑獲取方式) ---
# 獲取當前腳本所在的資料夾 (例如: LL/core)
current_dir = os.path.dirname(os.path.abspath(__file__))
# 定義專案根目錄 (LL)
BASE_PATH = os.path.dirname(current_dir) 

# 定義輸入與輸出的標準位置
DATA_RAW_DIR = os.path.join(BASE_PATH, "data", "raw")
DATA_PROCESSED_DIR = os.path.join(BASE_PATH, "data", "processed")

# 確保輸出資料夾存在，避免存檔失敗
os.makedirs(DATA_PROCESSED_DIR, exist_ok=True)

# 鎖定檔案名稱 (維持原本的變數名稱)
INPUT_FILE = os.path.join(DATA_RAW_DIR, "raw_menu_data.json")
FINAL_REPORT = os.path.join(DATA_PROCESSED_DIR, "final_comparison_report.json")

def process_with_llama():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到菜單資料：{INPUT_FILE}")
        return

    # 讀取資料
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    url = "http://localhost:11434/api/generate"
    print(f"🧠 Llama-3 啟動加工")
    print(f"📂 專案根目錄：{BASE_PATH}")
    print(f"📊 總計需處理：{len(data)} 間店家")
    print("-" * 30)

    # 加入 tqdm 進度條
    # --- 測試模式：只取 data[:1] ---
    print(f"🧪 啟動單筆測試模式，僅處理第一間店家...")
    
    for item in tqdm(data, desc="AI 分析進度", unit="間"):
        shop_name = item.get('actual_name', '未知店家')
        menu_items = item.get('menu_items', [])
        # --- 新增：取得我們在 search 抓到的 shop_info 大雜燴 ---
        shop_info_text = item.get('shop_info', '')
        
        if not menu_items and not shop_info_text:
            item['ai_analysis'] = {"results": [], "note": "無資料"}
            continue

        menu_text = " \n ".join(menu_items)
        
        # --- 升級版 Prompt：要求 AI 挖出地址、費用、評分 ---
        prompt = f"""
        任務：從提供資訊中提取結構化數據。
        1. 菜單提取：品名與整數價格。
        2. 店家資訊提取：從 shop_info 中提取：
           - address: 完整地址 (例如: 59 Zhangyuan Street, Taipei...)
           - delivery_fee: 數字 (TWD 費用)
           - rating: 數字 (評分)
           - eta: 數字 (分鐘)
        
        格式：請只回覆 JSON。
        範例：{{"metadata": {{"address": "", "fee": 0, "rating": 0.0, "eta": 0}}, "results": [{{"item": "品名", "price": 100}}]}}
        
        店家資訊：{shop_info_text}
        菜單內容：{menu_text}
        """
        
        try:
            # (中間 requests 傳送 logic 不變)
            response = requests.post(url, json={
                "model": "llama3", 
                "prompt": prompt, 
                "stream": False, 
                "format": "json"
            }, timeout=600)
            
            ai_response = response.json().get('response', '{}')
            parsed_result = json.loads(ai_response)
            item['ai_analysis'] = parsed_result
            
            # --- 新增：直接在螢幕印出結果，方便你確認 ---
            print(f"\n✨ {shop_name} 分析結果預覽：")
            print(json.dumps(parsed_result, indent=4, ensure_ascii=False))
            
        except Exception as e:
            tqdm.write(f"⚠️ {shop_name} 分析出錯：{e}")
            item['ai_analysis'] = {"error": str(e)}

    # 完整存檔
    try:
        with open(FINAL_REPORT, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print("-" * 30)
        print(f"🎯 加工完成！最終報告產出至：\n👉 {FINAL_REPORT}")
    except Exception as e:
        print(f"❌ 存檔失敗：{e}")

if __name__ == "__main__":
    process_with_llama()