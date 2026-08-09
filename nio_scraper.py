"""
NIO Knowledge Base Scraper
===========================
Uses Playwright in headful mode to bypass Anubis bot protection.
Visits all key NIO pages, extracts English text content,
and saves a categorized knowledge base.
"""

import asyncio
import json
import re
import sys

# Force UTF-8 output on Windows to handle non-ASCII characters
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')
from datetime import datetime
from urllib.parse import urljoin, urlparse, parse_qs, urlencode, urlunparse
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup

# --- Category -> URL Mapping ---
CATEGORY_URLS = {
    "Recruitment & HR": [
        "https://www.nio.res.in/vacancies",
        "https://www.nio.res.in/vacancies/temporary",
        "https://www.nio.res.in/vacancies/permanent",
        "https://www.nio.res.in/human-resource",
        "https://www.nio.res.in/human-resource/recruitment",
        "https://www.nio.res.in/human-resource/project-personnel",
        "https://www.nio.res.in/human-resource/hr-related-documents-manuals-office-memorandum",
        "https://www.nio.res.in/human-resource/grievance",
        "https://www.nio.res.in/human-resource/faculty-appreciation",
        "https://www.nio.res.in/human-resource/capacity-building",
    ],
    "Internship & Education": [
        "https://www.nio.res.in/human-resource/students",
        "https://www.nio.res.in/human-resource/students/interns",
        "https://www.nio.res.in/human-resource/students/current-interns",
        "https://www.nio.res.in/human-resource/students/past-interns",
        "https://www.nio.res.in/human-resource/students/doctoral",
        "https://www.nio.res.in/human-resource/students/doctoral/phd-details",
        "https://www.nio.res.in/human-resource/students/doctoral/phd-details/ongoing",
        "https://www.nio.res.in/human-resource/students/doctoral/phd-details/completed",
        "https://www.nio.res.in/visitors/teachers-student",
        "https://www.nio.res.in/visitors/teachers-student/teachers-workshop",
        "https://www.nio.res.in/visitors/teachers-student/student-programme",
    ],
    "Research Division": [
        "https://www.nio.res.in/research",
        "https://www.nio.res.in/departments/r-and-d-groups",
        "https://www.nio.res.in/departments/r-and-d-groups/biological-oceanography",
        "https://www.nio.res.in/departments/r-and-d-groups/chemical-oceanography",
        "https://www.nio.res.in/departments/r-and-d-groups/geological-oceanography",
        "https://www.nio.res.in/departments/r-and-d-groups/integrative-oceanography-division",
        "https://www.nio.res.in/departments/r-and-d-groups/marine-archaeology",
        "https://www.nio.res.in/departments/r-and-d-groups/marine-instrumentation",
        "https://www.nio.res.in/departments/r-and-d-groups/ocean-engineering",
        "https://www.nio.res.in/departments/r-and-d-groups/physical-oceanography",
        "https://www.nio.res.in/research/projects",
        "https://www.nio.res.in/research/projects/institute",
        "https://www.nio.res.in/research/projects/ongoing-grant-in-aid-projects",
        "https://www.nio.res.in/research/projects/completed-grant-in-aid-projects",
        "https://www.nio.res.in/research/collaborations",
        "https://www.nio.res.in/research/collaborations/national",
        "https://www.nio.res.in/research/collaborations/international",
        "https://www.nio.res.in/research/patents-technology",
        "https://www.nio.res.in/research/patents-technology/patents",
        "https://www.nio.res.in/research/technologies",
        "https://www.nio.res.in/research-highlights",
        "https://www.nio.res.in/consultancy",
        "https://www.nio.res.in/consultancy/services",
        "https://www.nio.res.in/consultancy/csr",
        "https://www.nio.res.in/consultancy/csr/welcome-corporate",
        "https://www.nio.res.in/consultancy/projects",
        "https://www.nio.res.in/consultancy/projects/ongoing-consultancy-projects",
        "https://www.nio.res.in/consultancy/projects/completed-consultancy-projects",
    ],
    "Scientists": [
        "https://www.nio.res.in/research/researchers",
        "https://www.nio.res.in/research/researchers/search-by-name-or-designation-or-location-or-specialization",
        "https://www.nio.res.in/research/researchers/retired-researchers",
        "https://www.nio.res.in/about_nio/staff",
        "https://www.nio.res.in/about_nio/staff/permanent_staff",
        "https://www.nio.res.in/about_nio/staff/temporary_staff",
        "https://www.nio.res.in/about_nio/staff/former_staff",
    ],
    "Contact Us": [
        "https://www.nio.res.in/contact-us",
        "https://www.nio.res.in/contact-us/head-quarters-goa",
        "https://www.nio.res.in/contact-us/rc-kochi",
        "https://www.nio.res.in/contact-us/rc-mumbai",
        "https://www.nio.res.in/contact-us/rc-vishakapatnam",
    ],
    "Visitor Information": [
        "https://www.nio.res.in/visitors",
        "https://www.nio.res.in/visitors/visits",
        "https://www.nio.res.in/visitors/visits/visiting-nio",
        "https://www.nio.res.in/visitors/visits/visitors-area",
        "https://www.nio.res.in/visitors/visits/guest-lectures",
        "https://www.nio.res.in/visitors/visits/dignitaries-visit",
        "https://www.nio.res.in/visitors/science-exibition",
        "https://www.nio.res.in/visitors/open-days",
    ],
    "Guest House": [
        "https://www.nio.res.in/visitors/visits/guest-house-booking",
    ],
    "Facilities": [
        "https://www.nio.res.in/about_nio/infrastructure",
        "https://www.nio.res.in/about_nio/infrastructure/laboratories-and-estate",
        "https://www.nio.res.in/about_nio/infrastructure/central-analytical-facility",
        "https://www.nio.res.in/research/research-vessels",
        "https://www.nio.res.in/research/research-vessels/rv-gaveshani",
        "https://www.nio.res.in/research/research-vessels/crv-sagar-sukti",
        "https://www.nio.res.in/research/research-vessels/rv-sindhu-sankalp",
        "https://www.nio.res.in/research/research-vessels/rv-sindhu-sadhana",
    ],
    "Tenders": [
        "https://www.nio.res.in/tenders",
        "https://www.nio.res.in/tenders/tenders-open",
        "https://www.nio.res.in/tenders/tenders-archive",
        "https://www.nio.res.in/tenders/purchase-orders",
        "https://www.nio.res.in/tenders/annual-procurement-plan",
        "https://www.nio.res.in/contract-details",
    ],
    "ACSIR": [
        "https://www.nio.res.in/human-resource/acsir",
        "https://www.nio.res.in/human-resource/acsir/admissions",
        "https://www.nio.res.in/human-resource/acsir/acsir-students",
        "https://www.nio.res.in/human-resource/acsir/acsir-phd-awardees",
        "https://www.nio.res.in/human-resource/acsir/acsir-related-documents-manuals-office-memorandum",
    ],
    "About NIO": [
        "https://www.nio.res.in/about_nio",
        "https://www.nio.res.in/about_nio/general-information",
        "https://www.nio.res.in/about_nio/general-information/nio-at-a-glance",
        "https://www.nio.res.in/about_nio/general-information/evolution-of-nio",
        "https://www.nio.res.in/about_nio/general-information/mission_mandate",
        "https://www.nio.res.in/about_nio/general-information/research-council",
        "https://www.nio.res.in/about_nio/general-information/management-council",
        "https://www.nio.res.in/about_nio/general-information/directors-desk",
        "https://www.nio.res.in/about_nio/general-information/annual-reports",
        "https://www.nio.res.in/about_nio/general-information/former-directors",
        "https://www.nio.res.in/about_nio/performance",
        "https://www.nio.res.in/about_nio/performance/research-contributions",
        "https://www.nio.res.in/about_nio/performance/ecf",
        "https://www.nio.res.in/awards",
        "https://www.nio.res.in/departments",
        "https://www.nio.res.in/departments/administrative-support-groups",
        "https://www.nio.res.in/departments/regional-centers",
        "https://www.nio.res.in/departments/regional-centers/csirnio-rc-kochi",
        "https://www.nio.res.in/departments/regional-centers/csirnio-rc-mumbai",
        "https://www.nio.res.in/departments/regional-centers/csirnio-rc-visakhapatnam",
        "https://www.nio.res.in/departments/support-groups",
        "https://www.nio.res.in/transparency/right-to-information",
    ],
    "Publications": [
        "https://www.nio.res.in/research/publications",
    ],
    "News & Events": [
        "https://www.nio.res.in/news",
        "https://www.nio.res.in/events",
        "https://www.nio.res.in/notices",
    ],
    "CSIR Activities": [
        "https://www.nio.res.in/swachchta-activities",
        "https://www.nio.res.in/csir-nio-social-feeds",
    ],
    "Any Other": [
        "https://www.nio.res.in/policy-documents",
        "https://www.nio.res.in/policy-documents/website-policies",
        "https://www.nio.res.in/faq",
        "https://www.nio.res.in/galleries/categories",
        "https://www.nio.res.in/videos",
    ],
}


