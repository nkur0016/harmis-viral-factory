"""Unified Live Mobile PWA Command OS & Antigravity Remote Reply Gateway (Port 8788).

Serves an installable Mobile Progressive Web App (with Web Share Target for ChatGPT / YouTube / Instagram)
that lets the user access, monitor, reply to, and trigger EVERY automation running in Antigravity from mobile:
  1. All active Antigravity chats (`brain/`) live status + Direct Mobile Reply / Instruction execution
  2. Natural-language Hindi/Hinglish/English Agent Command Bar ("ek video post karo...", viral link, etc.)
  3. ChatGPT Shared Link / Export / Note Context Pull Vault
  4. Auto-Comment & Video-Specific Auto-DM Status & 1-Tap Trigger
  5. 15-Videos/Channel & 10-Channel Network + Viral Dual Reverse-Engineering
  6. Flipkart SEO Multi-Listings CSV Download + Sourcing Radar
  7. Daily Closing Statement & Drive Vault Sync
"""
from __future__ import annotations

import datetime as dt
import glob
import hashlib
import hmac
import http.cookies
import http.server
import json
import os
import secrets
import socketserver
import urllib.parse
from pathlib import Path
from typing import Any

from .chatgpt_context_bridge import (
    classify_and_route_instruction,
    ingest_external_context,
    list_recent_contexts,
)
from .config import DRIVE_VAULT_DIR, OUTPUT_DIR, ROOT
from .ecom_engine import ECOM_VAULT

GATEWAY_PORT = int(os.getenv("HARMIS_MOBILE_PORT", "8788"))
ACCESS_FILE = DRIVE_VAULT_DIR / "mobile_access.json"
BRAIN_DIR = Path(os.path.expanduser("~")) / ".gemini" / "antigravity" / "brain"


def get_or_create_access_key() -> str:
    env_k = (os.getenv("HARMIS_MOBILE_KEY") or "").strip()
    if env_k:
        return env_k
    ACCESS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if ACCESS_FILE.exists():
        try:
            k = json.loads(ACCESS_FILE.read_text(encoding="utf-8")).get("key", "")
            if k:
                return str(k)
        except Exception:
            pass
    new_k = secrets.token_urlsafe(18)
    ACCESS_FILE.write_text(json.dumps({"key": new_k}, indent=2), encoding="utf-8")
    return new_k


ACCESS_KEY = get_or_create_access_key()


