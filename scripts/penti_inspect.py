"""
Penti.com -- Product page HTML inspector
Finds real CSS selectors for price, size, images, color, material.

Location: scripts/penti_inspect.py
Usage:
    python3 scripts/penti_inspect.py
"""
import asyncio
from playwright.async_api import async_playwright

URL = "https://www.penti.com/tr/kadin/ic-giyim/sutyen/balensiz-sutyen/siyah-micro-lace-triangle-sutyen/p/PLEL694H25SK-BK3"

async def inspect():
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
            locale="tr-TR",
        )
        page = await context.new_page()
        await page.goto(URL, wait_until="domcontentloaded", timeout=30000)
        await page.wait_for_timeout(3000)

        print("\n" + "="*60)
        print("1) PRICE -- elements containing TL or currency symbol")
        print("="*60)
        results = await page.evaluate("""() => {
            const hits = [];
            document.querySelectorAll('*').forEach(el => {
                const t = el.innerText ? el.innerText.trim() : '';
                if ((t.includes('TL') || t.includes(','))
                    && t.length < 30
                    && el.children.length === 0) {
                    hits.push({ tag: el.tagName, cls: el.className, text: t });
                }
            });
            return hits.slice(0, 15);
        }""")
        for r in results:
            print(f"  <{r['tag']} class=\"{r['cls']}\">  ->  {r['text']}")

        print("\n" + "="*60)
        print("2) SIZE -- button or list elements")
        print("="*60)
        results = await page.evaluate("""() => {
            const hits = [];
            document.querySelectorAll('button, li, span, div').forEach(el => {
                const t = el.innerText ? el.innerText.trim() : '';
                if (/^(XS|S|M|L|XL|XXL|[0-9]{2}[A-D]?|[0-9]{2}[/][0-9]{2})$/.test(t)) {
                    hits.push({
                        tag: el.tagName,
                        cls: el.className.substring(0, 60),
                        text: t,
                        disabled: el.disabled || el.classList.contains('disabled') || el.classList.contains('out-of-stock')
                    });
                }
            });
            return hits.slice(0, 20);
        }""")
        for r in results:
            stock = "OUT OF STOCK" if r['disabled'] else "IN STOCK"
            print(f"  <{r['tag']} class=\"{r['cls']}\">  ->  {r['text']}  [{stock}]")

        print("\n" + "="*60)
        print("3) IMAGES -- product images")
        print("="*60)
        results = await page.evaluate("""() => {
            const hits = [];
            document.querySelectorAll('img').forEach(img => {
                const src = img.dataset.src || img.src || '';
                if (src && src.includes('file-penti') && !src.includes('category_')) {
                    hits.push({ cls: img.className.substring(0, 60), src: src.substring(0, 100) });
                }
            });
            return [...new Set(hits.map(h => JSON.stringify(h)))].map(s => JSON.parse(s)).slice(0, 5);
        }""")
        for r in results:
            print(f"  class=\"{r['cls']}\"")
            print(f"  src: {r['src']}")
            print()

        print("\n" + "="*60)
        print("4) COLOR -- elements with color-related classes")
        print("="*60)
        results = await page.evaluate("""() => {
            const hits = [];
            document.querySelectorAll('*').forEach(el => {
                const cls = el.className ? el.className.toString() : '';
                if ((cls.includes('color') || cls.includes('colour') || cls.includes('renk'))
                    && el.children.length === 0
                    && el.innerText && el.innerText.trim().length > 0
                    && el.innerText.trim().length < 40) {
                    hits.push({ tag: el.tagName, cls: cls.substring(0, 60), text: el.innerText.trim() });
                }
            });
            return hits.slice(0, 8);
        }""")
        for r in results:
            print(f"  <{r['tag']} class=\"{r['cls']}\">  ->  {r['text']}")

        print("\n" + "="*60)
        print("5) JSON-LD -- product structured data")
        print("="*60)
        ld = await page.evaluate("""() => {
            for (const s of document.querySelectorAll('script[type="application/ld+json"]')) {
                try {
                    const d = JSON.parse(s.textContent);
                    if (d['@type'] === 'Product') return JSON.stringify(d, null, 2).substring(0, 800);
                } catch(e) {}
            }
            return 'NOT FOUND';
        }""")
        print(ld)

        print("\n" + "="*60)
        print("6) MATERIAL -- accordion/tab content")
        print("="*60)
        await page.evaluate(
            "() => { document.querySelectorAll("
            "  '[class*=\"accordion\"] button, [data-toggle], [aria-expanded=\"false\"]'"
            ").forEach(btn => { try { btn.click(); } catch(e) {} }); }"
        )
        await page.wait_for_timeout(1000)

        results = await page.evaluate(
            "() => {"
            "  const hits = [];"
            "  const keywords = ['Polyester', 'Pamuk', 'Elastan', 'Naylon', 'Viskon', 'Modal', 'Lyocell', 'Akrilik', 'Poliamid'];"
            "  document.querySelectorAll('*').forEach(el => {"
            "    const t = el.innerText ? el.innerText.trim() : '';"
            "    if (t.includes('%') && keywords.some(k => t.includes(k)) && t.length < 200) {"
            "      hits.push({ tag: el.tagName, cls: el.className.substring(0,60), text: t });"
            "    }"
            "  });"
            "  return hits.slice(0, 10);"
            "}"
        )
        if results:
            for r in results:
                print(f"  <{r['tag']} class=\"{r['cls']}\">")
                print(f"  text: {r['text']}")
                print()
        else:
            print("  Not found -- accordion may not have opened")

        await browser.close()

asyncio.run(inspect())