def ensure_english(url: str) -> str:
    """Append ?lang=en to the URL if not already present."""
    parsed = urlparse(url)
    qs = parse_qs(parsed.query)
    qs['lang'] = ['en']
    new_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def extract_text_from_html(html: str, url: str) -> dict:
    """
    Parse HTML and return structured text content.
    Returns dict with title, main_content, tables, and lists.
    """
    soup = BeautifulSoup(html, 'html.parser')

    # Remove script, style, nav clutter, footer
    for tag in soup.find_all(['script', 'style', 'noscript', 'iframe']):
        tag.decompose()

    # Try to find the page title
    title = ""
    title_tag = soup.find('title')
    if title_tag:
        title = title_tag.get_text(strip=True)

    # OG title as fallback
    og_title = soup.find('meta', property='og:title')
    if og_title and og_title.get('content'):
        title = og_title['content']

    # Extract main content area - NIO typically uses these containers
    main_content_areas = []
    content_selectors = [
        {'class_': re.compile(r'main-content|content-area|page-content|article-content')},
        {'id': re.compile(r'main-content|content|page-content')},
        {'class_': 'col-md-9'},
        {'class_': 'col-md-12'},
        {'role': 'main'},
    ]

    for selector in content_selectors:
        found = soup.find_all('div', **selector)
        if found:
            main_content_areas.extend(found)
            break

    # If nothing found, use body
    if not main_content_areas:
        body = soup.find('body')
        if body:
            main_content_areas = [body]

    # Extract text
    paragraphs = []
    tables_data = []
    lists_data = []

    for area in main_content_areas:
        # Get paragraphs
        for p in area.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'span', 'div', 'li', 'td', 'th', 'dd', 'dt']):
            text = p.get_text(separator=' ', strip=True)
            # Filter out very short meaningless text and navigation items
            if text and len(text) > 5 and not text.startswith('×'):
                # Skip common nav/footer items
                skip_patterns = [
                    'Select Website', 'Skip to', 'Enable Google Translate',
                    'Loading', 'Back to Top', 'Please enable javascript',
                    'Copyright ©', 'Website Last Updated', 'Website designed',
                    'Powered by', 'Screen Reader', 'CSIR-NIO Loading',
                    'Don\'t click me', 'Making sure you\'re not a bot',
                ]
                if any(pat.lower() in text.lower() for pat in skip_patterns):
                    continue
                paragraphs.append(text)

        # Get tables
        for table in area.find_all('table'):
            rows = []
            for tr in table.find_all('tr'):
                cells = [td.get_text(strip=True) for td in tr.find_all(['td', 'th'])]
                if any(cells):
                    rows.append(cells)
            if rows:
                tables_data.append(rows)

    # Deduplicate paragraphs while preserving order
    seen = set()
    unique_paragraphs = []
    for p in paragraphs:
        normalized = ' '.join(p.split())
        if normalized not in seen and len(normalized) > 5:
            seen.add(normalized)
            unique_paragraphs.append(normalized)

    return {
        'title': title,
        'url': url,
        'text_content': unique_paragraphs,
        'tables': tables_data,
    }


