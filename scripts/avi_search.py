"""Aviasales flight search via direct URL navigation.

Bypasses Aviasales' SPA form (which has a known bug that resets pax to 1
and falls back to recent searches). The URL route
/search/{ORIG}{DDMM}{DEST}[{DDMM}]{N} is authoritative.

Usage:
  python avi_search.py OUT MOW BJV 25.06.2026 02.07.2026 2 --direct
  python avi_search.py RET BJV MOW 02.07.2026 09.07.2026 2 --direct
"""
from __future__ import annotations
import asyncio, re, sys
from pathlib import Path
from playwright.async_api import async_playwright

CDP = "http://127.0.0.1:18800"
OUT_DIR = Path("/tmp")

def ddmm(date: str) -> str:
    """25.06.2026 -> 2506"""
    d, m, _ = date.split(".")
    return d + m

def search_url(origin: str, dest: str, dep: str, ret: str | None, adults: int) -> str:
    url = f"https://www.aviasales.ru/search/{origin}{ddmm(dep)}{dest}"
    if ret:
        url += ddmm(ret)
    url += str(adults)
    return url

async def wait_prices_loaded(page, label, timeout_ms=45000):
    try:
        await page.wait_for_function(
            """() => {
                const txt = document.body.innerText || '';
                const has = /\\d[\\d\\s]*[\\u202f ]?₽/.test(txt);
                const loading = /(ищем|подбираем|загрузка)/i.test(txt);
                const spinner = document.querySelector('[class*="loader" i],[class*="spinner" i]');
                return has && !loading && !spinner;
            }""",
            timeout=timeout_ms,
        )
    except Exception:
        pass

async def apply_direct_filter(page) -> bool:
    """Click 'Прямые рейсы' link in filters panel. Returns False if not found."""
    try:
        await page.locator('a:has-text("Прямые рейсы")').first.click(timeout=5000)
        await page.wait_for_timeout(2000)
        return True
    except Exception:
        return False

async def grab(label: str, origin: str, dest: str, dep: str, ret: str | None, adults: int, direct: bool):
    url = search_url(origin, dest, dep, ret, adults)
    print(f"\n=== {label}: {origin} -> {dest}, dep={dep}, ret={ret}, adults={adults}, direct={direct} ===")
    print(f"  url: {url}")
    async with async_playwright() as p:
        browser = await p.chromium.connect_over_cdp(CDP)
        ctx = browser.contexts[0] if browser.contexts else await browser.new_context()
        page = await ctx.new_page() if not ctx.pages else ctx.pages[0]
        await page.goto(url, timeout=60000, wait_until="domcontentloaded")
        await wait_prices_loaded(page, label)
        if direct:
            ok = await apply_direct_filter(page)
            if not ok:
                print("  direct filter: not found, results include all flights")
        try:
            pax_txt = await page.locator('[data-test-id="passenger-numbers"]').first.inner_text(timeout=2000)
            print(f"  pax in form: {pax_txt!r}")
        except Exception:
            pax_txt = "n/a"
        body = await page.evaluate("() => document.body.innerText")
        prices = re.findall(r"\d[\d\s\u202f\xa0]*\s*₽", body)
        print(f"  prices_count = {len(prices)}")
        clean = []
        for line in [l.strip() for l in body.splitlines() if "₽" in l and 0 < len(l.strip()) < 100]:
            if line not in clean:
                clean.append(line)
        print(f"  unique_lines_with_rub = {len(clean)}")
        if "пассажир" in pax_txt and str(adults) in pax_txt and len(prices) >= 3:
            shot = OUT_DIR / f"avi_{label}_{origin}_{dest}.png"
            await page.screenshot(path=str(shot), full_page=True)
            print(f"  ✓ saved {shot}")
        else:
            print(f"  ❌ not saved — pax={pax_txt!r}, prices={len(prices)}")
        print("  top lines:")
        for line in clean[:10]:
            print(f"    {line}")
        await browser.close()

def main():
    args = sys.argv[1:]
    direct = "--direct" in args
    args = [a for a in args if a != "--direct"]
    label, origin, dest, dep, ret, adults = args[0], args[1], args[2], args[3], args[4], int(args[5])
    asyncio.run(grab(label, origin, dest, dep, ret, adults, direct))

if __name__ == "__main__":
    main()
