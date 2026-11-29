"""Real screen-recording B-roll (makes videos feel human, not AI):
opens the REAL website in a phone-sized Chromium, smooth-scrolls it, and shows a moving
'finger' pointer, exactly like the faceless 'screen pointing' style of top tech creators."""
import asyncio
import shutil
from pathlib import Path

from playwright.async_api import async_playwright

FINGER_JS = """
(() => {
  const d = document.createElement('div');
  d.id = '__finger';
  Object.assign(d.style, {position:'fixed', width:'54px', height:'54px', borderRadius:'50%',
    background:'rgba(255,214,10,0.55)', border:'4px solid #fff', boxShadow:'0 0 25px rgba(255,214,10,.9)',
    zIndex: 2147483647, pointerEvents:'none', left:'50%', top:'60%', transition:'all .6s ease'});
  document.body.appendChild(d);
  window.__move = (x, y) => { d.style.left = x + 'px'; d.style.top = y + 'px'; };
  window.__tap = () => { d.animate([{transform:'scale(1)'},{transform:'scale(.7)'},{transform:'scale(1)'}], {duration:350}); };
})();
"""


async def _record(url: str, out_dir: Path, seconds: float, highlight: list[str] | None):
    out_dir.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 432, "height": 768}, device_scale_factor=2.5,
                                        is_mobile=True, has_touch=True, color_scheme="dark",
                                        record_video_dir=str(out_dir),
                                        record_video_size={"width": 1080, "height": 1920})
        page = await ctx.new_page()
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(800)
        await page.evaluate(FINGER_JS)
        steps = max(4, int(seconds / 1.6))
        height = await page.evaluate("document.body.scrollHeight")
        for i in range(steps):
            # point at a highlighted text if provided, otherwise wander
            if highlight and i < len(highlight):
                box = await page.evaluate(f"""(() => {{
                    const t = {highlight[i]!r}.toLowerCase();
                    const el = [...document.querySelectorAll('h1,h2,h3,p,li,a,span,strong')]
                        .find(e => e.innerText && e.innerText.toLowerCase().includes(t));
                    if (!el) return null;
                    el.scrollIntoView({{behavior:'smooth', block:'center'}});
                    el.style.outline = '4px solid #FFD60A'; el.style.borderRadius='8px';
                    const r = el.getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2];
                }})()""")
                await page.wait_for_timeout(700)
                if box:
                    await page.evaluate(f"window.__move({box[0]}, {box[1]}); window.__tap();")
            else:
                y = min(height, (i + 1) * height / steps)
                await page.evaluate(f"window.scrollTo({{top:{y}, behavior:'smooth'}})")
                await page.evaluate(f"window.__move({120 + (i * 97) % 200}, {300 + (i * 131) % 300})")
            await page.wait_for_timeout(1600)
        vid = page.video
        await ctx.close()
        await browser.close()
        src = Path(await vid.path())
    dst = out_dir / "screen.webm"
    shutil.move(src, dst)
    return dst


def record(url: str, out_dir: Path, seconds: float = 20, highlight: list[str] | None = None) -> Path:
    return asyncio.run(_record(url, Path(out_dir), seconds, highlight))


async def _shots(url, out_dir: Path, highlights):
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        ctx = await browser.new_context(viewport={"width": 432, "height": 768}, device_scale_factor=2.5,
                                        is_mobile=True, has_touch=True)
        page = await ctx.new_page()
        await page.goto(url, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(1500)
        await page.evaluate(FINGER_JS)
        top = out_dir / "shot_00.png"
        await page.screenshot(path=str(top))
        paths.append((top, None))
        for i, h in enumerate(highlights or [], 1):
            pt = await page.evaluate(f"""(() => {{
                document.querySelectorAll('[data-hl]').forEach(e => {{e.style.outline=''; e.removeAttribute('data-hl');}});
                const t = {h!r}.toLowerCase();
                const els = [...document.querySelectorAll('h1,h2,h3,h4,p,li,a,span,strong,div')]
                    .filter(e => e.innerText && e.innerText.toLowerCase().includes(t) && e.innerText.length < 300);
                const el = els[els.length - 1] || els[0];
                if (!el) return null;
                el.scrollIntoView({{block:'center'}});
                el.setAttribute('data-hl','1');
                el.style.outline = '5px solid #FFD60A'; el.style.outlineOffset = '4px'; el.style.borderRadius = '6px';
                const r = el.getBoundingClientRect();
                window.__move(r.left + Math.min(r.width - 20, 60), r.top + r.height/2);
                return [ (r.left + r.width/2) / innerWidth, (r.top + r.height/2) / innerHeight ];
            }})()""")
            await page.wait_for_timeout(900)
            path = out_dir / f"shot_{i:02d}.png"
            await page.screenshot(path=str(path))
            paths.append((path, pt))
        await ctx.close()
        await browser.close()
    return paths


def shots(url: str, out_dir: Path, highlights: list[str]):
    """Crisp 1080x1920 screenshots of the real page; each highlight text gets outlined + finger.
    Returns [(png_path, (fx, fy) focus point 0..1 or None)]."""
    return asyncio.run(_shots(url, Path(out_dir), highlights))