async def scrape_page(page, url: str, retries: int = 2) -> str:
    """Navigate to a URL, wait for bot protection to clear, return HTML content."""
    english_url = ensure_english(url)
    print(f"  -> Navigating to: {english_url}")

    for attempt in range(retries + 1):
        try:
            await page.goto(english_url, wait_until='domcontentloaded', timeout=30000)

            # Wait for Anubis bot protection to clear
            await page.wait_for_timeout(3000)

            # Check if we're still on the bot protection page
            title = await page.title()
            if "bot" in title.lower() or "making sure" in title.lower():
                print(f"    [WAIT] Bot protection active (attempt {attempt+1}), waiting longer...")
                await page.wait_for_timeout(8000)
                title = await page.title()
                if "bot" in title.lower() or "making sure" in title.lower():
                    if attempt < retries:
                        print(f"    [RETRY] Retrying...")
                        continue
                    else:
                        print(f"    [WARN] Could not bypass bot protection for {url}")
                        return ""

            # Wait a bit more for dynamic content to load
            await page.wait_for_timeout(2000)

            content = await page.content()
            print(f"    [OK] Got {len(content)} bytes")
            return content

        except Exception as e:
            print(f"    [ERR] Error (attempt {attempt+1}): {e}")
            if attempt < retries:
                await page.wait_for_timeout(3000)
            else:
                return ""

    return ""


