import asyncio
import json
import os
from playwright.async_api import async_playwright

# --- 路徑完全鎖定 ---
BASE_PATH = r"C:\sky\Lexus_lite\LL"
INPUT_FILE = os.path.join(BASE_PATH, "raw_market_data.json")
OUTPUT_FILE = os.path.join(BASE_PATH, "raw_menu_data.json")

async def search_all():
    if not os.path.exists(BASE_PATH):
        os.makedirs(BASE_PATH)

    # --- 邏輯修正：如果沒檔案，就用預設名單 ---
    if not os.path.exists(INPUT_FILE) or os.path.getsize(INPUT_FILE) == 0:
        print(f"⚠️ 找不到來源 JSON，啟動自動救援模式...")
        # 直接使用你截圖中的三家店
        shop_list = [
            {"search_target": "王小二牛肉麵"},
            {"search_target": "三商巧福"},
            {"search_target": "八方雲集"}
        ]
    else:
        with open(INPUT_FILE, "r", encoding="utf-8") as f:
            shop_list = json.load(f)

    results = []
    async with async_playwright() as p:
        print(f"🔗 連接 Chrome (Port 9222)...")
        try:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            page = browser.contexts[0].pages[0]
        except Exception as e:
            print(f"❌ 請確認 Chrome 已開啟偵測模式！錯誤: {e}")
            return

        for shop_entry in shop_list:
            shop = shop_entry["search_target"]
            print(f"📡 深入採集詳細菜單：{shop}")
            
            try:
                await page.goto(f"https://www.ubereats.com/tw/search?q={shop}")
                await page.wait_for_timeout(5000)
                
                # 點擊進入店面
                card = page.locator('div[data-testid="store-card"]').first
                if await card.is_visible():
                    await card.click()
                    await page.wait_for_timeout(6000) 
                    
                    shop_title = await page.locator('h1').first.inner_text()
                    
                    # 抓取餐點與價格 ($)
                    items = await page.locator('div[data-testid="rich-item"], li div:has-text("$")').all()
                    menu_data = []
                    for item in items[:5]:
                        text = await item.inner_text()
                        if "$" in text:
                            menu_data.append(text.replace('\n', ' | '))
                    
                    results.append({
                        "search_target": shop,
                        "actual_name": shop_title,
                        "menu_items": menu_data
                    })
                    print(f"✅ 成功：{shop_title} 抓到 {len(menu_data)} 筆價格")
                    await page.go_back()
                else:
                    print(f"⚠️ 找不到店家：{shop}")
            except Exception as e:
                print(f"❌ 採集出錯：{e}")

        # 存檔
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=4)
        print(f"\n🎯 任務完成！詳細菜單請看：{OUTPUT_FILE}")

if __name__ == "__main__":
    asyncio.run(search_all())