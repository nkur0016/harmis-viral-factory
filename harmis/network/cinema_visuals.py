"""DaVinci 3D LUT Color Grading, Headless Blender PBR 3D Hero Plates & Clean Cinema Media Fetcher.

Eliminates flat PowerPoint card templates and off-topic Wikimedia postage stamps/diagrams:
  - Bundles clean DaVinci-grade `.cube` film LUTs (`assets/luts/`) across local + cloud runners
  - Dynamically drives installed headless Blender (5.3.1 / 4.3.2 / Linux `blender`) for PBR 3D hero stills
  - Filters Wikimedia Commons strictly to real high-res photography (zero stamps/USSR postcards/SVGs/diagrams)
"""
from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from ..config import ROOT

LUTS_DIR = ROOT / "assets" / "luts"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
COMMONS_UA = "ProjectHarmisCinemaStudio/2.0 (https://youtube.com; documentary-education)"
FREE_LIC = re.compile(r"public domain|^pd\b|^pd-|cc0|cc[- ]by(?!.*\bnc\b)(?!.*\bnd\b)", re.I)

CHANNEL_LUT_MAP: dict[str, str] = {
    "us1": "kodak_2383.cube",
    "ch1_ancient_body": "kodak_2383.cube",
    "us5": "universal_cinema.cube",
    "ch5_ai_saas_lab": "universal_cinema.cube",
    "in4": "fuji_eterna_250d.cube",
    "in4_bharat_itihas": "fuji_eterna_250d.cube",
    "in2": "fuji_reala_500d.cube",
    "in2_cyber_shield": "fuji_reala_500d.cube",
    "in1": "kodak_2383.cube",
    "in1_neuralvortex_ai": "kodak_2383.cube",
    "cinema_mood_story": "fuji_eterna_250d.cube",
}

_PRESET_MAP: dict[str, str] = {
    "us1": "anatomy_cutaway",
    "ch1_ancient_body": "anatomy_cutaway",
    "us5": "engineering_cutaway",
    "ch5_ai_saas_lab": "engineering_cutaway",
    "in4": "tactical_noir_3d",
    "in4_bharat_itihas": "tactical_noir_3d",
    "in2": "cyber_vault_3d",
    "in2_cyber_shield": "cyber_vault_3d",
    "in1": "orbital_physics_3d",
    "in1_neuralvortex_ai": "orbital_physics_3d",
    "cinema_mood_story": "cinema_mood_story",
}

_JUNK_MEDIA_TOKENS = (
    ".djvu",
    ".pdf",
    ".svg",
    ".tif",
    "stamp",
    "postage",
    "ussr",
    "russia",
    "pushkin",
    "postcard",
    "coat_of_arms",
    "flag_of",
    "signature",
    "autograph",
    "diagram",
    "chart",
    "logo",
    "icon",
    "badge",
    "seal_of",
    "banknote",
    "newspaper",
    "gazette",
    "manuscript",
    "_page",
    "page_",
    "transcript",
    "statute",
    "ordinance",
)


def get_channel_lut(ch_or_alias: dict | str, style: str = "") -> Path | None:
    """Resolve existing `.cube` LUT file for a channel/style, returning None if absent."""
    candidates: list[str] = []
    if style:
        candidates.append(style.strip().lower())
    if isinstance(ch_or_alias, dict):
        candidates.extend([
            str(ch_or_alias.get("alias") or "").strip().lower(),
            str(ch_or_alias.get("id") or "").strip().lower(),
        ])
    else:
        candidates.append(str(ch_or_alias or "").strip().lower())
    for key in candidates:
        fname = CHANNEL_LUT_MAP.get(key)
        if fname:
            p = LUTS_DIR / fname
            if p.exists() and p.stat().st_size > 10_000:
                return p
    return None


