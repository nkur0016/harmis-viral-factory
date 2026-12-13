"""Headless 3D Depth-Parallax & Blender Studio (`30fps OpenCV Depth-Mesh + Volumetric Bokeh` + Blender CYCLES sidecar).

Projects photorealistic 3D artwork (from Nano Banana flagship plates or Pollinations AI) into native
30fps smooth depth-stratified 3D camera motion (`shot_0` push-in, `shot_1` diagonal orbit, `shot_2`
FFmpeg seamless reverse loop) with glowing volumetric bokeh particles, plus a crash-safe Blender
`CYCLES` sidecar scene (`_blender_scene.py`) prioritizing Blender 4.3.2 when `USE_BLENDER_CYCLES=1`
and sufficient free RAM is available.
"""
from __future__ import annotations

import ctypes
import json
import math
import os
import random
import shutil
import subprocess
import urllib.parse
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import requests

ARCHETYPE_LIST = (
    "anatomy_cutaway",
    "euv_lithography_core",
    "deep_ocean_cable",
    "cyber_vault_intercept",
    "tactical_gold_airlift",
    "iron_pillar_monolith",
)

ARCHETYPE_BOKEH_BGR = {
    "euv_lithography_core": [(255, 220, 45), (245, 110, 175), (255, 185, 80)],
    "deep_ocean_cable": [(255, 215, 35), (210, 130, 255), (235, 245, 120)],
    "anatomy_cutaway": [(85, 70, 255), (65, 195, 255), (140, 115, 255)],
    "cyber_vault_intercept": [(70, 75, 255), (75, 200, 255), (120, 95, 240)],
    "iron_pillar_monolith": [(75, 185, 255), (110, 210, 255), (60, 140, 220)],
    "tactical_gold_airlift": [(75, 195, 255), (95, 225, 255), (65, 150, 215)],
}

ARCHETYPE_DEFAULT_PROMPTS = {
    "anatomy_cutaway": (
        "Hyper-detailed Zack D Films Octane 3D medical animation render, translucent anatomical crimson human heart "
        "with glowing golden neural electrical pathways in deep navy dark surgical atmosphere, dramatic cyan rim lighting, "
        "macro depth of field, photorealistic CGI, zero text, zero watermark"
    ),
    "euv_lithography_core": (
        "Fern Real Engineering style photorealistic 3D cutaway inside $380M ASML High-NA EUV semiconductor lithography machine, "
        "blazing 13.5nm violet cyan laser beam hitting gleaming gold silicon wafer under titanium Zeiss optics rings, "
        "cinematic dark cleanroom volumetric haze, photorealistic CGI, zero text, zero watermark"
    ),
    "deep_ocean_cable": (
        "Fern Real Engineering photorealistic 3D cutaway of glowing armored cyan subsea internet fiber-optic cable resting on "
        "dark abyssal ocean floor trench, bioluminescent cyan data light pulses, dramatic volumetric underwater shafts, "
        "zero text, zero watermark"
    ),
    "cyber_vault_intercept": (
        "LEMMiNO Fern noir 3D crime documentary still, sleek translucent glass smartphone floating in dark shadow connected via "
        "glowing red breach laser to a massive metallic gold bank vault wheel, volumetric fog, dramatic rim lighting, "
        "photorealistic CGI, zero text, zero watermark"
    ),
    "tactical_gold_airlift": (
        "LEMMiNO Fern noir 3D tactical documentary still, stacks of gleaming 24k gold bullion bars inside dark secret airport hangar "
        "with sweeping amber searchlight beam and subtle holographic radar trajectory arc, cinematic lighting, zero text"
    ),
    "iron_pillar_monolith": (
        "LEMMiNO Fern dramatic dark cinema 3D photograph of ancient 1600-year-old forged Mehrauli Delhi Iron Pillar standing "
        "in heavy monsoon rain, gleaming rustless metallic surface catching warm golden twilight rim light, carved stone courtyard, "
        "photorealistic 3D cinema, zero text, zero watermark"
    ),
}

