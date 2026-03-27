"""
Penti.com -- Scrape full category tree from site navigation
Location: scripts/penti_categories.py
Output: data/penti/penti_category_tree.json

Usage:
    python3 scripts/penti_categories.py
"""

import asyncio
import json
from pathlib import Path
from playwright.async_api import async_playwright

OUTPUT = Path(__file__).parent.parent / "data" / "penti" / "penti_category_tree.json"
BASE   = "https://www.penti.com/tr"


async def scrape_categories():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
            locale="tr-TR",
        )
        page = await context.new_page()

        print("Loading homepage...")
        await page.goto(BASE, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(3000)

        raw = await page.evaluate("""() => {
            const links = [...document.querySelectorAll('a[href*="/tr/c/"]')];
            return links.map(a => ({
                text: a.innerText.trim(),
                href: a.href,
            })).filter(l => l.text && l.href);
        }""")

        seen = set()
        categories = []
        for item in raw:
            slug = item["href"].split("/tr/c/")[-1].split("?")[0].strip("/")
            if slug and slug not in seen:
                seen.add(slug)
                categories.append({
                    "slug": slug,
                    "name": item["text"],
                    "url":  item["href"],
                })

        print(f"Found {len(categories)} categories on homepage.")

        all_slugs = set(c["slug"] for c in categories)

        for cat in categories[:]:
            try:
                await page.goto(cat["url"], wait_until="domcontentloaded", timeout=20000)
                await page.wait_for_timeout(1500)

                sub = await page.evaluate("""() => {
                    const links = [...document.querySelectorAll('a[href*="/tr/c/"]')];
                    return links.map(a => ({
                        text: a.innerText.trim(),
                        href: a.href,
                    })).filter(l => l.text && l.href);
                }""")

                for item in sub:
                    slug = item["href"].split("/tr/c/")[-1].split("?")[0].strip("/")
                    if slug and slug not in all_slugs:
                        all_slugs.add(slug)
                        categories.append({
                            "slug":   slug,
                            "name":   item["text"],
                            "url":    item["href"],
                            "parent": cat["slug"],
                        })

            except Exception as e:
                print(f"  Error [{cat['slug']}]: {e}")

        await browser.close()

    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(categories, f, ensure_ascii=False, indent=2)

    print(f"\nTotal unique categories: {len(categories)}")
    print(f"-> {OUTPUT}")

    for c in sorted(categories, key=lambda x: x["slug"]):
        parent = f"  (parent: {c.get('parent', '')})" if c.get("parent") else ""
        print(f"  /c/{c['slug']}  --  {c['name']}{parent}")


asyncio.run(scrape_categories())
