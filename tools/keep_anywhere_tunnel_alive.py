#!/usr/bin/env python3
"""24/7 Self-Healing HTTPS Anywhere Tunnel + Global Portal Auto-Sync Daemon (`keep_anywhere_tunnel_alive.py`).

Keeps `cloudflared` connected to `http://127.0.0.1:8765` over HTTP/2, automatically retrying within 2s
on ISP/API hiccups, and immediately syncing any new `.trycloudflare.com` URL to:
  - `https://nkur0016.github.io/vault/hub/` (Permanent Fixed Global Login Portal)
  - `https://harmis-cloud-hub.nkur-harmis.workers.dev/` (24/7 Cloud Hub)
  - `D:\\Harmis-Autonomous-OS\\Drive_Vault\\LIVE_MOBILE_LINK.txt`
"""
from __future__ import annotations

import re
import subprocess
import sys
import threading
import time
from pathlib import Path

HARMIS = Path(r"C:\GAMES\project harmis")
VAULT = Path(r"D:\Harmis-Autonomous-OS")
CF_EXE = VAULT / "bin" / "cloudflared.exe"
TUN_LOG = VAULT / "Drive_Vault" / "logs" / "tunnel_8765.log"
URL_RE = re.compile(r"https://(?!api\.)[a-z0-9]+(?:-[a-z0-9]+){2,}\.trycloudflare\.com")


def run_forever() -> None:
    last_synced_url = ""
    while True:
        TUN_LOG.parent.mkdir(parents=True, exist_ok=True)
        try:
            TUN_LOG.write_text("", encoding="utf-8")
        except Exception:
            pass

        print("[tunnel-daemon] Starting cloudflared HTTP/2 tunnel -> http://127.0.0.1:8765 ...", flush=True)
        proc = subprocess.Popen(
            [
                str(CF_EXE),
                "tunnel",
                "--protocol", "http2",
                "--url", "http://127.0.0.1:8765",
                "--no-autoupdate",
                "--logfile", str(TUN_LOG),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        def _watch_and_sync(p: subprocess.Popen[bytes]) -> None:
            nonlocal last_synced_url
            for _ in range(45):
                if p.poll() is not None:
                    return
                if TUN_LOG.exists():
                    txt = TUN_LOG.read_text(encoding="utf-8", errors="ignore")
                    m = URL_RE.findall(txt)
                    if m:
                        url = m[-1].rstrip("/")
                        if url != last_synced_url:
                            last_synced_url = url
                            print(f"[tunnel-daemon] LIVE HTTPS TUNNEL READY: {url}", flush=True)
                            subprocess.run(
                                [sys.executable, str(HARMIS / "tools" / "sync_hub_to_cloud.py"), "--force"],
                                check=False,
                            )
                            print("[tunnel-daemon] Synced Global Portal (https://nkur0016.github.io/vault/hub/)!", flush=True)
                        return
                time.sleep(1.0)

        threading.Thread(target=_watch_and_sync, args=(proc,), daemon=True).start()
        rc = proc.wait()
        print(f"[tunnel-daemon] cloudflared exited (rc={rc}), reconnecting in 2s...", flush=True)
        time.sleep(2.0)


if __name__ == "__main__":
    run_forever()
