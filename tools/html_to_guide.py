"""Render an HTML guide into a PDF (lead magnet for DMs) + a tall PNG (for the phone-scroll scene)."""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

html = Path(sys.argv[1]).resolve()
out_pdf = html.with_suffix(".pdf")
out_png = html.with_suffix(".png")
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 720, "height": 1280}, device_scale_factor=2)
    pg.goto(html.as_uri())
    pg.pdf(path=str(out_pdf), width="720px", print_background=True)
    pg.screenshot(path=str(out_png), full_page=True)
    b.close()
print(out_pdf, out_png)
