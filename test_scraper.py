import asyncio
from playwright.async_api import async_playwright

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
        )
        page = await context.new_page()
        
        await page.goto('https://www.nio.res.in/departments/6/technical/5')
        
        print("Waiting for bot protection to clear...")
        await page.wait_for_timeout(5000)
        
        title = await page.title()
        if "bot" in title.lower() or "noes" in title.lower():
            print(f"Still blocked. Title: {title}. Waiting more...")
            await page.wait_for_timeout(10000)
            
        content = await page.content()
        print("Page loaded. Length:", len(content))
        
        with open("nio_tech_page.html", "w", encoding="utf-8") as f:
            f.write(content)
            
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
