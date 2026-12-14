"""Screenshots of the live site for the YouTube API compliance audit form."""
import asyncio, os
from playwright.async_api import async_playwright
B = "https://rupply1214-a11y.github.io/patternsbyrish-site/"
OUT = os.path.dirname(os.path.abspath(__file__))
MARK = """()=>{for(const a of document.querySelectorAll('.foot a')){if(/Privacy policy|YouTube channel|Terms of service|YouTube Terms|Google Privacy/.test(a.textContent)){a.style.outline='3px solid #e00';a.style.outlineOffset='3px';}}}"""
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1280, "height": 900})
        for path, name in (("privacy/", "1_privacy_policy"), ("terms/", "3_terms_of_service")):
            await pg.goto(B + path, wait_until="networkidle")
            await pg.wait_for_timeout(1500)
            await pg.screenshot(path=f"{OUT}/{name}.png", full_page=True)
        await pg.goto(B, wait_until="networkidle")
        await pg.evaluate(MARK)
        await pg.evaluate("()=>{const e=document.querySelector('.foot-in');e&&e.scrollIntoView({block:'center'})}")
        await pg.wait_for_timeout(2500)
        await pg.screenshot(path=f"{OUT}/2_homepage_footer.png")
        await pg.evaluate("()=>scrollTo(0,0)")
        await pg.wait_for_timeout(1500)
        await pg.screenshot(path=f"{OUT}/2_homepage_full.png", full_page=True)
        await b.close()
asyncio.run(main())
