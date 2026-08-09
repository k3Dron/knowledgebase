import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import json
from urllib.parse import urljoin

async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36'
        )
        page = await context.new_page()
        
        url = 'https://www.nio.res.in/'
        await page.goto(url)
        
        print("Waiting for bot protection to clear...")
        await page.wait_for_timeout(5000)
        
        title = await page.title()
        if "bot" in title.lower() or "noes" in title.lower():
            print(f"Still blocked. Title: {title}. Waiting more...")
            await page.wait_for_timeout(10000)
            
        content = await page.content()
        
        soup = BeautifulSoup(content, 'html.parser')
        
        # Extract links
        links = []
        for a in soup.find_all('a', href=True):
            href = a['href']
            text = a.get_text(strip=True)
            if href.startswith('/') or href.startswith('http'):
                full_url = urljoin(url, href)
                if 'nio.res.in' in full_url:
                    links.append({'text': text, 'url': full_url})
                    
        with open('nio_links.json', 'w') as f:
            json.dump(links, f, indent=4)
            
        print(f"Extracted {len(links)} links")
        
        await browser.close()

if __name__ == '__main__':
    asyncio.run(main())