def generate_markdown(knowledge_base: dict) -> str:
    """Convert the knowledge base dict into a readable Markdown document."""
    lines = []
    lines.append("# CSIR-NIO Knowledge Base")
    lines.append(f"\n_Extracted on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n")
    lines.append("---\n")

    for category, pages in knowledge_base.items():
        lines.append(f"\n## {category}\n")

        if not pages:
            lines.append("_No content extracted for this category._\n")
            continue

        for page_data in pages:
            if not page_data.get('text_content') and not page_data.get('tables'):
                continue

            lines.append(f"\n### {page_data.get('title', 'Untitled')}")
            lines.append(f"**Source:** {page_data['url']}\n")

            # Text content
            if page_data.get('text_content'):
                for para in page_data['text_content']:
                    lines.append(f"{para}\n")

            # Tables
            if page_data.get('tables'):
                for table in page_data['tables']:
                    if not table:
                        continue
                    # First row as header
                    header = table[0]
                    lines.append("\n| " + " | ".join(str(h) for h in header) + " |")
                    lines.append("| " + " | ".join("---" for _ in header) + " |")
                    for row in table[1:]:
                        # Pad row to match header length
                        padded = row + [''] * (len(header) - len(row))
                        lines.append("| " + " | ".join(str(c) for c in padded[:len(header)]) + " |")
                    lines.append("")

            lines.append("---\n")

    return "\n".join(lines)


async def main():
    print("=" * 60)
    print("NIO Knowledge Base Scraper")
    print("=" * 60)

    knowledge_base = {}
    total_urls = sum(len(urls) for urls in CATEGORY_URLS.values())
    scraped_count = 0
    failed_urls = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
            viewport={'width': 1280, 'height': 720},
        )
        page = await context.new_page()

        # First, visit the homepage to establish cookies/session
        print("\n[*] Establishing session with NIO homepage...")
        await page.goto('https://www.nio.res.in/?lang=en', wait_until='domcontentloaded', timeout=30000)
        await page.wait_for_timeout(8000)  # Wait for Anubis to clear

        title = await page.title()
        if "bot" in title.lower():
            print("[WAIT] Bot protection still active, waiting more...")
            await page.wait_for_timeout(10000)

        print(f"[OK] Session established. Page title: {await page.title()}")

        for category, urls in CATEGORY_URLS.items():
            print(f"\n{'='*50}")
            print(f"[CATEGORY] {category} ({len(urls)} pages)")
            print(f"{'='*50}")

            category_pages = []

            for url in urls:
                scraped_count += 1
                print(f"\n[{scraped_count}/{total_urls}] Scraping: {url}")

                html = await scrape_page(page, url)

                if html:
                    page_data = extract_text_from_html(html, url)

                    # Only add if we got meaningful content
                    content_count = len(page_data.get('text_content', []))
                    if content_count > 0:
                        category_pages.append(page_data)
                        print(f"    [OK] Extracted {content_count} text blocks")
                    else:
                        print(f"    [WARN] No meaningful text content found")
                        failed_urls.append(url)
                else:
                    failed_urls.append(url)

                # Small delay between pages to be polite
                await page.wait_for_timeout(1500)

            knowledge_base[category] = category_pages
            print(f"\n  -> {category}: {len(category_pages)} pages with content")

        await browser.close()

    # Save JSON
    json_path = 'nio_knowledge_base.json'
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(knowledge_base, f, indent=2, ensure_ascii=False)
    print(f"\n[OK] Saved JSON knowledge base to {json_path}")

    # Save Markdown
    md_path = 'nio_knowledge_base.md'
    md_content = generate_markdown(knowledge_base)
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write(md_content)
    print(f"[OK] Saved Markdown knowledge base to {md_path}")

    # Summary
    print(f"\n{'='*60}")
    print(f"SCRAPING SUMMARY")
    print(f"{'='*60}")
    total_pages_with_content = sum(len(pages) for pages in knowledge_base.values())
    print(f"  Total URLs attempted: {total_urls}")
    print(f"  Pages with content:   {total_pages_with_content}")
    print(f"  Failed/empty:         {len(failed_urls)}")

    if failed_urls:
        print(f"\n  [WARN] Failed URLs:")
        for u in failed_urls:
            print(f"    - {u}")

    # Save failed URLs for reference
    if failed_urls:
        with open('failed_urls.txt', 'w', encoding='utf-8') as f:
            f.write('\n'.join(failed_urls))
        print(f"\n  Failed URLs saved to failed_urls.txt")


if __name__ == '__main__':
    asyncio.run(main())
