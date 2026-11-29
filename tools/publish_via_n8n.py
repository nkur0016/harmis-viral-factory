#!/usr/bin/env python3
"""Prepare, import, and execute the Harmis YouTube batch uploader workflow in local n8n."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, is_dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from harmis.network.channels import CHANNEL_SPECS  # noqa: E402

MANIFEST_PATH = ROOT / "output" / "network" / "day1_first3_manifest.json"
QUEUE_PATH = ROOT / "output" / "network" / "n8n_upload_queue.json"
RESULTS_PATH = ROOT / "output" / "network" / "n8n_upload_results.json"
WORKFLOW_PATH = ROOT / "tools" / "n8n_workflows" / "harmis_youtube_uploader.json"
WORKFLOW_ID = "harmisUploadYt01"
WORKFLOW_NAME = "Harmis YouTube Batch Uploader"

DEFAULT_CRED_ID = "5RsrbTlJAoo85A6B"
DEFAULT_CRED_NAME = "YouTube account"


def configure_stdio() -> None:
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def normalize_kind_token(token: str) -> str:
    raw = token.strip().lower()
    if raw == "long":
        return "long_form_16x9"
    if raw.startswith("s") and raw[1:].isdigit():
        return f"short_{int(raw[1:])}"
    return raw


def sanitize_youtube_text(text: str) -> str:
    cleaned = str(text or "").replace("->", "\u2192")
    cleaned = cleaned.replace("<", "(").replace(">", ")")
    return cleaned.strip()


def truncate_title(title: str, max_len: int = 100) -> str:
    if len(title) <= max_len:
        return title
    cut = title[: max_len - 1].rsplit(" ", 1)[0].strip()
    if len(cut) < 20:
        cut = title[: max_len - 1].strip()
    return f"{cut}\u2026"


def format_tags_csv(tags: list[str] | None, max_chars: int = 450) -> str:
    seen: set[str] = set()
    kept: list[str] = []
    total_len = 0
    for raw in tags or []:
        tag = str(raw).replace(",", " ").strip()
        if not tag:
            continue
        key = tag.lower()
        if key in seen:
            continue
        added = len(tag) + (1 if kept else 0)
        if total_len + added > max_chars:
            break
        seen.add(key)
        kept.append(tag)
        total_len += added
    return ",".join(kept)


def get_spec_lookup() -> dict[str, dict[str, Any]]:
    lookup: dict[str, dict[str, Any]] = {}
    for spec in CHANNEL_SPECS:
        data = asdict(spec) if is_dataclass(spec) else dict(spec)
        alias = str(data.get("alias", "")).lower()
        cid = str(data.get("id", "")).lower()
        if alias:
            lookup[alias] = data
        if cid:
            lookup[cid] = data
    return lookup


def has_uploaded_receipt(entry_dir: Path) -> bool:
    receipt_path = entry_dir / "upload_receipt.json"
    if not receipt_path.exists():
        return False
    try:
        payload = json.loads(receipt_path.read_text(encoding="utf-8"))
        return bool(str(payload.get("youtubeId") or "").strip())
    except Exception:
        return False


def resolve_channel_tz(spec: dict[str, Any]) -> Any:
    tz_name = str(spec.get("timezone") or "").strip()
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except Exception:
            pass
    offset = float(spec.get("utc_offset_hours", 0.0))
    return timezone(timedelta(hours=offset))


def compute_publish_at(spec: dict[str, Any], kind: str, used_utc_iso: set[str]) -> str:
    tz = resolve_channel_tz(spec)
    now_utc = datetime.now(timezone.utc)
    min_allowed_utc = now_utc + timedelta(minutes=15)
    local_now = now_utc.astimezone(tz)

    slots = [str(s) for s in (spec.get("publish_slots_local") or ["09:00"])]
    long_per_day = int(spec.get("long_per_day", 0) or 0)
    if kind == "long_form_16x9":
        slot_idx = 0
    elif kind.startswith("short_") and kind.split("_", 1)[1].isdigit():
        short_num = int(kind.split("_", 1)[1])
        slot_idx = (short_num - 1) if long_per_day == 0 else short_num
    else:
        slot_idx = 0

    hh_str, mm_str = slots[slot_idx % len(slots)].split(":")
    candidate_local = local_now.replace(
        hour=int(hh_str), minute=int(mm_str), second=0, microsecond=0
    )
    while candidate_local.astimezone(timezone.utc) <= min_allowed_utc:
        candidate_local += timedelta(days=1)

    candidate_utc = candidate_local.astimezone(timezone.utc)
    while candidate_utc.strftime("%Y-%m-%dT%H:%M:%SZ") in used_utc_iso:
        candidate_utc += timedelta(minutes=15)

    iso_utc = candidate_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    used_utc_iso.add(iso_utc)
    return iso_utc


def build_queue(args: argparse.Namespace) -> list[dict[str, Any]]:
    if not MANIFEST_PATH.exists():
        raise FileNotFoundError(f"Manifest not found: {MANIFEST_PATH}")

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    if not isinstance(manifest, list):
        raise ValueError(f"Expected list in manifest: {MANIFEST_PATH}")

    spec_lookup = get_spec_lookup()
    target_key = args.channel.strip().lower()
    target_spec = spec_lookup.get(target_key)
    if not target_spec:
        available = sorted({s.get("alias", "") for s in spec_lookup.values() if s.get("alias")})
        raise ValueError(f"Unknown channel '{args.channel}'. Known aliases: {', '.join(available)}")
    target_alias = str(target_spec["alias"]).lower()

    only_kinds: set[str] | None = None
    if args.only:
        only_kinds = {
            normalize_kind_token(tok) for tok in args.only.split(",") if tok.strip()
        }

    used_publish_slots: set[str] = set()
    queue: list[dict[str, Any]] = []

    for entry in manifest:
        if str(entry.get("alias", "")).lower() != target_alias:
            continue
        if entry.get("qa_passed") is not True:
            continue
        kind = str(entry.get("kind", ""))
        if only_kinds is not None and kind.lower() not in only_kinds:
            continue
        if args.rest and args.skip_first and kind == "short_1":
            continue

        entry_dir = Path(entry["dir"])
        if not args.force and has_uploaded_receipt(entry_dir):
            continue

        meta_path = entry_dir / "meta.json"
        if not meta_path.exists():
            raise FileNotFoundError(f"Missing meta.json for {entry_dir}")
        meta = json.loads(meta_path.read_text(encoding="utf-8"))

        video_candidate = Path(meta.get("video") or (entry_dir / "video.mp4"))
        if not video_candidate.exists():
            raise FileNotFoundError(f"Missing video file: {video_candidate}")

        region_code = str(meta.get("region") or target_spec.get("region") or "US").upper()
        default_lang = str(
            target_spec.get("language") or ("hi" if region_code == "IN" else "en")
        )
        category_id = str(meta.get("category_id") or target_spec.get("category_id") or "28")

        raw_title = meta.get("title") or meta.get("topic") or entry_dir.name
        title = truncate_title(sanitize_youtube_text(raw_title), max_len=100)
        description = sanitize_youtube_text(meta.get("description") or "")[:5000]
        raw_tags = meta.get("tags") or target_spec.get("keywords") or []
        tags_csv = format_tags_csv(raw_tags)

        if args.public:
            privacy_status = "public"
            publish_at = None
        else:
            privacy_status = "private"
            publish_at = compute_publish_at(target_spec, kind, used_publish_slots)

        queue.append(
            {
                "alias": target_alias,
                "kind": kind,
                "isShort": bool(meta.get("is_short", kind.startswith("short_"))),
                "channelId": str(meta.get("channel_id") or target_spec["id"]),
                "channelName": str(meta.get("channel_name") or target_spec["name"]),
                "title": title,
                "description": description,
                "tagsCsv": tags_csv,
                "regionCode": region_code,
                "defaultLanguage": default_lang,
                "categoryId": category_id,
                "privacyStatus": privacy_status,
                "publishAt": publish_at,
                "filePath": video_candidate.resolve().as_posix(),
                "receiptPath": (entry_dir.resolve() / "upload_receipt.json").as_posix(),
            }
        )

    return queue


def build_workflow(args: argparse.Namespace) -> dict[str, Any]:
    queue_posix = QUEUE_PATH.resolve().as_posix()
    results_posix = RESULTS_PATH.resolve().as_posix()

    yt_options: dict[str, Any] = {
        "description": "={{ $('Split Queue Items').item.json.description }}",
        "tags": "={{ $('Split Queue Items').item.json.tagsCsv }}",
        "defaultLanguage": "={{ $('Split Queue Items').item.json.defaultLanguage }}",
        "privacyStatus": "={{ $('Split Queue Items').item.json.privacyStatus }}",
        "selfDeclaredMadeForKids": False,
    }
    if not args.public:
        yt_options["publishAt"] = "={{ $('Split Queue Items').item.json.publishAt }}"

    split_js = "\n".join(
        [
            "const raw = $input.first().json.queue;",
            "const rows = Array.isArray(raw) ? raw : (raw && Array.isArray(raw.items) ? raw.items : []);",
            "return rows.map((row) => ({ json: row }));",
        ]
    )

    format_receipts_js = "\n".join(
        [
            "const queueItems = $('Split Queue Items').all();",
            "const uploadResults = $input.all();",
            "const nowIso = new Date().toISOString();",
            "const out = [];",
            "for (let i = 0; i < uploadResults.length; i++) {",
            "  const res = uploadResults[i].json || {};",
            "  const meta = (queueItems[i] && queueItems[i].json) ? queueItems[i].json : {};",
            "  const youtubeId = res.id || (res.body && res.body.id) || '';",
            "  const watchUrl = youtubeId ? ('https://www.youtube.com/watch?v=' + youtubeId) : '';",
            "  const shortsUrl = (youtubeId && meta.isShort) ? ('https://www.youtube.com/shorts/' + youtubeId) : watchUrl;",
            "  out.push({",
            "    json: {",
            "      alias: meta.alias || '',",
            "      kind: meta.kind || '',",
            "      channelId: meta.channelId || '',",
            "      title: meta.title || '',",
            "      privacyStatus: meta.privacyStatus || '',",
            "      publishAt: meta.publishAt || null,",
            "      videoPath: meta.filePath || '',",
            "      receiptPath: meta.receiptPath || '',",
            "      uploadId: res.uploadId || '',",
            "      youtubeId,",
            "      youtubeUrl: shortsUrl || watchUrl,",
            "      watchUrl,",
            "      uploadedAt: nowIso,",
            "      rawResponse: res,",
            "    },",
            "  });",
            "}",
            "return out;",
        ]
    )

    nodes = [
        {
            "parameters": {},
            "id": "harmis-yt-trigger-1",
            "name": "When clicking 'Test workflow'",
            "type": "n8n-nodes-base.manualTrigger",
            "typeVersion": 1,
            "position": [160, 300],
        },
        {
            "parameters": {
                "operation": "read",
                "fileSelector": queue_posix,
                "options": {"dataPropertyName": "data"},
            },
            "id": "harmis-yt-load-queue-2",
            "name": "Load Upload Queue",
            "type": "n8n-nodes-base.readWriteFile",
            "typeVersion": 1.1,
            "position": [380, 300],
        },
        {
            "parameters": {
                "operation": "fromJson",
                "binaryPropertyName": "data",
                "destinationKey": "queue",
                "options": {"encoding": "utf8", "stripBOM": True},
            },
            "id": "harmis-yt-extract-json-3",
            "name": "Extract Queue JSON",
            "type": "n8n-nodes-base.extractFromFile",
            "typeVersion": 1.1,
            "position": [600, 300],
        },
        {
            "parameters": {
                "mode": "runOnceForAllItems",
                "language": "javaScript",
                "jsCode": split_js,
            },
            "id": "harmis-yt-split-items-4",
            "name": "Split Queue Items",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [820, 300],
        },
        {
            "parameters": {
                "operation": "read",
                "fileSelector": "={{ $json.filePath }}",
                "options": {"dataPropertyName": "data", "mimeType": "video/mp4"},
            },
            "id": "harmis-yt-read-mp4-5",
            "name": "Read Video MP4",
            "type": "n8n-nodes-base.readWriteFile",
            "typeVersion": 1.1,
            "position": [1040, 300],
        },
        {
            "parameters": {
                "resource": "video",
                "operation": "upload",
                "title": "={{ $('Split Queue Items').item.json.title }}",
                "regionCode": "={{ $('Split Queue Items').item.json.regionCode }}",
                "categoryId": "={{ $('Split Queue Items').item.json.categoryId }}",
                "binaryProperty": "data",
                "options": yt_options,
            },
            "id": "harmis-yt-upload-6",
            "name": "YouTube Upload",
            "type": "n8n-nodes-base.youTube",
            "typeVersion": 1,
            "position": [1280, 300],
            "credentials": {
                "youTubeOAuth2Api": {
                    "id": args.cred_id,
                    "name": args.cred_name,
                }
            },
        },
        {
            "parameters": {
                "mode": "runOnceForAllItems",
                "language": "javaScript",
                "jsCode": format_receipts_js,
            },
            "id": "harmis-yt-format-receipts-7",
            "name": "Format Receipts",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [1520, 300],
        },
        {
            "parameters": {
                "operation": "toJson",
                "mode": "each",
                "binaryPropertyName": "data",
                "options": {
                    "format": True,
                    "encoding": "utf8",
                    "fileName": "upload_receipt.json",
                },
            },
            "id": "harmis-yt-to-receipt-json-8",
            "name": "To Receipt JSON",
            "type": "n8n-nodes-base.convertToFile",
            "typeVersion": 1.1,
            "position": [1760, 180],
        },
        {
            "parameters": {
                "operation": "write",
                "fileName": "={{ $('Format Receipts').item.json.receiptPath }}",
                "dataPropertyName": "data",
                "options": {},
            },
            "id": "harmis-yt-write-receipt-9",
            "name": "Write Folder Receipt",
            "type": "n8n-nodes-base.readWriteFile",
            "typeVersion": 1.1,
            "position": [2000, 180],
        },
        {
            "parameters": {
                "operation": "toJson",
                "mode": "once",
                "binaryPropertyName": "data",
                "options": {
                    "format": True,
                    "encoding": "utf8",
                    "fileName": "n8n_upload_results.json",
                },
            },
            "id": "harmis-yt-to-batch-json-10",
            "name": "To Batch Summary",
            "type": "n8n-nodes-base.convertToFile",
            "typeVersion": 1.1,
            "position": [1760, 420],
        },
        {
            "parameters": {
                "operation": "write",
                "fileName": results_posix,
                "dataPropertyName": "data",
                "options": {},
            },
            "id": "harmis-yt-write-batch-11",
            "name": "Write Batch Summary",
            "type": "n8n-nodes-base.readWriteFile",
            "typeVersion": 1.1,
            "position": [2000, 420],
        },
    ]

    connections = {
        "When clicking 'Test workflow'": {
            "main": [[{"node": "Load Upload Queue", "type": "main", "index": 0}]]
        },
        "Load Upload Queue": {
            "main": [[{"node": "Extract Queue JSON", "type": "main", "index": 0}]]
        },
        "Extract Queue JSON": {
            "main": [[{"node": "Split Queue Items", "type": "main", "index": 0}]]
        },
        "Split Queue Items": {
            "main": [[{"node": "Read Video MP4", "type": "main", "index": 0}]]
        },
        "Read Video MP4": {
            "main": [[{"node": "YouTube Upload", "type": "main", "index": 0}]]
        },
        "YouTube Upload": {
            "main": [[{"node": "Format Receipts", "type": "main", "index": 0}]]
        },
        "Format Receipts": {
            "main": [
                [
                    {"node": "To Receipt JSON", "type": "main", "index": 0},
                    {"node": "To Batch Summary", "type": "main", "index": 0},
                ]
            ]
        },
        "To Receipt JSON": {
            "main": [[{"node": "Write Folder Receipt", "type": "main", "index": 0}]]
        },
        "To Batch Summary": {
            "main": [[{"node": "Write Batch Summary", "type": "main", "index": 0}]]
        },
    }

    return {
        "id": WORKFLOW_ID,
        "name": WORKFLOW_NAME,
        "active": False,
        "nodes": nodes,
        "connections": connections,
        "settings": {"executionOrder": "v1"},
    }


def run_n8n_cli(cli_args: list[str]) -> subprocess.CompletedProcess[str]:
    cmd = [
        "powershell",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "tools\\n8n22.ps1",
        *cli_args,
    ]
    return subprocess.run(cmd, cwd=str(ROOT), text=True, encoding="utf-8", errors="replace")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage & publish videos via local n8n YouTube workflow")
    parser.add_argument("--channel", default="in1", help="Channel alias or ID (e.g. in1, us5, us1)")
    parser.add_argument("--cred-id", default=DEFAULT_CRED_ID, help="n8n youTubeOAuth2Api credential ID")
    parser.add_argument("--cred-name", default=DEFAULT_CRED_NAME, help="n8n credential display name")
    parser.add_argument("--only", default="", help="Comma-separated kinds/shortcuts (s1, s2, short_1, long)")
    parser.add_argument("--rest", action="store_true", help="Select remaining unuploaded items for channel")
    parser.add_argument("--skip-first", action="store_true", help="With --rest, also skip short_1")
    parser.add_argument("--public", action="store_true", help="Publish immediately as public (omit publishAt)")
    parser.add_argument("--prepare-only", action="store_true", help="Write queue + import workflow without executing")
    parser.add_argument("--force", action="store_true", help="Include items that already have upload_receipt.json")
    return parser.parse_args()


def main() -> int:
    configure_stdio()
    args = parse_args()

    queue = build_queue(args)
    if not queue:
        print(f"No matching QA-passed pending items found for channel={args.channel}.")
        return 1

    QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_PATH.write_text(json.dumps(queue, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(queue)} item(s) to {QUEUE_PATH}")
    for idx, item in enumerate(queue, start=1):
        print(
            f"  [{idx}] {item['alias']}/{item['kind']} privacy={item['privacyStatus']} "
            f"publishAt={item['publishAt']} title={item['title']!r}"
        )

    WORKFLOW_PATH.parent.mkdir(parents=True, exist_ok=True)
    workflow = build_workflow(args)
    WORKFLOW_PATH.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote workflow {WORKFLOW_ID} to {WORKFLOW_PATH}")

    rel_wf = WORKFLOW_PATH.relative_to(ROOT).as_posix()
    imp = run_n8n_cli(["import:workflow", "--input", rel_wf])
    if imp.returncode != 0:
        print(f"n8n import:workflow failed with code {imp.returncode}", file=sys.stderr)
        return imp.returncode

    if args.prepare_only:
        print("Prepared and imported cleanly (--prepare-only).")
        return 0

    exe = run_n8n_cli(["execute", "--id", WORKFLOW_ID])
    if exe.returncode != 0:
        print(f"n8n execute failed with code {exe.returncode}", file=sys.stderr)
        return exe.returncode

    if RESULTS_PATH.exists():
        results = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        print(f"Upload results saved to {RESULTS_PATH}:")
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