def preset_for_channel(ch: dict | str, style: str = "") -> str:
    """Pick the bespoke Blender 3D hero world preset for a channel or mood style."""
    if style and style.strip().lower() in _PRESET_MAP:
        return _PRESET_MAP[style.strip().lower()]
    if isinstance(ch, dict):
        for k in (ch.get("alias"), ch.get("id")):
            ks = str(k or "").strip().lower()
            if ks in _PRESET_MAP:
                return _PRESET_MAP[ks]
    elif isinstance(ch, str) and ch.strip().lower() in _PRESET_MAP:
        return _PRESET_MAP[ch.strip().lower()]
    return "engineering_cutaway"


def escape_ffmpeg_filter_path(path: Path) -> str:
    """Escape a filesystem path cleanly for FFmpeg's `lut3d=file='...'` parser on Windows & Linux."""
    s = str(path.resolve()).replace("\\", "/")
    if len(s) >= 2 and s[1] == ":":
        s = s[0] + r"\:" + s[2:]
    return s.replace("'", r"\'")


def build_cinema_grade_vf(lut_path: Path | None, grain_strength: int = 3) -> str:
    """Build linear FFmpeg `-vf` fragment for DaVinci film LUT grading without crushing darks."""
    g = max(0, min(8, int(grain_strength)))
    if lut_path is not None and Path(lut_path).exists():
        esc = escape_ffmpeg_filter_path(Path(lut_path))
        parts = [
            f"lut3d=file='{esc}':interp=tetrahedral",
            "eq=brightness=0.025:contrast=1.04:saturation=1.06",
        ]
    else:
        parts = ["eq=brightness=0.015:contrast=1.06:saturation=1.08"]
    if g > 0:
        parts.append(f"noise=alls={g}:allf=t")
    return ",".join(parts)


def find_blender_executable() -> Path | None:
    """Locate local headless Blender binary cleanly without requiring PATH changes."""
    candidates = [
        Path(r"D:\tools\blender-5.3.1-windows-x64\blender.exe"),
        Path(r"D:\tools\blender_extract\blender-4.3.2-windows-x64\blender.exe"),
    ]
    for p in candidates:
        if p.exists():
            return p
    which_b = shutil.which("blender")
    return Path(which_b) if which_b else None


