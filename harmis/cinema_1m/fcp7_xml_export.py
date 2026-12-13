"""Export standard Final Cut Pro 7 XML (`xmeml v5`) for Premiere Pro 2023 & DaVinci Resolve."""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any


def _path_uri(p: Path) -> str:
    return p.resolve().as_uri()


def export_fcp7_timeline_xml(
    out_xml: Path,
    seq_name: str,
    cuts: list[dict[str, Any]],
    audio_path: Path,
    total_dur: float,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
) -> Path:
    """Write a valid Final Cut Pro 7 `xmeml` XML referencing rendered segments and mastered audio."""
    out_xml.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(1, int(round(total_dur * fps)))

    video_clips_xml: list[str] = []
    file_defs: dict[str, str] = {}
    for idx, c in enumerate(cuts, 1):
        seg_p = Path(c["clip_path"])
        fid = f"file-vid-{idx}"
        s_f = int(round(float(c["start"]) * fps))
        e_f = max(s_f + 1, int(round(float(c["end"]) * fps)))
        dur_f = e_f - s_f
        file_block = (
            f'          <file id="{fid}">\n'
            f"            <name>{html.escape(seg_p.name)}</name>\n"
            f"            <pathurl>{html.escape(_path_uri(seg_p))}</pathurl>\n"
            f"            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
            f"            <duration>{dur_f}</duration>\n"
            f"            <media><video><samplecharacteristics><width>{width}</width><height>{height}</height></samplecharacteristics></video></media>\n"
            f"          </file>"
        )
        file_defs[fid] = file_block
        video_clips_xml.append(
            f'          <clipitem id="clipitem-v-{idx}">\n'
            f"            <name>{html.escape(seg_p.stem)}</name>\n"
            f"            <duration>{dur_f}</duration>\n"
            f"            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
            f"            <start>{s_f}</start>\n"
            f"            <end>{e_f}</end>\n"
            f"            <in>0</in>\n"
            f"            <out>{dur_f}</out>\n"
            f"{file_block}\n"
            f"          </clipitem>"
        )

    aud_file_xml = (
        f'          <file id="file-aud-1">\n'
        f"            <name>{html.escape(audio_path.name)}</name>\n"
        f"            <pathurl>{html.escape(_path_uri(audio_path))}</pathurl>\n"
        f"            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
        f"            <duration>{total_frames}</duration>\n"
        f"            <media><audio><channelcount>2</channelcount></audio></media>\n"
        f"          </file>"
    )
    xml_doc = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        "<!DOCTYPE xmeml>\n"
        '<xmeml version="5">\n'
        "  <sequence>\n"
        f"    <name>{html.escape(seq_name)}</name>\n"
        f"    <duration>{total_frames}</duration>\n"
        f"    <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
        "    <media>\n"
        "      <video>\n"
        "        <format>\n"
        "          <samplecharacteristics>\n"
        f"            <width>{width}</width>\n"
        f"            <height>{height}</height>\n"
        "            <pixelaspectratio>square</pixelaspectratio>\n"
        f"            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
        "          </samplecharacteristics>\n"
        "        </format>\n"
        "        <track>\n"
        + "\n".join(video_clips_xml)
        + "\n        </track>\n"
        "      </video>\n"
        "      <audio>\n"
        "        <track>\n"
        '          <clipitem id="clipitem-a-1">\n'
        f"            <name>{html.escape(audio_path.name)}</name>\n"
        f"            <duration>{total_frames}</duration>\n"
        f"            <rate><timebase>{fps}</timebase><ntsc>FALSE</ntsc></rate>\n"
        "            <start>0</start>\n"
        f"            <end>{total_frames}</end>\n"
        "            <in>0</in>\n"
        f"            <out>{total_frames}</out>\n"
        f"{aud_file_xml}\n"
        "          </clipitem>\n"
        "        </track>\n"
        "      </audio>\n"
        "    </media>\n"
        "  </sequence>\n"
        "</xmeml>\n"
    )
    out_xml.write_text(xml_doc, encoding="utf-8")
    return out_xml