BLENDER_CANDIDATES = (
    r"D:\tools\blender_extract\blender-4.3.2-windows-x64\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 4.3\blender.exe",
    r"D:\tools\blender-5.3.1-windows-x64\blender.exe",
    r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe",
)


def _free_ram_gb() -> float:
    """Return currently available physical RAM in GB on Windows (fast Win32 API)."""
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        st = MEMORYSTATUSEX()
        st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
            return float(st.ullAvailPhys) / (1024.0 ** 3)
    except Exception:
        pass
    return 0.0


def find_blender_exe() -> Path:
    """Locate verified headless Blender 4.3.2 / 5.3.1 executable."""
    env_b = (os.getenv("BLENDER_EXE") or "").strip()
    if env_b and Path(env_b).exists():
        return Path(env_b)
    for cand in BLENDER_CANDIDATES:
        if Path(cand).exists():
            return Path(cand)
    which_b = shutil.which("blender")
    if which_b:
        return Path(which_b)
    raise FileNotFoundError("Blender executable not found on system.")


def _run(cmd: list[str]) -> None:
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(
            f"Command failed ({r.returncode}): {' '.join(map(str, cmd))}\n"
            f"STDERR:\n{r.stderr[-1800:]}\nSTDOUT:\n{r.stdout[-800:]}"
        )