def _blender_scene_script(
    out_jpg: Path,
    preset: str,
    accent_hex: str,
    secondary_hex: str,
    vertical: bool,
) -> str:
    w, h = (1080, 1920) if vertical else (1280, 720)
    out_posix = out_jpg.resolve().as_posix()
    return f"""
import math, bpy
from mathutils import Vector

def hex_to_rgba(hx, a=1.0):
    s = hx.lstrip('#')
    if len(s) != 6:
        return (0.9, 0.3, 0.2, a)
    return (int(s[0:2], 16)/255.0, int(s[2:4], 16)/255.0, int(s[4:6], 16)/255.0, a)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
for cand in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE', 'CYCLES', 'BLENDER_WORKBENCH'):
    if cand in engines:
        sc.render.engine = cand
        break

sc.render.resolution_x = {w}
sc.render.resolution_y = {h}
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'
sc.render.image_settings.quality = 92
sc.render.filepath = {out_posix!r}

if sc.render.engine in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        sc.eevee.taa_render_samples = 24
    except Exception:
        pass
elif sc.render.engine == 'CYCLES':
    sc.cycles.samples = 16

try:
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
except Exception:
    pass

world = bpy.data.worlds.new('CinemaWorld')
sc.world = world
try:
    world.use_nodes = True
except Exception:
    pass
bg = world.node_tree.nodes.get('Background')
if bg:
    bg.inputs[0].default_value = (0.045, 0.062, 0.098, 1.0)
    bg.inputs[1].default_value = 1.35

acc = hex_to_rgba({accent_hex!r})
sec = hex_to_rgba({secondary_hex!r})

def make_mat(name, color, metallic=0.85, rough=0.20, emit_strength=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = color
        if 'Metallic' in bsdf.inputs:
            bsdf.inputs['Metallic'].default_value = metallic
        if 'Roughness' in bsdf.inputs:
            bsdf.inputs['Roughness'].default_value = rough
        if emit_strength > 0:
            for k in ('Emission Color', 'Emission'):
                if k in bsdf.inputs:
                    bsdf.inputs[k].default_value = color
            if 'Emission Strength' in bsdf.inputs:
                bsdf.inputs['Emission Strength'].default_value = emit_strength
    return m

def smooth(obj):
    try:
        for p in obj.data.polygons:
            p.use_smooth = True
    except Exception:
        pass

m_dark = make_mat('DarkFloor', (0.055, 0.072, 0.110, 1.0), metallic=0.65, rough=0.28)
m_chrome = make_mat('BrushedChrome', (0.48, 0.56, 0.68, 1.0), metallic=0.92, rough=0.18)
m_acc = make_mat('AccentAlloy', acc, metallic=0.72, rough=0.16, emit_strength=1.35)
m_sec = make_mat('SecAlloy', sec, metallic=0.76, rough=0.18, emit_strength=1.05)
m_thin_wire = make_mat('ThinFilament', sec, metallic=0.2, rough=0.1, emit_strength=3.2)

# Reflective cinema studio cyclorama floor
bpy.ops.mesh.primitive_plane_add(size=32, location=(0, 0, -2.05))
bpy.context.active_object.data.materials.append(m_dark)

# Target empty right-weighted on landscape thumbnails so left copy area stays clean
target_x = 0.0 if {str(vertical)} else 1.15
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(target_x, 0, 0.05))
tgt = bpy.context.active_object

preset = {preset!r}
hx = target_x

if preset == 'anatomy_cutaway':
    for i in range(20):
        ang = i * 0.44
        z = -1.75 + i * 0.185
        for sign, mat in ((1, m_acc), (-1, m_sec)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.19, segments=28, ring_count=18, location=(hx + sign * math.cos(ang) * 0.96, math.sin(ang) * 0.96, z))
            o = bpy.context.active_object; smooth(o); o.data.materials.append(mat)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.048, vertices=24, depth=1.9, location=(hx, 0, z), rotation=(math.pi/2, 0, ang))
        o = bpy.context.active_object; smooth(o); o.data.materials.append(m_chrome)
elif preset == 'tactical_noir_3d':
    for gx in range(-4, 5):
        for gy in range(-4, 5):
            r = math.hypot(gx, gy)
            h_col = max(0.20, 2.15 * math.exp(-(r * r) / 5.0) + 0.34 * math.sin(gx * 0.9 + gy * 0.6))
            bpy.ops.mesh.primitive_cube_add(size=0.40, location=(hx + gx * 0.47, gy * 0.47, -1.95 + h_col * 0.5))
            o = bpy.context.active_object
            o.scale = (1.0, 1.0, h_col / 0.40)
            o.data.materials.append(m_acc if r < 1.3 else (m_chrome if r < 2.8 else m_dark))
    bpy.ops.mesh.primitive_torus_add(major_radius=2.15, minor_radius=0.032, major_segments=64, location=(hx, 0, 0.65))
    o = bpy.context.active_object; smooth(o); o.data.materials.append(m_thin_wire)
elif preset == 'cyber_vault_3d':
    for idx, (rad, rx, ry, mat) in enumerate([
        (1.75, 0.42, 0.25, m_chrome),
        (1.32, -0.52, 0.48, m_acc),
        (0.92, 0.22, -0.65, m_sec),
    ]):
        bpy.ops.mesh.primitive_torus_add(major_radius=rad, minor_radius=0.095, major_segments=72, minor_segments=28, location=(hx, 0, 0.12), rotation=(rx, ry, idx * 0.5))
        o = bpy.context.active_object; smooth(o); o.data.materials.append(mat)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.46, location=(hx, 0, 0.12))
    o = bpy.context.active_object; smooth(o); o.data.materials.append(m_chrome)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.05, minor_radius=0.022, major_segments=84, location=(hx, 0, 0.12), rotation=(1.1, 0.1, 0.4))
    o = bpy.context.active_object; smooth(o); o.data.materials.append(m_thin_wire)
elif preset == 'orbital_physics_3d':
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.18, segments=56, ring_count=36, location=(hx, 0, -0.05))
    o = bpy.context.active_object; smooth(o); o.data.materials.append(m_chrome)
    for tilt, mat in ((0.48, m_thin_wire), (-0.62, m_acc)):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.82, minor_radius=0.035, major_segments=84, location=(hx, 0, -0.05), rotation=(tilt, 0.35, 0))
        o = bpy.context.active_object; smooth(o); o.data.materials.append(mat)
elif preset == 'cinema_mood_story':
    for xoff in (-1.5, -0.75, 0.75, 1.5):
        for yoff in (1.4, 3.8):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.075, vertices=28, depth=4.8, location=(hx + xoff, yoff, 0.2))
            o = bpy.context.active_object; smooth(o); o.data.materials.append(m_chrome)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.95, minor_radius=0.035, major_segments=72, location=(hx, 2.6, 0.2), rotation=(math.pi/2, 0, 0))
    o = bpy.context.active_object; smooth(o); o.data.materials.append(m_thin_wire)
else:  # engineering_cutaway
    bpy.ops.mesh.primitive_cylinder_add(radius=1.08, vertices=48, depth=3.3, location=(hx, 0, 0.1), rotation=(0.35, 1.12, 0.22))
    outer = bpy.context.active_object; smooth(outer); outer.data.materials.append(m_chrome)
    for k in range(6):
        a = k * (math.pi / 3.0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.14, vertices=28, depth=3.9, location=(hx + math.cos(a)*0.48, math.sin(a)*0.48, 0.1), rotation=(0.35, 1.12, 0.22))
        o = bpy.context.active_object; smooth(o); o.data.materials.append(m_acc if k % 2 == 0 else m_sec)

# Studio three-point + zenith cinema lighting
bpy.ops.object.light_add(type='AREA', location=(hx - 3.6, -4.4, 3.8))
k_l = bpy.context.active_object; k_l.data.energy = 1600; k_l.data.size = 3.5; k_l.data.color = (1.0, 0.94, 0.88)

bpy.ops.object.light_add(type='AREA', location=(hx + 4.4, -2.5, 2.8))
r_l = bpy.context.active_object; r_l.data.energy = 1100; r_l.data.size = 3.0; r_l.data.color = sec[:3]

bpy.ops.object.light_add(type='AREA', location=(hx, 3.2, 3.4))
b_l = bpy.context.active_object; b_l.data.energy = 950; b_l.data.size = 4.0; b_l.data.color = acc[:3]

cam_d = bpy.data.cameras.new('CinemaCam')
cam_d.lens = 50 if {str(vertical)} else 42
cam_d.dof.use_dof = True
cam_d.dof.focus_object = tgt
cam_d.dof.aperture_fstop = 2.8
cam_o = bpy.data.objects.new('CinemaCam', cam_d)
sc.collection.objects.link(cam_o)
cam_o.location = (0.0, -5.8 if {str(vertical)} else -4.9, 1.05)
tr = cam_o.constraints.new(type='TRACK_TO')
tr.target = tgt
tr.track_axis = 'TRACK_NEGATIVE_Z'
tr.up_axis = 'UP_Y'
sc.camera = cam_o

bpy.ops.render.render(write_still=True)
print('BLENDER_HERO_OK:', {out_posix!r})
"""


