import asyncio
import requests
from playwright.async_api import async_playwright

# --- 1. AI 判斷函數 ---
def ask_llama_alignment(target_name, crawler_name):
    url = "http://localhost:11434/api/generate"
    prompt = f"任務：判斷『{target_name}』與『{crawler_name}』是否為同一家店？請只回覆『是』或『否』。"
    
    try:
        response = requests.post(url, json={
            "model": "llama3", "prompt": prompt, "stream": False
        })
        return response.json().get('response', '').strip()
    except:
        return "AI 連線失敗"

# --- 2. 爬蟲與對齊核心 ---
async def nexus_core_process(target_shop):
    async with async_playwright() as p:
        # 連接你的真實 Chrome
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        page = browser.contexts[0].pages[0]
        
        print(f"📡 搜尋目標：{target_shop}")
        await page.goto(f"https://www.ubereats.com/tw/search?q={target_shop}")
        
        # 等待網頁刷出結果
        await page.wait_for_timeout(6000)
        
        try:
            # 抓取網頁上第一個出現的店名 (h3)
            found_name = await page.locator('h3').first.inner_text()
            print(f"✅ 網頁抓到：{found_name}")
            
            # 丟給 AI 判斷
            print("🧠 AI 正在思考是否匹配...")
            is_match = ask_llama_alignment(target_shop, found_name)
            
            print(f"--- 最終結果 ---")
            print(f"目標：{target_shop} | 抓到：{found_name} | 匹配：{is_match}")
            
        except Exception as e:
            print(f"❌ 處理失敗，請確認 Chrome 畫面是否有內容。")

if __name__ == "__main__":
    # 假設我們在 OSM 看到的名字是「王小二牛肉麵」
    asyncio.run(nexus_core_process("貴全牛肉"))