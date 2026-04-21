import asyncio
import json
import os
from playwright.async_api import async_playwright

# --- 路徑自動化設定 (不改變邏輯參數，僅修改路徑獲取方式) ---
current_dir = os.path.dirname(os.path.abspath(__file__))
BASE_PATH = os.path.dirname(current_dir) 

DATA_RAW_DIR = os.path.join(BASE_PATH, "data", "raw")
os.makedirs(DATA_RAW_DIR, exist_ok=True)

INPUT_FILE = os.path.join(DATA_RAW_DIR, "raw_market_data.json")
OUTPUT_FILE = os.path.join(DATA_RAW_DIR, "raw_menu_data.json")

async def search_all():
    # --- 邏輯修正：改為 6 個大範圍項目 ---
    # 這裡維持使用 shop_list 這個變數名，但內容改為類別名稱
    if not os.path.exists(INPUT_FILE) or os.path.getsize(INPUT_FILE) == 0:
        print(f"⚠️ 啟動 6 大類別各 2 間採集模式...")
        shop_list = [
            {"search_target": "牛肉麵"},
            {"search_target": "鍋貼水餃"},
            {"search_target": "小火鍋"},
            {"search_target": "排骨便當"},
            {"search_target": "漢堡速食"},
            {"search_target": "手搖飲"}
        ]
    else:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            shop_list = json.load(f)

    results = []
    async with async_playwright() as p:
        print(f"🔗 連接 Chrome (Port 9222)...")
        print(f"📂 專案根目錄：{BASE_PATH}")
        try:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            browser_context = browser.contexts[0]
            if not browser_context.pages:
                page = await browser_context.new_page()
            else:
                page = browser_context.pages[0]
        except Exception as e:
            print(f"❌ 請確認 Chrome 已開啟偵測模式！錯誤: {e}")
            return

        # 外層迴圈：遍歷 6 個項目
        for shop_entry in shop_list:
            shop = shop_entry["search_target"]
            print(f"📡 搜尋大範圍項目 ({shop_list.index(shop_entry)+1}/6)：{shop}")
            
            try:
                await page.goto(f"https://www.ubereats.com/tw/search?q={shop}")
                await page.wait_for_timeout(5000)
                
                # 內層迴圈：固定抓取前 2 間店
                for i in range(2):
                    cards = page.locator('div[data-testid="store-card"]')
                    
                    if await cards.nth(i).is_visible():
                        print(f"  🍱 正在採集 {shop} 類別中的第 {i+1} 間店...")
                        await cards.nth(i).click()
                        await page.wait_for_timeout(6000) 
                        
                        # --- 初始化變數，避免 UnboundLocalError ---
                        shop_title = "未知店名"
                        menu_data = []
                        shop_info = ""
                        address = ""

                        try:
                            # 1. 抓取店名
                            shop_title = await page.locator('h1').first.inner_text()
                            
                            # 2. 抓取店鋪詳情 (時間、費用、評分)
                            # 這裡利用包含 "•" 符號的區塊，通常是 Uber Eats 存放這些資訊的地方
                            info_locator = page.locator('div:has-text("•")').first
                            if await info_locator.is_visible():
                                shop_info = await info_locator.inner_text()
                            
                            # 3. 抓取地址 (利用台灣地址常見關鍵字)
                            addr_locator = page.locator('button:has-text("District"), button:has-text("路"), button:has-text("街")').first
                            if await addr_locator.is_visible():
                                address = await addr_locator.inner_text()

                            # 4. 抓取餐點與價格 (帶去重邏輯)
                            items = await page.locator('div[data-testid="rich-item"], li div:has-text("$")').all()
                            seen_items = set()
                            for item in items:
                                text = (await item.inner_text()).replace('\n', ' | ').strip()
                                bad_keywords = ["環保", "塑膠袋", "查看全部", "評分"]
                                if "$" in text and 10 < len(text) < 150 and not any(k in text for k in bad_keywords):
                                    if text not in seen_items:
                                        menu_data.append(text)
                                        seen_items.add(text)
                                if len(menu_data) >= 15: break
                        
                        except Exception as e:
                            print(f"    ⚠️ 抓取細節時部分出錯: {e}")

                        # 存入結果 (這時變數一定存在)
                        results.append({
                            "category": shop,
                            "actual_name": shop_title,
                            "shop_info": shop_info.replace('\n', ' '),
                            "address": address.replace('\n', ' '),
                            "menu_items": menu_data
                        })
                        
                        print(f"    ✅ 成功：{shop_title} (抓到 {len(menu_data)} 筆菜單 + 地址)")
                        
                        await page.go_back()
                        await page.wait_for_timeout(3000) 
                    else:
                        print(f"  ⚠️ {shop} 找不到第 {i+1} 間店，跳過")
                        
            except Exception as e:
                print(f"❌ 採集 {shop} 時出錯：{e}")

        # 存檔
        try:
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=4)
            print(f"\n🎯 任務完成！共採集 {len(results)} 間店。")
            print(f"👉 檔案路徑：{OUTPUT_FILE}")
        except Exception as e:
            print(f"❌ 存檔失敗：{e}")

if __name__ == "__main__":
    asyncio.run(search_all())