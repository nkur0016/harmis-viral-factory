import html
import re
import sys

import requests

url = sys.argv[1]
r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
print(r.status_code, r.url)
t = re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", "", r.text)
t = html.unescape(re.sub(r"<[^>]+>", "\n", t))
t = re.sub(r"\n\s*\n+", "\n", t)
print(t[:8000])
links = sorted(set(re.findall(r'href="(https?://[^"]+)"', r.text)))
print("\n".join(links[:60]))
