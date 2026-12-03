---
name: hardtoonz-2d-comedy
description: >-
  Complete reverse-engineered 2D multi-character Indian comedy & storytime animation studio skill
  modeled on the measured visual, character, hook, frame-changing, lip-sync, multi-voice dialogue,
  and slapstick sound DNA of @Hardtoonz22 (38M–39M view episodes, 100% original characters & scripts).
  Use whenever creating, storyboarding, animating, or uploading HardToonz-style 2D cartoon videos
  (4K 16:9 Full Episodes + 4K 9:16 Viral Shorts).
---

# HardToonz-Grade 2D Multi-Character Indian Comedy Studio (`hardtoonz-2d-comedy`)

Built from frame-by-frame visual storyboards, `0–8s` hook grids, VTT transcripts, `ffmpeg scdet` cut-rate telemetry, and `ebur128` acoustic forensics of `@Hardtoonz22`'s highest-performing episodes:
- `g5XHXSOmONk` (*Scary Indian High School | EP 01*, **39,000,000 views**): `0.72s` avg shot in hook (`13.6 cuts/10s`), `24.2` audio transients/10s, `-14.9 LUFS`.
- `-H2MAsPk2LQ` (*Indian Middle Class Family - Problems & fights*, **38,000,000 views**): `1.56s` avg shot, `40.19` audio transients/10s, `-14.5 LUFS`.

## 1. Non-Negotiable Visual, Hook & Audio Laws

1. **0.0s–6.0s Thriller/Chaos Bait-and-Switch Hook:**
   - Open on a dramatic `-9°` Dutch-angle stormy building (`stormy_school_gate` + 2-frame lightning flash) OR rotating ceiling-fan shadow over a chaotic Indian morning bedroom (`indian_bedroom_morning`), narrated like a serious crime/survival thriller for `2.5s` before smash-cutting into relatable desi slapstick chaos!
   - Never start with *"Hey guys"*, *"Welcome back"*, or static talking heads.
2. **Bold Thick-Ink 2D Cel-Shaded Cast (6 Original Archetypes — Zero IP Copying):**
   - `4.5px–6px` uniform `#141418` black ink outlines on characters (`2.5px` on backgrounds), flat cel fill + 1 crisp shadow band, giant touching white oval eyes (`~40%` head width), pinpoint panic pupils, V-slash rage brows, and **6 RMS-driven lip-sync mouth visemes** (`closed`, `smirk`, `mid_a`, `wide_o`, `angry_teeth`, `shout_tongue`).
   - Cast: `bantu` (protagonist teen), `mummy` (saree + bindi + jhumkas + rage/chappal energy), `papa` (mustache + sweater-vest + booming voice), `chintu` (curly hair + glasses + chaotic backbencher), `shukla_sir` (bald shine + rectangular spectacles + safari shirt), `bhaiya_ji` (stubble dots + giant handlebar mustache + sleepy eyes + yellow school van).
3. **10 Rapid-Fire Camera Shots & Frame FX (`0.8s–1.8s` Shot Cadence):**
   - `dutch_storm_hook` (`-9°` tilt + rain + 2-frame white lightning invert flash)
   - `wide_room` (3–4 characters reacting simultaneously)
   - `two_shot` (tight banter, active speaker leans `+5%`, listener blinks & reacts)
   - `ots_reverse` (darkened foreground back-of-head/shoulder silhouette + speaker yelling)
   - `punch_closeup` (`1.35x` instant punch-zoom + damped `±16px` shake + radial speed-lines + 1-frame white flash)
   - `extreme_macro_face` (`3.6x` screen-filling eyes/mustache/mouth closeup for comic punchlines)
   - `psychedelic_panic` (concentric hypnotic rings + rotating yellow anime rays + floating neon `?` & `💢` icons)
   - `host_cutin` (4th-wall narrator slides up over `48%`-dimmed frozen room to roast the moment)
   - `split_diagonal` (3-panel slanted comic confrontation strip with thick black gutters)
   - `insert_prop_gag` (tilted Indian bill / report card / yellow `MAGIC` school van / latch closeup with slamming red stamp)
4. **Multi-Character Human Acting Voices + Slapstick SFX + `bgm_cut` Silence:**
   - Every character speaks with a distinct studio voice (`Gemini 2.5 Flash Native Studio TTS` per-character acting personas `Puck` / `Fenrir` / `Aoede` / `Zephyr` / `Charon` -> automatic formant-sculpted neural Hindi fallback), `<90ms` turnaround between speakers, `118 BPM` sneaky pizzicato/marimba BGM that **hard-cuts to `0%` silence (`bgm_cut: true`)** on deadpan punchlines, and layered cartoon SFX (`boom`, `slap`, `scratch`, `boing`, `whoosh`, `pop`, `thunder`, `horn`) at `-14.8 LUFS`.

## 2. Executable Production Commands

Render a full **4K UHD (`3840x2160` 16:9 Episode + `2160x3840` 9:16 Hook Short)** + High-CTR Comic Thumbnail + `qa_sheet.jpg` + `qa_report.json`:

```powershell
# Render built-in flagship episode (School Van & Morning Chaos or Bijli Bill):
& "C:\Users\kurve\AppData\Local\Programs\Python\Python312\python.exe" "C:\Users\kurve\.gemini\config\skills\desi-2d-toonz-studio\scripts\produce_episode.py" --demo school_van_chaos --4k --out "D:\Harmis-Autonomous-OS\Drive_Vault\HardToonz_2D_Channel\ep01_school_van_chaos"

# Auto-write & render any new relatable Indian 2D multi-character comedy topic:
& "C:\Users\kurve\AppData\Local\Programs\Python\Python312\python.exe" "C:\Users\kurve\.gemini\config\skills\desi-2d-toonz-studio\scripts\produce_episode.py" --topic "Indian Middle Class Relatives & Exam Result Drama" --4k --out "D:\Harmis-Autonomous-OS\Drive_Vault\HardToonz_2D_Channel\ep02_exam_result"
```

## 3. Mandatory Verification Gate
Always inspect `<out>\qa_sheet.jpg` and `<out>\thumbnail.jpg` via `read_file` and verify `<out>\qa_report.json` (`passed: true`, `-16.5 <= integrated_lufs <= -13.5`, `multi_character_cast >= 3`, `shot_variety >= 6`, `avg_beat_sec <= 2.6`) before publishing to YouTube.

## References & Engine
- Measured DNA: [hardtoonz_reverse_dna.md](file:///C:/Users/kurve/.gemini/config/skills/desi-2d-toonz-studio/references/hardtoonz_reverse_dna.md)
- 2D Skia Puppet & FX Engine: [desi_toonz_engine.py](file:///C:/Users/kurve/.gemini/config/skills/desi-2d-toonz-studio/scripts/desi_toonz_engine.py)
- Multi-Voice Producer & 4K Exporter: [produce_episode.py](file:///C:/Users/kurve/.gemini/config/skills/desi-2d-toonz-studio/scripts/produce_episode.py)
