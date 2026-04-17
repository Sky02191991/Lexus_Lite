import requests
import json

def nexus_ai_test(addr_a, addr_b):
    url = "http://localhost:11434/api/generate"
    
    # 這是給 AI 的指令（Prompt）
    prompt = f"""
    任務：判斷以下兩個台灣地址是否指向同一個『實體店面』。
    規則：忽略樓層差異、忽略描述性文字（如：車站旁）、忽略數字全形半形。
    
    地址 A：{addr_a}
    地址 B：{addr_b}
    
    請直接回覆『是』或『否』，不要有任何解釋。
    """
    
    payload = {
        "model": "llama3",
        "prompt": prompt,
        "stream": False
    }

    try:
        response = requests.post(url, json=payload)
        return response.json().get('response', '').strip()
    except Exception as e:
        return f"連線失敗：{e}"

# --- 實測區 ---
if __name__ == "__main__":
    # 案例 1：標準地址 vs 縮寫+樓層
    test1_a = "新北市板橋區文化路一段123號"
    test1_b = "板橋區文化路1段123號1樓"

    # 案例 2：標準地址 vs 包含地標描述
    test2_a = "新北市板橋區文化路一段123號"
    test2_b = "新北市板橋文化路一段123號(板橋車站旁)"

    print("📡 正在呼叫本地 Llama-3 進行語意對齊...")
    print(f"測試 1 結果：{nexus_ai_test(test1_a, test1_b)}")
    print(f"測試 2 結果：{nexus_ai_test(test2_a, test2_b)}")