"""Unit tests for the unified YouTube + Instagram dashboard in master_youtube_hub.py."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import master_youtube_hub as hub


class MasterYoutubeHubTests(unittest.TestCase):
    def test_get_ig_slot_status_defaults_and_connected_without_token_leak(self) -> None:
        empty_env: dict[str, str] = {}
        st_us1 = hub._get_ig_slot_status("us1", fresh_env=empty_env)
        self.assertFalse(st_us1["connected"])
        self.assertEqual(st_us1["handle"], "ancienthumanlab")
        self.assertEqual(st_us1["keyword"], "BODY")
        self.assertEqual(st_us1["email_alias"], "nkur0012+us1@gmail.com")
        self.assertNotIn("token", st_us1)
        self.assertNotIn("access_token", st_us1)

        per_slot_env = {
            "IG_USER_ID_IN3": "178414000003",
            "IG_ACCESS_TOKEN_IN3": "IG_SECRET_SHOULD_NOT_LEAK",
            "IG_HANDLE_IN3": "@paisablueprintin",
        }
        st_in3 = hub._get_ig_slot_status("in3", fresh_env=per_slot_env)
        self.assertTrue(st_in3["connected"])
        self.assertEqual(st_in3["user_id"], "178414000003")
        self.assertEqual(st_in3["handle"], "paisablueprintin")
        self.assertEqual(st_in3["source"], "env")
        self.assertNotIn("token", st_in3)
        self.assertNotIn("access_token", st_in3)

        legacy_in1_env = {
            "IG_USER_ID": "178414000001",
            "IG_ACCESS_TOKEN": "IG_PRIMARY_SECRET_SHOULD_NOT_LEAK",
        }
        st_in1 = hub._get_ig_slot_status("in1", fresh_env=legacy_in1_env)
        self.assertTrue(st_in1["connected"])
        self.assertEqual(st_in1["user_id"], "178414000001")
        self.assertEqual(st_in1["handle"], "neuralvortex_ai")
        self.assertNotIn("token", st_in1)
        self.assertNotIn("access_token", st_in1)

    def test_render_dashboard_html_unified_yt_ig_and_locked_email(self) -> None:
        html_out = hub.render_dashboard_html(msg="sync_started")

        self.assertIn("All (YT + IG)", html_out)
        self.assertIn("YouTube Only", html_out)
        self.assertIn("Instagram Only", html_out)
        self.assertIn("BASE_PREFIX", html_out)
        self.assertIn("/cloud-bot-status", html_out)
        self.assertNotIn('http-equiv="refresh"', html_out.lower())

        # Both YT and IG panes appear for all 5 flagship slots
        self.assertEqual(html_out.count('class="pane-box yt-pane"'), 5)
        self.assertEqual(html_out.count('class="ig-pane-box ig-pane"'), 5)

        for sid in ("in1", "livecut", "in3", "us1", "in2"):
            self.assertIn(f'name="ig_slot" value="{sid}"', html_out)
            self.assertIn(f"nkur0012+{sid}@gmail.com", html_out)

        for hdl in ("neuralvortex_ai", "livecutverdict", "paisablueprintin", "ancienthumanlab", "cybershieldin"):
            self.assertIn(hdl, html_out)

        for kw in ("AI", "CLIP", "CASE", "BODY", "SAFE"):
            self.assertIn(f"<code>{kw}</code>", html_out)

        self.assertIn("nkur0012@gmail.com", html_out)
        self.assertNotIn("igwpsnusa", html_out.lower())
        self.assertNotIn("hgwpsnus", html_out.lower())
        self.assertIn("https://neuralvortex-ig-bot.nkur-harmis.workers.dev/", html_out)
        self.assertIn("flash-notice", html_out)

    def test_write_status_snapshot_includes_safe_ig_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_status = Path(tmp) / "status.json"
            orig_status = hub.STATUS_PATH
            try:
                hub.STATUS_PATH = tmp_status
                hub.write_status_snapshot()
                snap = json.loads(tmp_status.read_text(encoding="utf-8"))
                self.assertEqual(snap["ig_active_total"], 5)
                self.assertEqual(snap["ig_email_locked"], "nkur0012@gmail.com")
                for sid in ("in1", "livecut", "in3", "us1", "in2"):
                    slot_doc = snap["slots"][sid]
                    self.assertIn("ig_connected", slot_doc)
                    self.assertIn("ig_handle", slot_doc)
                    self.assertIn("ig_keyword", slot_doc)
                    self.assertIn("ig_email_alias", slot_doc)
                    self.assertNotIn("token", slot_doc)
                    self.assertNotIn("access_token", slot_doc)
            finally:
                hub.STATUS_PATH = orig_status

    def test_run_upload_wave_does_not_mark_daily_run_on_oauth_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            tmp_daily = tmp_dir / "daily_auto_runs.json"
            tmp_status = tmp_dir / "status.json"
            orig_daily = hub.DAILY_RUNS_PATH
            orig_status = hub.STATUS_PATH
            orig_get_yt = hub.get_yt_service_for_slot
            orig_load_receipts = hub.load_receipts

            def _raise_oauth(_slot_id: str):
                raise RuntimeError("invalid_grant")

            try:
                hub.DAILY_RUNS_PATH = tmp_daily
                hub.STATUS_PATH = tmp_status
                hub.get_yt_service_for_slot = _raise_oauth
                hub.load_receipts = lambda: {"uploads": {}}
                res = hub.run_upload_wave("in1", limit=1)
                self.assertEqual(res, [])
                self.assertEqual(hub.ACTIVE_JOBS.get("in1"), "idle")
                if tmp_daily.exists():
                    daily_doc = json.loads(tmp_daily.read_text(encoding="utf-8"))
                    today_slots = [s for lst in daily_doc.values() for s in lst]
                    self.assertNotIn("in1", today_slots)
            finally:
                hub.DAILY_RUNS_PATH = orig_daily
                hub.STATUS_PATH = orig_status
                hub.get_yt_service_for_slot = orig_get_yt
                hub.load_receipts = orig_load_receipts


if __name__ == "__main__":
    unittest.main()