def render_blender_hero_still(
    out_jpg: Path,
    preset: str,
    accent_hex: str = "#EF4444",
    secondary_hex: str = "#38BDF8",
    vertical: bool = False,
    timeout_sec: int = 75,
) -> Path | None:
    """Render a headless Blender 3D PBR hero image safely; return None cleanly if unavailable."""
    blender_exe = find_blender_executable()
    if blender_exe is None:
        return None
    out_jpg = Path(out_jpg)
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    tmp_py: Path | None = None
    try:
        src = _blender_scene_script(out_jpg, preset, accent_hex, secondary_hex, vertical=vertical)
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False, encoding="utf-8") as tf:
            tf.write(src)
            tmp_py = Path(tf.name)
        cp = subprocess.run(
            [str(blender_exe), "--background", "--python", str(tmp_py)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_sec,
        )
        if cp.returncode == 0 and out_jpg.exists() and out_jpg.stat().st_size > 10_000:
            return out_jpg
        return None
    except Exception:
        return None
    finally:
        if tmp_py is not None:
            tmp_py.unlink(missing_ok=True)


def fetch_clean_cinema_photos(
    query: str,
    dst_dir: Path,
    limit: int = 3,
    allow_historical_prints: bool = False,
) -> list[dict]:
    """Fetch clean high-res photographic Wikimedia Commons images, blocking stamps/USSR scans/diagrams."""
    dst_dir = Path(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)
    saved: list[dict] = []
    if not query or not query.strip():
        return saved
    q_low = query.lower()
    allow_coins = any(k in q_low for k in ("coin", "currency", "gold", "rupee", "mint"))
    try:
        params = {
            "action": "query",
            "format": "json",
            "formatversion": "2",
            "generator": "search",
            "gsrsearch": query,
            "gsrnamespace": "6",
            "gsrlimit": str(max(12, limit * 5)),
            "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata",
            "iiurlwidth": "1800",
        }
        req = urllib.request.Request(COMMONS_API + "?" + urllib.parse.urlencode(params), headers={"User-Agent": COMMONS_UA})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        pages = sorted((data.get("query") or {}).get("pages", []), key=lambda p: p.get("index", 999))
        for page in pages:
            if len(saved) >= limit:
                break
            title_l = str(page.get("title") or "").lower()
            if not allow_historical_prints and any(tok in title_l for tok in _JUNK_MEDIA_TOKENS):
                continue
            if not allow_coins and ("coin" in title_l or "saxon" in title_l):
                continue
            ii = (page.get("imageinfo") or [{}])[0]
            mime = (ii.get("mime") or "").lower()
            if not any(m in mime for m in ("jpeg", "jpg", "png")):
                continue
            w, h = int(ii.get("width") or 0), int(ii.get("height") or 0)
            if w < 800 or h < 500:
                continue
            aspect = w / max(1, h)
            if aspect < 0.45 or aspect > 2.35:
                continue
            md = ii.get("extmetadata") or {}
            lic = html.unescape(re.sub(r"<[^>]+>", "", (md.get("LicenseShortName") or md.get("UsageTerms") or {}).get("value", ""))).strip()
            if not FREE_LIC.search(lic):
                continue
            credit_raw = html.unescape(re.sub(r"<[^>]+>", "", (md.get("Artist") or md.get("Credit") or {}).get("value", "Wikimedia Commons")))
            credit = re.sub(r"\s+", " ", credit_raw.split(".mw-")[0]).strip()[:80] or "Wikimedia Commons"
            url = ii.get("thumburl") or ii.get("url")
            if not url:
                continue
            pid = f"P{len(saved) + 1:02d}"
            ext = ".png" if "png" in mime else ".jpg"
            fname = f"{pid}{ext}"
            fpath = dst_dir / fname
            ireq = urllib.request.Request(url, headers={"User-Agent": COMMONS_UA})
            with urllib.request.urlopen(ireq, timeout=25) as ir:
                fpath.write_bytes(ir.read())
            saved.append({
                "id": pid,
                "file": fname,
                "kind": "photo",
                "title": page.get("title", ""),
                "license": lic,
                "credit": credit,
                "source": ii.get("descriptionurl", ""),
            })
    except Exception as exc:
        print(f"[cinema_visuals] Archival photo lookup skipped cleanly ({exc})")
    return saved