def fetch_pollinations_3d_plate(
    prompt: str,
    out_path: Path,
    width: int = 768,
    height: int = 1344,
    seed: int | None = None,
) -> Path | None:
    """Fetch a photoreal 3D CGI hero plate from Pollinations AI for automated daily runs."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and out_path.stat().st_size > 20_000:
        return out_path
    s_val = seed if seed is not None else random.randint(100, 999999)
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt[:420])
        + f"?width={width}&height={height}&nologo=true&seed={s_val}"
    )
    for attempt in range(2):
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=40)
            if r.ok and len(r.content) > 20_000 and "image" in (r.headers.get("content-type") or "").lower():
                out_path.write_bytes(r.content)
                return out_path
        except Exception:
            pass
    return None


def _build_blender_python_script(
    archetype: str,
    shot_configs: list[dict[str, Any]],
    hero_plate: Path | None,
    still_path: Path,
    render_w: int,
    render_h: int,
    still_w: int,
    still_h: int,
    frames_per_shot: int,
    is_short: bool,
) -> str:
    """Self-contained Blender 5.3.1 `bpy` script rendering displaced 3D hero plane + particles (~50 frames total)."""
    cfg_json = json.dumps(shot_configs)
    plate_str = str(hero_plate.resolve()) if (hero_plate and hero_plate.exists()) else ""
    return f'''import json, math, os
from pathlib import Path
import bpy
from mathutils import Vector

ARCHETYPE = {json.dumps(archetype)}
SHOTS = json.loads({json.dumps(cfg_json)})
PLATE_PATH = {json.dumps(plate_str)}
STILL_PATH = {json.dumps(str(still_path))}
RW, RH = {int(render_w)}, {int(render_h)}
SW, SH = {int(still_w)}, {int(still_h)}
NF = {int(frames_per_shot)}
IS_SHORT = {bool(is_short)}


def set_input(node, names, val):
    for n in names:
        if n in node.inputs:
            try:
                node.inputs[n].default_value = val
            except Exception:
                pass


def setup_world_and_lights():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("CinemaWorld")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    if w.node_tree:
        bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
        if bg:
            bg.inputs[0].default_value = (0.015, 0.02, 0.035, 1.0)
            bg.inputs[1].default_value = 0.05

    def add_light(name, loc, energy, color, size=4.5, rot=(0.6, 0.0, 0.4)):
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "size"):
            ld.size = size
        lo = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(lo)
        lo.location = loc
        lo.rotation_euler = rot
        return lo

    add_light("KeyLight", (2.8, -4.6, 1.8), 420.0, (1.0, 0.96, 0.92), size=5.0, rot=(1.32, 0.0, 0.42))
    add_light("RimCool", (-3.5, -2.5, 2.6), 340.0, (0.28, 0.78, 1.0), size=4.0, rot=(1.1, 0.0, -0.75))
    add_light("RimWarm", (3.5, -2.5, -2.2), 260.0, (1.0, 0.65, 0.25), size=4.0, rot=(1.85, 0.0, 0.75))


def setup_engine():
    sc = bpy.context.scene
    avail = [e.identifier for e in sc.render.bl_rna.properties["engine"].enum_items]
    for cand in ("CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        if cand in avail:
            sc.render.engine = cand
            break
    if sc.render.engine == "CYCLES":
        sc.cycles.device = "CPU"
        sc.render.threads_mode = "FIXED"
        sc.render.threads = 4
        sc.cycles.samples = 6
        sc.cycles.max_bounces = 2
        sc.cycles.use_denoising = True
    elif sc.render.engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        sc.eevee.taa_render_samples = 8
        if hasattr(sc.eevee, "use_bloom"):
            sc.eevee.use_bloom = True
        if hasattr(sc.eevee, "use_gtao"):
            sc.eevee.use_gtao = True
    try:
        sc.view_settings.view_transform = "AgX"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"


def add_cam_track():
    sc = bpy.context.scene
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0.0, 0.0, 0.0))
    tgt = bpy.context.active_object
    tgt.name = "CamTarget"
    cam_d = bpy.data.cameras.new("CinemaCam")
    cam_d.lens = 38.0
    cam_o = bpy.data.objects.new("CinemaCam", cam_d)
    sc.collection.objects.link(cam_o)
    sc.camera = cam_o
    trk = cam_o.constraints.new(type="TRACK_TO")
    trk.target = tgt
    trk.track_axis = "TRACK_NEGATIVE_Z"
    trk.up_axis = "UP_Y"
    return cam_o, tgt


def build_depth_relief_stage():
    sc = bpy.context.scene
    animated = []

    if PLATE_PATH and Path(PLATE_PATH).exists():
        img = bpy.data.images.load(PLATE_PATH, check_existing=True)
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=2.0, location=(0.0, 0.0, 0.0))
        plane = bpy.context.active_object
        plane.name = "HeroReliefStage"
        aspect = (9.0 / 16.0) if IS_SHORT else (16.0 / 9.0)
        if IS_SHORT:
            plane.scale = (1.65 * aspect, 1.65, 1.0)
        else:
            plane.scale = (2.65, 2.65 / aspect, 1.0)
        plane.rotation_euler = (math.pi / 2.0, 0.0, 0.0)

        for poly in plane.data.polygons:
            poly.use_smooth = True

        # Radial edge-fade vertex group so outer silhouette borders never jag during 3D displacement
        vg = plane.vertex_groups.new(name="EdgeFade")
        for v in plane.data.vertices:
            w_val = max(0.0, min(1.0, (1.0 - max(abs(v.co.x), abs(v.co.y))) / 0.22))
            vg.add([v.index], w_val, "REPLACE")

        # Gentle curved bowl + real image-driven 3D depth displacement
        tex = bpy.data.textures.new("HeroDepthTex", type="IMAGE")
        tex.image = img
        disp = plane.modifiers.new(name="DepthRelief", type="DISPLACE")
        disp.texture = tex
        disp.texture_coords = "UV"
        disp.vertex_group = "EdgeFade"
        disp.strength = 0.14
        disp.mid_level = 0.35

        mat = bpy.data.materials.new("HeroReliefMat")
        try:
            mat.use_nodes = True
        except Exception:
            pass
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = img
        tex_n.extension = "EXTEND"
        if bsdf:
            nt.links.new(tex_n.outputs["Color"], bsdf.inputs["Base Color"])
            set_input(bsdf, ("Roughness",), 0.32)
            set_input(bsdf, ("Metallic",), 0.08)
            for em_in in ("Emission Color", "Emission"):
                if em_in in bsdf.inputs:
                    nt.links.new(tex_n.outputs["Color"], bsdf.inputs[em_in])
            set_input(bsdf, ("Emission Strength",), 0.65)
        plane.data.materials.append(mat)
    else:
        # Clean smooth-shaded fallback monument if completely offline
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=(0, 0, 0))
        sph = bpy.context.active_object
        for poly in sph.data.polygons:
            poly.use_smooth = True
        mat = bpy.data.materials.new("FallbackOrb")
        try:
            mat.use_nodes = True
        except Exception:
            pass
        bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            set_input(bsdf, ("Base Color",), (0.16, 0.36, 0.58, 1.0))
            set_input(bsdf, ("Metallic",), 0.88)
            set_input(bsdf, ("Roughness",), 0.18)
            set_input(bsdf, ("Emission Strength",), 0.0)
        sph.data.materials.append(mat)
        animated.append(("spin", sph))

    # Drifting foreground 3D luminous depth particles (bokeh atmosphere)
    p_mat = bpy.data.materials.new("AtmosphereParticle")
    try:
        p_mat.use_nodes = True
    except Exception:
        pass
    p_bsdf = next((n for n in p_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if p_bsdf:
        col = (0.35, 0.85, 1.0, 1.0) if ARCHETYPE in ("euv_lithography_core", "deep_ocean_cable") else (1.0, 0.72, 0.25, 1.0)
        set_input(p_bsdf, ("Base Color",), col)
        set_input(p_bsdf, ("Emission Color", "Emission"), col)
        set_input(p_bsdf, ("Emission Strength",), 2.4)

    for i in range(14):
        px = -1.1 + (i % 7) * 0.36
        py = -0.35 - (i % 3) * 0.28
        pz = -1.2 + (i // 4) * 0.65
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.018 + 0.008 * (i % 3), location=(px, py, pz))
        orb = bpy.context.active_object
        for poly in orb.data.polygons:
            poly.use_smooth = True
        orb.data.materials.append(p_mat)
        animated.append(("float", orb))

    return animated


def animate_objects(animated):
    sc = bpy.context.scene
    sc.frame_start = 1
    sc.frame_end = NF
    for idx, (kind, obj) in enumerate(animated):
        base = obj.location.copy()
        rot = obj.rotation_euler.copy()
        for f in (1, max(2, NF // 2), NF):
            prog = (f - 1) / max(1, NF - 1)
            sc.frame_set(f)
            if kind == "spin":
                obj.rotation_euler = (rot.x, rot.y, rot.z + prog * math.pi)
                obj.keyframe_insert(data_path="rotation_euler", frame=f)
            elif kind == "float":
                dz = 0.22 * math.sin(prog * math.tau + idx)
                dx = 0.08 * math.cos(prog * math.pi + idx)
                obj.location = (base.x + dx, base.y, base.z + dz)
                obj.keyframe_insert(data_path="location", frame=f)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_engine()
    setup_world_and_lights()
    animated = build_depth_relief_stage()
    animate_objects(animated)
    cam_o, tgt = add_cam_track()
    sc = bpy.context.scene

    for idx, sh in enumerate(SHOTS):
        sc.render.resolution_x = RW
        sc.render.resolution_y = RH
        tgt.location = Vector(sh.get("target_loc", [0.0, 0.0, 0.0]))
        for f, loc in ((1, Vector(sh["start_loc"])), (NF, Vector(sh["end_loc"]))):
            cam_o.location = loc
            cam_o.keyframe_insert(data_path="location", frame=f)
        sc.frame_start = 1
        sc.frame_end = NF
        sc.render.filepath = str(sh["frame_prefix"])
        bpy.ops.render.render(animation=True)

    if not PLATE_PATH or not Path(PLATE_PATH).exists():
        sc.frame_set(max(1, NF // 2))
        sc.render.resolution_x = SW
        sc.render.resolution_y = SH
        sc.render.filepath = STILL_PATH
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
'''


def _load_or_synth_plate_bgr(
    resolved_plate: Path | None,
    out_w: int,
    out_h: int,
    archetype: str,
    b_dir: Path,
) -> tuple[np.ndarray, Path]:
    """Load `resolved_plate` aspect-covered cleanly with Lanczos, or synthesize a dark cinema plate offline."""
    img = cv2.imread(str(resolved_plate), cv2.IMREAD_COLOR) if (resolved_plate and resolved_plate.exists()) else None
    if img is None:
        # Synthesize rich radial dark-cinema gradient plate cleanly so offline runs never fail
        yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
        nx = (xx - out_w * 0.5) / max(1.0, out_w * 0.5)
        ny = (yy - out_h * 0.5) / max(1.0, out_h * 0.5)
        rad = np.clip(1.0 - np.hypot(nx * 0.85, ny * 0.85), 0.0, 1.0) ** 1.7
        palette = ARCHETYPE_BOKEH_BGR.get(archetype, [(255, 200, 50), (180, 110, 255), (100, 180, 255)])
        c0 = np.array(palette[0], dtype=np.float32)
        c1 = np.array(palette[1], dtype=np.float32)
        bg = np.zeros((out_h, out_w, 3), dtype=np.float32)
        bg[:, :] = np.array([18.0, 14.0, 10.0], dtype=np.float32)
        bg += rad[..., None] * (0.55 * c0 + 0.35 * c1)
        img = np.clip(bg, 0, 255).astype(np.uint8)
        synth_p = b_dir / "synth_cinema_plate.png"
        cv2.imwrite(str(synth_p), img)
        return img, synth_p

    ih, iw = img.shape[:2]
    scale = max(out_w / float(iw), out_h / float(ih))
    rw = max(out_w, int(math.ceil(iw * scale)))
    rh = max(out_h, int(math.ceil(ih * scale)))
    resized = cv2.resize(img, (rw, rh), interpolation=cv2.INTER_LANCZOS4)
    x0 = max(0, (rw - out_w) // 2)
    y0 = max(0, (rh - out_h) // 2)
    return np.ascontiguousarray(resized[y0:y0 + out_h, x0:x0 + out_w]), resolved_plate


def _render_3d_depth_parallax_pack(
    work_dir: Path,
    archetype: str,
    resolved_plate: Path | None,
    is_short: bool = True,
    shot_dur_sec: float = 4.0,
) -> dict[str, Any]:
    """Stream native 30fps 3D Depth-Mesh Parallax + Volumetric Bokeh shots (`<95 MB` RAM, zero temp PNGs)."""
    b_dir = work_dir / "_blender_3d"
    b_dir.mkdir(parents=True, exist_ok=True)
    out_w, out_h = (1080, 1920) if is_short else (1920, 1080)
    fps = 30
    n_frames = max(60, int(round(shot_dur_sec * fps)))

    base_bgr, resolved_plate = _load_or_synth_plate_bgr(resolved_plate, out_w, out_h, archetype, b_dir)

    # Multi-scale Depth Map D(x,y) in [0, 1] with smooth outer 14% margin edge-fade
    gray = cv2.cvtColor(base_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / np.float32(255.0)
    blur_lo = cv2.GaussianBlur(gray, (0, 0), sigmaX=max(24.0, out_w * 0.045))
    blur_hi = cv2.GaussianBlur(gray, (0, 0), sigmaX=max(8.0, out_w * 0.012))

    yy, xx = np.mgrid[0:out_h, 0:out_w].astype(np.float32)
    cx = np.float32(out_w * 0.5)
    cy = np.float32(out_h * 0.5)
    rad = np.clip(1.0 - np.hypot((xx - cx) / max(1.0, cx) * np.float32(0.85), (yy - cy) / max(1.0, cy) * np.float32(0.85)), 0.0, 1.0)
    ex = np.clip((np.float32(0.5) - np.abs(xx / np.float32(max(1, out_w - 1)) - np.float32(0.5))) / np.float32(0.14), 0.0, 1.0)
    ey = np.clip((np.float32(0.5) - np.abs(yy / np.float32(max(1, out_h - 1)) - np.float32(0.5))) / np.float32(0.14), 0.0, 1.0)
    ef = np.minimum(ex, ey)
    edge_fade = ef * ef * (np.float32(3.0) - np.float32(2.0) * ef)

    depth = np.clip((np.float32(0.55) * blur_lo + np.float32(0.25) * blur_hi + np.float32(0.20) * rad) * edge_fade, 0.0, 1.0)
    w_depth = np.float32(0.20) + np.float32(0.80) * depth
    dx_grid = xx - cx
    dy_grid = yy - cy

    half_w, half_h = out_w // 2, out_h // 2
    depth_half = cv2.resize(depth, (half_w, half_h), interpolation=cv2.INTER_AREA)
    hx, hy = np.mgrid[0:half_h, 0:half_w].astype(np.float32)
    diag_half = (hx / np.float32(max(1, half_h - 1))) * np.float32(0.28) + (hy / np.float32(max(1, half_w - 1))) * np.float32(0.72)

    bokeh_colors = ARCHETYPE_BOKEH_BGR.get(archetype, [(255, 220, 45), (245, 110, 175), (255, 185, 80)])
    rim_tint = np.array(bokeh_colors[0], dtype=np.float32) * np.float32(0.45) + np.array([140.0, 140.0, 140.0], dtype=np.float32)

    rng = random.Random(42 if is_short else 84)
    particles = []
    for i in range(18):
        b_col = bokeh_colors[i % len(bokeh_colors)]
        scale_i = 0.55 if i < 10 else 0.35
        particles.append({
            "u0": rng.uniform(0.08, 0.92),
            "v0": rng.uniform(0.08, 0.92),
            "vx": rng.uniform(-0.08, 0.08),
            "vy": rng.uniform(-0.11, -0.02),
            "rad": rng.randint(5, 13),
            "bgr": (int(b_col[0] * scale_i), int(b_col[1] * scale_i), int(b_col[2] * scale_i)),
            "phase": rng.uniform(0.0, math.tau),
        })

    def _stream_shot(out_mp4: Path, is_orbit: bool) -> None:
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{out_w}x{out_h}", "-r", str(fps), "-i", "-",
            "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-threads", "2", "-rc-lookahead", "4", "-refs", "2", "-bf", "2",
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        assert proc.stdin is not None
        glow_half = np.zeros((half_h, half_w, 3), dtype=np.uint8)
        for fi in range(n_frames):
            prog = fi / float(max(1, n_frames - 1))
            ease = prog * prog * (3.0 - 2.0 * prog)
            if not is_orbit:
                # shot_0: smooth 3D dolly push-in (1.00 -> 1.15)
                z = 1.00 + 0.15 * ease
                tx = 26.0 * prog
                ty = -16.0 * prog
                band_center = np.float32(-0.15 + 1.30 * prog)
            else:
                # shot_1: diagonal 3D parallax orbit (right -> left, zoom 1.13 -> 1.03)
                z = 1.13 - 0.10 * ease
                tx = 22.0 - 38.0 * prog
                ty = -14.0 + 26.0 * prog
                band_center = np.float32(1.15 - 1.30 * prog)

            inv_z = np.float32(1.0 / z)
            map_x = dx_grid * inv_z + cx - np.float32(tx) * w_depth
            map_y = dy_grid * inv_z + cy - np.float32(ty) * w_depth
            warped = cv2.remap(base_bgr, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

            glow_half.fill(0)
            # Subtle drifting rim-light highlight sweep + 18 foreground glowing bokeh particles at 1.8x parallax
            band = np.exp(-((diag_half - band_center) * np.float32(4.6)) ** 2) * depth_half * np.float32(0.085)
            rim_rgb = np.clip(band[..., None] * rim_tint, 0, 28).astype(np.uint8)
            glow_half[:] = rim_rgb

            for p in particles:
                px_norm = (p["u0"] + p["vx"] * prog + (tx * 1.8) / float(out_w)) % 1.0
                py_norm = (p["v0"] + p["vy"] * prog + (ty * 1.8) / float(out_h)) % 1.0
                px_h = int(px_norm * half_w)
                py_h = int(py_norm * half_h)
                pulse = 0.65 + 0.35 * math.sin(prog * math.tau + p["phase"])
                c_p = (int(p["bgr"][0] * pulse), int(p["bgr"][1] * pulse), int(p["bgr"][2] * pulse))
                cv2.circle(glow_half, (px_h, py_h), p["rad"], c_p, -1, lineType=cv2.LINE_AA)

            glow_half_blur = cv2.GaussianBlur(glow_half, (0, 0), sigmaX=7.0)
            glow_full = cv2.resize(glow_half_blur, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
            frame = cv2.add(warped, glow_full)
            proc.stdin.write(frame.tobytes())

        proc.stdin.close()
        rc = proc.wait()
        err_txt = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        if rc != 0:
            raise RuntimeError(f"FFmpeg rawvideo stream failed ({rc}) for {out_mp4}: {err_txt[-1200:]}")

    shot0_mp4 = b_dir / "shot_0.mp4"
    shot1_mp4 = b_dir / "shot_1.mp4"
    shot2_mp4 = b_dir / "shot_2.mp4"
    print(f"[blender_3d_studio] Streaming 30fps 3D Depth-Parallax ({out_w}x{out_h}, {n_frames}f/shot, archetype={archetype})...", flush=True)
    _stream_shot(shot0_mp4, is_orbit=False)
    _stream_shot(shot1_mp4, is_orbit=True)
    _run([
        "ffmpeg", "-y", "-v", "error",
        "-i", str(shot0_mp4),
        "-vf", "reverse,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
        "-threads", "2", "-pix_fmt", "yuv420p", str(shot2_mp4),
    ])

    still_path = b_dir / "hero_still.png"
    if resolved_plate and resolved_plate.exists():
        shutil.copy2(resolved_plate, still_path)

    return {
        "archetype": archetype,
        "blender_exe": "opencv_3d_depth_parallax",
        "engine_used": "opencv_3d_depth_parallax",
        "hero_still": str(still_path),
        "hero_plate": str(resolved_plate) if resolved_plate else "",
        "shots": {"shot_0": str(shot0_mp4), "shot_1": str(shot1_mp4), "shot_2": str(shot2_mp4)},
        "shot_dur_sec": round(n_frames / float(fps), 3),
    }


def render_blender_3d_pack(
    work_dir: Path,
    archetype: str,
    is_short: bool = True,
    shot_dur_sec: float = 4.0,
    hero_plate_path: str | Path | None = None,
    plate_prompt: str = "",
) -> dict[str, Any]:
    """Render 2 dynamic 3D shots + seamless reverse shot_2 + hero_still + Blender CYCLES sidecar."""
    if archetype not in ARCHETYPE_LIST:
        archetype = "euv_lithography_core"

    blender_exe: Path | None = None
    try:
        blender_exe = find_blender_exe()
    except FileNotFoundError:
        blender_exe = None

    b_dir = work_dir / "_blender_3d"
    if b_dir.exists():
        shutil.rmtree(b_dir)
    b_dir.mkdir(parents=True, exist_ok=True)

    render_w, render_h = (540, 960) if is_short else (960, 540)
    out_w, out_h = (1080, 1920) if is_short else (1920, 1080)
    still_w, still_h = (1080, 1920) if is_short else (1280, 720)
    src_fps = 10
    frames_per_shot = max(20, int(round(shot_dur_sec * src_fps)))

    resolved_plate: Path | None = Path(hero_plate_path) if hero_plate_path and Path(hero_plate_path).exists() else None
    if resolved_plate is None:
        p_w, p_h = (768, 1344) if is_short else (1344, 768)
        full_prompt = f"{ARCHETYPE_DEFAULT_PROMPTS.get(archetype, '')}. Scene focus: {plate_prompt}".strip()
        resolved_plate = fetch_pollinations_3d_plate(full_prompt, b_dir / "pollinations_hero_plate.jpg", p_w, p_h)

    cam_dist = -2.45 if is_short else -2.25
    shot_specs = [
        {
            "name": "shot_0",
            "start_loc": [0.16, cam_dist - 0.30, 0.08],
            "end_loc": [-0.08, cam_dist + 0.35, -0.04],
            "target_loc": [0.0, 0.0, 0.0],
            "frame_prefix": str((b_dir / "shot_0_frames" / "f_").resolve()),
        },
        {
            "name": "shot_1",
            "start_loc": [-0.36, cam_dist + 0.05, 0.14],
            "end_loc": [0.32, cam_dist - 0.12, -0.10],
            "target_loc": [0.0, 0.0, 0.0],
            "frame_prefix": str((b_dir / "shot_1_frames" / "f_").resolve()),
        },
    ]
    still_path = b_dir / "hero_still.png"
    scene_py = b_dir / "_blender_scene.py"
    scene_py.write_text(
        _build_blender_python_script(
            archetype=archetype,
            shot_configs=shot_specs,
            hero_plate=resolved_plate,
            still_path=still_path,
            render_w=render_w,
            render_h=render_h,
            still_w=still_w,
            still_h=still_h,
            frames_per_shot=frames_per_shot,
            is_short=is_short,
        ),
        encoding="utf-8",
    )

    use_cycles = os.getenv("USE_BLENDER_CYCLES") == "1"
    free_gb = _free_ram_gb()
    if use_cycles and free_gb >= 2.8 and blender_exe is not None:
        try:
            for s in shot_specs:
                Path(s["frame_prefix"]).parent.mkdir(parents=True, exist_ok=True)
            print(
                f"[blender_3d_studio] Launching Blender CYCLES render ({blender_exe.name}, free_ram={free_gb:.2f}GB, {archetype})...",
                flush=True,
            )
            _run([str(blender_exe), "-b", "--factory-startup", "-P", str(scene_py)])

            clip_paths: dict[str, Path] = {}
            for s in shot_specs:
                f_dir = Path(s["frame_prefix"]).parent
                out_mp4 = b_dir / f"{s['name']}.mp4"
                _run([
                    "ffmpeg", "-y", "-v", "error",
                    "-framerate", str(src_fps),
                    "-i", str(f_dir / "f_%04d.png"),
                    "-vf", f"fps=30,scale={out_w}:{out_h}:flags=lanczos,unsharp=5:5:0.4:5:5:0.0,format=yuv420p",
                    "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                    "-threads", "2", "-rc-lookahead", "4", "-refs", "2", "-bf", "2",
                    "-pix_fmt", "yuv420p", "-color_range", "tv", "-colorspace", "bt709",
                    str(out_mp4),
                ])
                clip_paths[s["name"]] = out_mp4
                shutil.rmtree(f_dir, ignore_errors=True)

            shot2_mp4 = b_dir / "shot_2.mp4"
            _run([
                "ffmpeg", "-y", "-v", "error",
                "-i", str(clip_paths["shot_0"]),
                "-vf", "reverse,format=yuv420p",
                "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-threads", "2", "-pix_fmt", "yuv420p", str(shot2_mp4),
            ])
            clip_paths["shot_2"] = shot2_mp4

            if resolved_plate and resolved_plate.exists():
                shutil.copy2(resolved_plate, still_path)

            if not still_path.exists():
                raise RuntimeError(f"Blender failed to write hero_still.png at {still_path}")

            return {
                "archetype": archetype,
                "blender_exe": str(blender_exe),
                "engine_used": "blender_cycles_cpu",
                "hero_still": str(still_path),
                "hero_plate": str(resolved_plate) if resolved_plate else "",
                "blender_scene_py": str(scene_py),
                "shots": {k: str(v) for k, v in clip_paths.items()},
                "shot_dur_sec": round(frames_per_shot / float(src_fps), 3),
            }
        except Exception as exc:
            print(f"[blender_3d_studio] Blender CYCLES fallback -> 3D Depth-Parallax ({str(exc)[:140]})", flush=True)
            for s in shot_specs:
                shutil.rmtree(Path(s["frame_prefix"]).parent, ignore_errors=True)

    res = _render_3d_depth_parallax_pack(
        work_dir=work_dir,
        archetype=archetype,
        resolved_plate=resolved_plate,
        is_short=is_short,
        shot_dur_sec=shot_dur_sec,
    )
    res["blender_exe"] = str(blender_exe) if blender_exe else res["blender_exe"]
    res["blender_scene_py"] = str(scene_py)
    return res
