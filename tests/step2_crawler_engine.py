import asyncio
from playwright.async_api import async_playwright

async def nexus_detail_harvester(shop_list):
    results = []
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp("http://localhost:9222")
        page = browser.contexts[0].pages[0]
        
        for shop in shop_list:
            print(f"📡 正在深入採集：{shop} 的菜單...")
            search_url = f"https://www.ubereats.com/tw/search?q={shop}"
            await page.goto(search_url)
            await page.wait_for_timeout(4000)
            
            try:
                # 1. 點擊第一個搜尋結果
                await page.locator('div[data-testid="store-card"]').first.click()
                await page.wait_for_timeout(5000) # 等待菜單載入
                
                # 2. 抓取店名與餐點 (UberEats 菜單項通常在特定標籤裡)
                shop_title = await page.locator('h1').inner_text()
                
                # 抓取前 5 個餐點名稱與價格
                items = await page.locator('ul li div[data-testid="rich-item"]').all()
                menu_data = []
                for item in items[:5]:
                    text = await item.inner_text()
                    menu_data.append(text.replace('\n', ' | '))
                
                results.append({
                    "target": shop,
                    "actual_name": shop_title,
                    "menu": menu_data
                })
                print(f"✅ 已抓取 {shop_title} 的菜單項")
                
            except Exception as e:
                print(f"⚠️ {shop} 詳細資料抓取失敗。")
        
        # 存檔
        with open("raw_menu_data.json", "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    asyncio.run(get_platform_data_brute_force("王小二牛肉麵"))