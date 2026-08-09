"""
NIO Knowledge Base Cleaner
============================
Post-processes the raw scraped knowledge base to:
1. Filter out Hindi/Devanagari text, keeping only English content
2. Remove boilerplate (navigation, social share, etc.)
3. Remove duplicate text blocks
4. Produce a clean, well-formatted Markdown knowledge base
"""

import json
import re
import sys
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def is_english(text: str) -> bool:
    """Check if text is primarily English (Latin script)."""
    if not text.strip():
        return False
    # Count characters in different scripts
    latin_chars = len(re.findall(r'[a-zA-Z]', text))
    devanagari_chars = len(re.findall(r'[\u0900-\u097F]', text))
    total_alpha = latin_chars + devanagari_chars
    
    if total_alpha == 0:
        # Pure numbers/symbols — keep if has useful content
        return len(text.strip()) > 3
    
    # Keep if at least 60% Latin characters
    return (latin_chars / total_alpha) > 0.6


def clean_text(text: str) -> str:
    """Clean a text block."""
    # Remove common boilerplate patterns
    boilerplate = [
        r'Share this content',
        r'E-mail\s+Tweet\s+Like\s+Share',
        r'Offline Mode',
        r'Content is loading\.\.\.',
        r'Pin it',
        r'Telegram',
        r'WhatsApp',
        r'LINE\b',
        r'Close\s+Share',
        r'Atom\b',
        r'Skip to main content',
        r'Back to top',
        r'Website Last Updated',
        r'Copyright ©',
        r'Terms and Conditions Apply',
        r'Powered by',
        r'Screen Reader Access',
        r'Contents Contribution',
        r'Select Website',
        r'Google Translate',
        r'E-mail$',
        r'^Share$',
        r'^Tweet$',
        r'^Like$',
        r'^Close$',
        r'^Apply$',
    ]
    
    for pattern in boilerplate:
        if re.search(pattern, text, re.IGNORECASE):
            # If the text IS the boilerplate (short match), skip it
            if len(text.strip()) < 50:
                return ""
    
    # Remove inline Hindi text fragments mixed with English
    # This catches patterns like "Home रिक्तियां अस्थायी"
    text = re.sub(r'[\u0900-\u097F\u0964\u0965]+(\s*[\u0900-\u097F\u0964\u0965]*)*', ' ', text)
    
    # Clean up multiple spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def is_boilerplate(text: str) -> bool:
    """Check if text is boilerplate/navigation noise."""
    lower = text.lower().strip()
    
    # Skip very short fragments
    if len(lower) < 6:
        return True
    
    boilerplate_exact = {
        'share', 'tweet', 'like', 'e-mail', 'pin it', 'line', 'telegram',
        'whatsapp', 'close', 'apply', 'atom', 'offline mode',
        'share this content', 'close share', 'back to top',
        'content is loading...', 'home', 'contents contribution',
    }
    
    if lower in boilerplate_exact:
        return True
    
    # Navigation breadcrumb patterns
    if re.match(r'^home\s+\w+(\s+\w+){0,3}$', lower):
        return True
    
    return False


def process_knowledge_base(input_path: str, output_json: str, output_md: str):
    """Process raw knowledge base and produce clean output."""
    
    with open(input_path, 'r', encoding='utf-8') as f:
        raw_kb = json.load(f)
    
    clean_kb = {}
    stats = {'total_blocks': 0, 'kept_blocks': 0, 'categories': {}}
    
    for category, pages in raw_kb.items():
        clean_pages = []
        category_block_count = 0
        
        for page in pages:
            clean_content = []
            seen_in_page = set()
            
            for text in page.get('text_content', []):
                stats['total_blocks'] += 1
                
                # Skip non-English
                if not is_english(text):
                    continue
                
                # Clean the text
                cleaned = clean_text(text)
                if not cleaned:
                    continue
                
                # Skip boilerplate
                if is_boilerplate(cleaned):
                    continue
                
                # Skip very short fragments
                if len(cleaned) < 10:
                    continue
                
                # Deduplicate within page
                normalized = cleaned.lower().strip()
                if normalized in seen_in_page:
                    continue
                seen_in_page.add(normalized)
                
                clean_content.append(cleaned)
                stats['kept_blocks'] += 1
                category_block_count += 1
            
            if clean_content:
                clean_pages.append({
                    'title': clean_text(page.get('title', 'Untitled')),
                    'url': page['url'],
                    'content': clean_content,
                })
        
        clean_kb[category] = clean_pages
        stats['categories'][category] = {
            'pages': len(clean_pages),
            'blocks': category_block_count,
        }
    
    # Save clean JSON
    with open(output_json, 'w', encoding='utf-8') as f:
        json.dump(clean_kb, f, indent=2, ensure_ascii=False)
    
    # Generate clean Markdown
    md_lines = []
    md_lines.append("# CSIR-NIO Knowledge Base (English)")
    md_lines.append(f"\n_Extracted and cleaned on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_")
    md_lines.append(f"\n_Source: https://www.nio.res.in_\n")
    md_lines.append("---\n")
    
    # Table of contents
    md_lines.append("## Table of Contents\n")
    for i, category in enumerate(clean_kb.keys(), 1):
        anchor = category.lower().replace(' ', '-').replace('&', '').replace('--', '-')
        page_count = stats['categories'][category]['pages']
        md_lines.append(f"{i}. [{category}](#{anchor}) ({page_count} pages)")
    md_lines.append("\n---\n")
    
    for category, pages in clean_kb.items():
        md_lines.append(f"\n## {category}\n")
        
        if not pages:
            md_lines.append("_No English content extracted for this category._\n")
            continue
        
        for page_data in pages:
            title = page_data.get('title', 'Untitled')
            if title:
                md_lines.append(f"\n### {title}")
            md_lines.append(f"**Source:** {page_data['url']}\n")
            
            for para in page_data['content']:
                md_lines.append(f"{para}\n")
            
            md_lines.append("---\n")
    
    with open(output_md, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md_lines))
    
    # Print summary
    print("=" * 60)
    print("CLEANING SUMMARY")
    print("=" * 60)
    print(f"  Total raw text blocks:  {stats['total_blocks']}")
    print(f"  Kept (English, clean):  {stats['kept_blocks']}")
    print(f"  Filtered out:           {stats['total_blocks'] - stats['kept_blocks']}")
    print(f"  Retention rate:         {stats['kept_blocks']/max(stats['total_blocks'],1)*100:.1f}%")
    print()
    print("  Per Category:")
    for cat, cat_stats in stats['categories'].items():
        print(f"    {cat:25s}  {cat_stats['pages']:3d} pages, {cat_stats['blocks']:5d} blocks")
    print()
    print(f"  Output JSON: {output_json}")
    print(f"  Output MD:   {output_md}")


if __name__ == '__main__':
    process_knowledge_base(
        'nio_knowledge_base.json',
        'nio_knowledge_base_clean.json',
        'nio_knowledge_base_clean.md',
    )
