import json
import requests
import os
from tqdm import tqdm  # 導入進度條套件

# --- 路徑設定 ---
BASE_PATH = r"C:\sky\Lexus_lite\LL"
INPUT_FILE = os.path.join(BASE_PATH, "raw_menu_data.json")
FINAL_REPORT = os.path.join(BASE_PATH, "final_comparison_report.json")

def process_with_llama():
    if not os.path.exists(INPUT_FILE):
        print(f"❌ 找不到菜單資料：{INPUT_FILE}")
        return

    # 讀取資料
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    url = "http://localhost:11434/api/generate"
    print(f"🧠 Llama-3 啟動加工")
    print(f"📂 工作路徑：{BASE_PATH}")
    print(f"📊 總計需處理：{len(data)} 間店家")
    print("-" * 30)

    # 加入 tqdm 進度條
    for item in tqdm(data, desc="AI 分析進度", unit="間"):
        shop_name = item.get('actual_name', '未知店家')
        menu_items = item.get('menu_items', [])
        
        if not menu_items:
            item['ai_analysis'] = {"results": [], "note": "無菜單資料"}
            continue

        menu_text = " \n ".join(menu_items)
        prompt = f"""
        任務：從菜單文字中提取餐點品名與數字價格。
        格式：請只回覆 JSON，例如: {{"results": [{{"item": "品名", "price": 100}}]}}
        內容：{menu_text}
        """
        
        try:
            response = requests.post(url, json={
                "model": "llama3", 
                "prompt": prompt, 
                "stream": False, 
                "format": "json"
            }, timeout=600) # 加入超時控制
            
            # 解析 AI 回傳的結果
            ai_response = response.json().get('response', '{}')
            item['ai_analysis'] = json.loads(ai_response)
            
        except Exception as e:
            tqdm.write(f"⚠️ {shop_name} 分析出錯：{e}")
            item['ai_analysis'] = {"error": str(e)}

    # 完整存檔 (修復之前被切斷的語法)
    try:
        with open(FINAL_REPORT, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print("-" * 30)
        print(f"🎯 加工完成！最終報告產出至：\n👉 {FINAL_REPORT}")
    except Exception as e:
        print(f"❌ 存檔失敗：{e}")

if __name__ == "__main__":
    process_with_llama()