def scan_antigravity_chats(limit: int = 8) -> list[dict[str, Any]]:
    """Read live status & latest messages from Antigravity brain conversations (safe read-only)."""
    if not BRAIN_DIR.exists():
        return []
    dirs = sorted(
        [d for d in BRAIN_DIR.iterdir() if d.is_dir() and d.name != "tempmediaStorage"],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    out: list[dict[str, Any]] = []
    for d in dirs[: 20]:
        tf = d / ".system_generated" / "logs" / "transcript.jsonl"
        if not tf.exists():
            continue
        last_user = ""
        last_agent = ""
        step_count = 0
        try:
            sz = tf.stat().st_size
            with open(tf, "rb") as fb:
                if sz > 49152:
                    fb.seek(sz - 49152)
                    fb.readline()
                tail_text = fb.read().decode("utf-8", errors="ignore")
            lines = tail_text.splitlines()
            step_count = len(lines)
            for ln in reversed(lines[-30:]):
                obj = json.loads(ln)
                tp = obj.get("type")
                cnt = (obj.get("content") or "").strip()
                if tp == "PLANNER_RESPONSE" and cnt and not last_agent:
                    last_agent = cnt[:260]
                elif tp == "USER_INPUT" and cnt and not last_user:
                    # Strip XML tags cleanly
                    import re
                    m = re.search(r"<USER_REQUEST>(.*?)</USER_REQUEST>", cnt, re.S)
                    last_user = (m.group(1) if m else cnt).strip()[:200]
                if last_user and last_agent:
                    break
        except Exception:
            continue
        if not last_user and not last_agent:
            continue
        mtime_iso = dt.datetime.fromtimestamp(tf.stat().st_mtime, tz=dt.timezone.utc).isoformat()
        out.append({
            "id": d.name[:8],
            "full_id": d.name,
            "steps": step_count,
            "updated_at": mtime_iso,
            "last_user": last_user,
            "last_agent": last_agent,
        })
        if len(out) >= limit:
            break
    return out


def build_live_overview() -> dict[str, Any]:
    from .config import SECRETS_DIR
    from .video_detail_resolver import CATALOG_SITE_PATH

    yt_linked = len(list(SECRETS_DIR.glob("yt_*.json"))) if SECRETS_DIR.exists() else 0
    ig_linked = len(list(SECRETS_DIR.glob("ig_*.json"))) if SECRETS_DIR.exists() else 0

    inv_path = DRIVE_VAULT_DIR / "YouTube_10_Channels" / "MASTER_VIDEO_INVENTORY.json"
    mp4_count = 0
    if inv_path.exists():
        try:
            mp4_count = json.loads(inv_path.read_text(encoding="utf-8")).get("total_ready_videos", 0)
        except Exception:
            pass
    if not mp4_count:
        mp4_count = len(glob.glob(str(OUTPUT_DIR / "*" / "video.mp4"))) + len(glob.glob(r"D:\stream-clip-factory\UPLOAD_READY\*.mp4"))

    cat_count = 0
    if CATALOG_SITE_PATH.exists():
        try:
            cat_count = json.loads(CATALOG_SITE_PATH.read_text(encoding="utf-8")).get("count", 0)
        except Exception:
            pass

    closing_md = ""
    closing_latest = DRIVE_VAULT_DIR / "Daily_Closing_Statements" / "LATEST_CLOSING_STATEMENT.md"
    if closing_latest.exists():
        closing_md = closing_latest.read_text(encoding="utf-8", errors="ignore")[:3000]

    ecom_listings = []
    ecom_json = ECOM_VAULT / "flipkart_perfect_multi_listings.json"
    if ecom_json.exists():
        try:
            ecom_listings = json.loads(ecom_json.read_text(encoding="utf-8"))
        except Exception:
            pass

    return {
        "ok": True,
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "metrics": {
            "ready_videos_total": mp4_count,
            "video_detail_packs": cat_count,
            "yt_channels_linked": f"{yt_linked}/10",
            "ig_accounts_linked": f"{ig_linked}/10",
            "flipkart_multi_listings": len(ecom_listings),
        },
        "chats": scan_antigravity_chats(limit=7),
        "contexts": list_recent_contexts(limit=8),
        "ecom": [
            {
                "sku": x["sku_id"],
                "title": x["seo_title"],
                "price": x["recommended_price"],
                "profit": x["unit_economics"]["net_profit_per_order"],
                "roi": x["unit_economics"]["roi_pct"],
            }
            for x in ecom_listings
        ],
        "closing_preview": closing_md,
    }


MOBILE_APP_HTML = """<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<meta name="theme-color" content="#070a1c">
<link rel="manifest" href="/manifest.webmanifest">
<title>Harmis Autonomous Command OS</title>
<style>
  :root{--bg:#060919;--card:#101638;--bdr:#26306a;--em:#10b981;--cy:#22d3ee;--gd:#fbbf24;--txt:#eef2ff;--mut:#94a3b8}
  *{box-sizing:border-box}
  body{margin:0;font-family:system-ui,-apple-system,Segoe UI,sans-serif;background:radial-gradient(900px 450px at 50% -10%,#1e1b4b,var(--bg));color:var(--txt);min-height:100vh;padding-bottom:76px}
  .wrap{max-width:740px;margin:auto;padding:16px}
  header{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
  h1{margin:0;font-size:19px}
  .badge{font-size:11px;font-weight:800;padding:5px 10px;border-radius:999px;background:#052e23;color:var(--em);border:1px solid #065f46}
  .kpis{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-bottom:14px}
  .kpi{background:var(--card);border:1px solid var(--bdr);border-radius:14px;padding:10px;text-align:center}
  .kpi b{display:block;font-size:18px;color:var(--cy)}
  .kpi span{font-size:11px;color:var(--mut)}
  .card{background:var(--card);border:1px solid var(--bdr);border-radius:16px;padding:14px;margin-bottom:12px}
  .card h2{margin:0 0 10px;font-size:15px}
  textarea,input{width:100%;padding:11px;border-radius:11px;border:1px solid var(--bdr);background:#090d26;color:#fff;font-size:14px;margin-bottom:8px}
  .btns{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
  button{padding:11px 10px;border-radius:11px;border:1px solid var(--bdr);background:#172052;color:#fff;font-weight:700;font-size:13px;cursor:pointer}
  button.pri{background:linear-gradient(90deg,var(--em),var(--cy));color:#03120d;border:0}
  button.gld{background:linear-gradient(90deg,var(--gd),#f97316);color:#111;border:0}
  .item{padding:10px 0;border-bottom:1px solid #1d2554;font-size:13px}
  .item:last-child{border-bottom:0}
  .mut{color:var(--mut);font-size:12px}
  #toast{display:none;padding:11px;border-radius:12px;margin-bottom:12px;font-size:13px;font-weight:700}
  #toast.ok{display:block;background:#052e23;border:1px solid var(--em);color:#a7f3d0}
  pre{white-space:pre-wrap;font-size:12px;background:#080c22;padding:10px;border-radius:10px;border:1px solid var(--bdr);max-height:260px;overflow:auto}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>⚡ Harmis Autonomous OS</h1>
      <div class="mut">Antigravity Mobile Access · Reply · ChatGPT Pull · 15x10 Factory</div>
    </div>
    <span class="badge">LIVE CONNECTED</span>
  </header>

  <div id="toast"></div>

  <div class="kpis" id="kpis">
    <div class="kpi"><b id="k_vid">--</b><span>Ready Videos</span></div>
    <div class="kpi"><b id="k_cat">--</b><span>Auto-DM Guides</span></div>
    <div class="kpi"><b id="k_fk">--</b><span>Flipkart SKUs</span></div>
  </div>

  <div class="card">
    <h2>🎙️ Direct Hindi/English Agent Command (100% Auto-Execute)</h2>
    <textarea id="cmdBox" rows="2" placeholder="Bol kar ya likh kar bhejein: e.g. 'in1 pe AI website video post karo', paste viral YouTube URL, ya paste ChatGPT share link..."></textarea>
    <button class="pri" style="width:100%;margin-bottom:10px" onclick="sendCommand()">🚀 Execute Immediately</button>
    <div class="btns">
      <button class="gld" onclick="quickCmd('15 video wave run karo all channels')">🔥 15x10 Ch Wave</button>
      <button onclick="quickCmd('sabhi comments aur auto dm reply karo')">💬 Auto-Comment + DM</button>
      <button onclick="quickCmd('viral video reverse engineer karke hindi english banao')">🧬 Viral Reverse (HI+EN)</button>
      <button onclick="quickCmd('flipkart speaker aur brush listing update karo')">🛒 Flipkart Optimizer</button>
      <button onclick="quickCmd('aaj ka closing statement bhejo')">📋 Closing Statement</button>
      <button onclick="window.open('/download/flipkart.csv','_blank')">📥 Flipkart SEO CSV</button>
    </div>
  </div>

  <div class="card">
    <h2>🧠 ChatGPT / Universal Context Pull</h2>
    <input id="cgUrl" placeholder="Paste https://chatgpt.com/share/... link or any AI note">
    <button style="width:100%" onclick="pullChatGpt()">🔗 Pull into Harmis Vault & Extract Actions</button>
    <div id="ctxList" class="mut" style="margin-top:8px">Loading synced contexts...</div>
  </div>

  <div class="card">
    <h2>💬 Active Antigravity Chats (Live Status & Reply)</h2>
    <div id="chatList" class="mut">Loading active Antigravity chats...</div>
  </div>

  <div class="card">
    <h2>🛒 Flipkart Anti-Latch-On Multi-Listings Ready</h2>
    <div id="ecomList" class="mut">Loading Flipkart SKUs...</div>
  </div>

  <div class="card">
    <h2>📋 Latest Daily Closing Statement</h2>
    <pre id="closingBox">Loading closing statement...</pre>
  </div>
</div>

<script>
if('serviceWorker' in navigator){navigator.serviceWorker.register('/sw.js').catch(()=>{});}
const showToast=(m)=>{const t=document.getElementById('toast');t.textContent=m;t.className='ok';};
async function sendCommand(chatRef=''){
  const txt=document.getElementById('cmdBox').value.trim();
  if(!txt)return;
  showToast('⏳ Executing: '+txt);
  const r=await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:txt,chat_ref:chatRef})});
  const d=await r.json();
  showToast('✅ Dispatched ('+(d.parsed?.intent||'queued')+') — Telegram notification on completion!');
  document.getElementById('cmdBox').value='';
  setTimeout(refreshAll,1500);
}
function quickCmd(t){document.getElementById('cmdBox').value=t;sendCommand();}
async function replyChat(cid){
  const msg=prompt('Reply / Instruction for Antigravity Chat #'+cid+':');
  if(!msg)return;
  document.getElementById('cmdBox').value=msg;
  await sendCommand(cid);
}
async function pullChatGpt(){
  const v=document.getElementById('cgUrl').value.trim();
  if(!v)return;
  showToast('⏳ Pulling ChatGPT context...');
  const isUrl=v.startsWith('http');
  await fetch('/api/context',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url:isUrl?v:'',text:isUrl?'':v,auto_execute:true})});
  document.getElementById('cgUrl').value='';
  showToast('✅ Pulled into Drive Vault & queued!');
  refreshAll();
}
async function refreshAll(){
  try{
    const r=await fetch('/api/overview');
    const d=await r.json();
    if(!d.ok)return;
    document.getElementById('k_vid').textContent=d.metrics.ready_videos_total;
    document.getElementById('k_cat').textContent=d.metrics.video_detail_packs;
    document.getElementById('k_fk').textContent=d.metrics.flipkart_multi_listings;
    document.getElementById('chatList').innerHTML=(d.chats||[]).map(c=>
      '<div class="item"><div><b>Chat #'+c.id+'</b> <span class="mut">('+c.steps+' steps)</span> <button style="float:right;padding:4px 8px;font-size:11px" onclick="replyChat(\\''+c.full_id+'\\')">Reply ↩</button></div>'+
      '<div class="mut" style="margin-top:4px"><b>You:</b> '+(c.last_user||'').replace(/</g,'&lt;')+'</div>'+
      '<div style="margin-top:3px">'+(c.last_agent||'').slice(0,180).replace(/</g,'&lt;')+'</div></div>'
    ).join('')||'No active chats.';
    document.getElementById('ctxList').innerHTML=(d.contexts||[]).slice(0,4).map(x=>
      '<div class="item"><b>'+x.title.replace(/</g,'&lt;')+'</b><div class="mut">'+(x.summary||'').slice(0,140).replace(/</g,'&lt;')+'</div></div>'
    ).join('')||'Share any ChatGPT conversation or link from your phone to sync here.';
    document.getElementById('ecomList').innerHTML=(d.ecom||[]).map(e=>
      '<div class="item"><b>'+e.sku+'</b> — ₹'+e.price+' <span style="color:#10b981">(Net Profit: ₹'+e.profit+' | ROI '+e.roi+'%)</span><div class="mut">'+e.title+'</div></div>'
    ).join('');
    document.getElementById('closingBox').textContent=d.closing_preview||'Run Closing Statement to generate report.';
  }catch(e){}
}
refreshAll();
setInterval(refreshAll,15000);
</script>
</body>
</html>"""


class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


class GatewayHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _is_authed(self) -> bool:
        parsed = urllib.parse.urlparse(self.path)
        qs = urllib.parse.parse_qs(parsed.query)
        provided = (qs.get("key") or [""])[0] or self.headers.get("X-Harmis-Key", "")
        if not provided and self.headers.get("Cookie"):
            c = http.cookies.SimpleCookie()
            c.load(self.headers["Cookie"])
            if "harmis_mkey" in c:
                provided = c["harmis_mkey"].value
        if not provided:
            return False
        return hmac.compare_digest(
            hashlib.sha256(provided.encode()).digest(),
            hashlib.sha256(ACCESS_KEY.encode()).digest(),
        )

    def _send_json(self, obj: Any, status: int = 200) -> None:
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/health":
            return self._send_json({"ok": True, "service": "Harmis Mobile Gateway", "port": GATEWAY_PORT})

        if path == "/manifest.webmanifest":
            return self._send_json({
                "name": "Harmis Autonomous Command OS",
                "short_name": "Harmis OS",
                "start_url": "/",
                "display": "standalone",
                "background_color": "#060919",
                "theme_color": "#10b981",
                "share_target": {
                    "action": "/share",
                    "method": "GET",
                    "params": {"title": "title", "text": "text", "url": "url"},
                },
            })

        if path == "/sw.js":
            raw = b"self.addEventListener('fetch', () => {});"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/openapi.json":
            return self._send_json({
                "openapi": "3.1.0",
                "info": {"title": "Harmis ChatGPT Sync & Command API", "version": "1.0.0"},
                "paths": {
                    "/api/context": {
                        "post": {
                            "operationId": "pushChatGptContext",
                            "summary": "Push ChatGPT conversation insights or commands straight to Harmis OS",
                        }
                    }
                },
            })

        if not self._is_authed():
            login = (
                "<!doctype html><html><head><meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>Unlock Harmis OS</title></head><body style='background:#060919;color:#fff;font-family:sans-serif;"
                "display:grid;place-items:center;min-height:100vh'><form method='GET' action='/' style='background:#101638;"
                "padding:24px;border-radius:16px;max-width:340px;width:90%'><h3>🔐 Unlock Harmis Mobile OS</h3>"
                "<input name='key' type='password' placeholder='Access Key' style='width:100%;padding:10px;margin:10px 0;"
                "border-radius:8px;border:1px solid #334'><button style='width:100%;padding:11px;background:#10b981;border:0;"
                "border-radius:8px;font-weight:700'>Unlock</button></form></body></html>"
            ).encode("utf-8")
            self.send_response(401)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(login)))
            self.end_headers()
            self.wfile.write(login)
            return

        if path == "/share":
            qs = urllib.parse.parse_qs(parsed.query)
            ingest_external_context(
                title=(qs.get("title") or [""])[0],
                text=(qs.get("text") or [""])[0],
                url=(qs.get("url") or [""])[0],
                source="pwa_share_target",
                auto_execute=True,
            )
            self.send_response(302)
            self.send_header("Location", "/")
            self.end_headers()
            return

        if path == "/api/overview":
            return self._send_json(build_live_overview())

        if path == "/download/flipkart.csv":
            csv_f = ECOM_VAULT / "flipkart_perfect_multi_listings.csv"
            if not csv_f.exists():
                from .ecom_engine import generate_multi_listing_catalog
                generate_multi_listing_catalog()
            raw = csv_f.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="flipkart_perfect_multi_listings.csv"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/":
            qs = urllib.parse.parse_qs(parsed.query)
            raw = MOBILE_APP_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            if qs.get("key"):
                self.send_header(
                    "Set-Cookie",
                    f"harmis_mkey={urllib.parse.quote(qs['key'][0])}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000",
                )
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        self._send_json({"ok": False, "error": "not_found"}, status=404)

    def do_POST(self) -> None:
        if not self._is_authed():
            return self._send_json({"ok": False, "error": "unauthorized"}, status=401)
        length = int(self.headers.get("Content-Length") or "0")
        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}") if length else {}
        path = urllib.parse.urlparse(self.path).path

        if path == "/api/command":
            txt = str(body.get("text") or "").strip()
            cref = str(body.get("chat_ref") or "").strip()
            parsed = classify_and_route_instruction(txt, execute_async=True, chat_ref=cref)
            return self._send_json({"ok": True, "parsed": parsed})

        if path == "/api/context":
            rec = ingest_external_context(
                text=str(body.get("text") or ""),
                url=str(body.get("url") or ""),
                title=str(body.get("title") or ""),
                source="mobile_api",
                auto_execute=bool(body.get("auto_execute", True)),
            )
            return self._send_json({"ok": True, "record": rec})

        self._send_json({"ok": False, "error": "not_found"}, status=404)


def run_server() -> None:
    srv = ThreadedHTTPServer(("127.0.0.1", GATEWAY_PORT), GatewayHandler)
    print(f"[MobileGateway] Live on http://127.0.0.1:{GATEWAY_PORT}/?key={ACCESS_KEY}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    run_server()
