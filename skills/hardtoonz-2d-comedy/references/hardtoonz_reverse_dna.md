# HardToonz (`@Hardtoonz22`) — Measured Reverse-Engineering DNA

Measured directly from `@Hardtoonz22` (`UCIPqzmQYnE2HyZyLkoCJ3Iw`, `5.02M` subscribers, 0 Shorts tab — 8.5–13 min 16:9 2D comedy episodes hitting `13M–39M` views) on 2026-12-03 via `yt-dlp`, `ffprobe`, `ffmpeg scdet`, `ebur128`, `silencedetect`, RMS transient analysis, Hindi VTT transcript dissection, and frame-by-frame visual inspection of:
- `g5XHXSOmONk` (*Scary Indian High School | 39M Views*, 50s HD hook probe)
- `-H2MAsPk2LQ` (*Middle Class Family | 38M Views*, 50s HD hook probe)
- `eHQWaFDZvn4` (*Scary Indian High School | EP 06*, 554s, 7.0M views)
- `RhDdGk7faSw` (*VERY Middle Class Family | MIDDLE CLASS ROUND TABLE | EP 02*, 652s, 10.0M views)

## 1. Measured Technical Telemetry

| Metric | `g5XHXSOmONk` (39M views, 50s hook) | `-H2MAsPk2LQ` (38M views, 50s hook) | `school_ep06` (90s) | Our Target Spec (`4K UHD`) |
| :--- | :---: | :---: | :---: | :---: |
| Aspect / Resolution | `16:9` (`1920x1080`) | `16:9` (`1920x1080`) | `16:9` | `3840x2160` (`4K 16:9`) + `2160x3840` (`4K 9:16`) |
| Frame Rate | `24–30 fps` | `24 fps` | `30 fps` | `24 fps` (classic snappy 2D cinema cadence) |
| Visual Cuts / State Changes | `68` in 50s (**`0.72s` avg**, `13.6 cuts/10s`) | `31` in 50s (`1.56s` avg) | `76` in 90s (`1.16s` avg) | `0.8s – 1.8s` avg visual/pose/camera cut |
| Integrated Loudness | `-14.9 LUFS` | `-14.5 LUFS` | `-17.1 LUFS` | `-15.0 LUFS ± 1.0` (`-14` to `-16`) |
| True Peak | `-1.6 dBFS` | `-1.4 dBFS` | `-3.3 dBFS` | `<= -1.5 dBTP` |
| Loudness Range (LRA) | `4.2 LU` | `4.6 LU` | `3.4 LU` | `3.5 – 5.0 LU` (punchy dialogue) |
| Silence Ratio (`>250ms`) | `3.5%` | `2.8%` | `14` (`avg 0.39s`) | `<= 0.12s` turn gaps (zero dead air!) |
| Audio/SFX Transient Hits | `24.2 / 10s` (`1 every 0.41s`) | `40.19 / 10s` (`1 every 0.25s`) | `51` in 90s | `9` comic SFX stems + `bgm_cut` silence drops |

## 2. Visual Art, 6 Original Characters & 6 Frame-Animated Indian Worlds

1. **Vector Cel-Shaded Cutout Puppet Style:**
   - **Bold ink outlines:** `4.5px–6px` crisp `#141418` strokes on characters; thinner `2px–3px` background lines so foreground actors always separate cleanly.
   - **Clean 16:9 Cinema Frames:** Zero bottom burned-in subtitle clutter on `16:9` episodes (`show_subtitles=False` by default, matching `@Hardtoonz22`).
   - **6 Original Cast Members (100% Monetization-Safe IP):**
     1. `bantu` (Spiky-haired sarcastic teen narrator/host, orange tee)
     2. `papa` (Authoritative Desi Dad, square glasses, thick mustache, blue collared shirt)
     3. `mummy` (Dramatic Desi Mom, maroon saree pallu, red bindi, gold earrings, bun)
     4. `chintu` (Hyper chaotic best friend / sibling, green hoodie)
     5. `shukla_sir` (Strict bald teacher, half-rim glasses, khaki waistcoat)
     6. `bhaiya_ji` (Gruff school-van / auto driver, stubble dots, giant handlebar mustache, khaki uniform)
   - **6 Frame-Animated Indian Worlds:**
     - `stormy_school`: Dark monsoon sky, iron gate, diagonal rain streaks, muddy puddle, blinking frog (`39M`-view opening hook!).
     - `bedroom_morning`: Rotating ceiling-fan blade shadow sweeping across floor, striped Indian mattress (`dari`), morning window (`38M`-view opening hook!).
     - `school_van`: Bouncing yellow `MAGIC` school van, kids packed inside windows, punctured flat front tire, street tea shop.
     - `living_room`: Mustard-cream walls, teal curtains, maroon rug, wooden sofa with red-star cover, Hindi `कालदर्शक` calendar, switchboard.
     - `classroom`: Sage walls, green chalkboard (`MATH TEST`), wooden benches.
     - `round_table`: Dark spotlight podcast table with studio mics for multi-character round-table roasts.
2. **Expressive Cartoon Face Proportions:**
   - **Giant twin touching white oval eyes** (`~40%` of face width) that carry 80% of the comedy.
   - **6 Eye States:** `normal`, `deadpan` (heavy half-lids + tired under-eye arc), `angry` (steep V-brows slashing across top of eyes), `shock` (wide sclera + tiny pinpoint pupils + raised brows), `happy` (upward squint arcs), `smug` (asymmetrical raised brow + half-lid) + **automatic `120ms` blink every `2.6–3.8s`**.
   - **6 RMS-Driven Lip-Sync Mouth Visemes:** Swapped every `80–120ms` from real audio amplitude envelope (`closed` → `smirk` → `mid_a` → `wide_o` → `angry_teeth` → `shout_tongue`).
   - **6 Snap-Pose Upper-Body / Hand Gestures:** `idle`, `point`, `shrug` (both palms up), `rant` (arms raised high), `think` (hand on chin), `panic` (hands on head) — snapping with a **2–3 frame (`100ms`) `1.07×` squash-and-stretch pop** on beat transitions AND mid-beat (`52%`) emphasis snaps.

## 3. Ten Signature `@Hardtoonz22` Camera Shots & Frame FX

1. **`dutch_storm_hook`**: `-7.5°` Dutch-angle thriller fake-out push-in with rain streaks + 2-frame ice-white lightning thunder flash (`39M`-view cold open!).
2. **`psychedelic_panic`**: Concentric moving hypnotic teal/cyan rings + rotating yellow anime speed-rays + floating neon green `?` / `?!` icons (`38M`-view Frame 11!).
3. **`extreme_macro_face`**: Screen-filling `3.85×` macro face closeup (giant eyes + mustache + screaming/deadpan mouth — `39M`-view Frame 14!).
4. **`split_diagonal`**: 3-panel slanted comic strip (`top` accuser / `center` narrow red eye-glare strip / `bottom` panicking culprit) with `14px` black gutters.
5. **`host_cutin`**: Narrator/Host slides up in `160ms` over a `48%`-darkened room to deliver a 4th-wall sarcastic roast directly to the viewer.
6. **`punch_closeup`**: Instant `2.45×` punch-zoom + **damped camera shake (`±16px` over `280ms`)** + radial speed-lines + 1-frame white impact flash.
7. **`ots_reverse`**: Darkened foreground shoulder/head silhouette on left third + facing speaker on right third.
8. **`wide_room`**: Full room layout with 3–4 characters + subtle camera push-in.
9. **`two_shot`**: Tight medium banter between 2 characters; speaker leans forward while listener blinks & shifts brow expression.
10. **`insert_prop_gag`**: Full-screen prop gag (giant bill/report card with progressive line reveal + rotating red `KHATAM!!` stamp, or radial comic sunburst title burst).

## 4. Multi-Character Voice Differentiation (₹0 Free Stack)

Distinct Hindi/Hinglish speakers built from `edge-tts` + FFmpeg formant-safe pitch/tempo/EQ profiles (or Gemini 2.5 Flash Native TTS / Cartesia when quota allows):
- **Host / Teen (`bantu`)**: `hi-IN-MadhurNeural`, rate `+8%`, pitch `1.03×` (snappy, sarcastic, energetic).
- **Desi Dad (`papa`)**: `hi-IN-MadhurNeural`, rate `+2%`, pitch `0.84×` + warm low-mid boost `180Hz` (booming, authoritative, exasperated).
- **Desi Mom (`mummy`)**: `hi-IN-SwaraNeural`, rate `+8%`, pitch `1.04×` (sharp, rapid-fire dramatic scolding).
- **Best Friend / Backbencher (`chintu`)**: `hi-IN-MadhurNeural`, rate `+13%`, pitch `1.18×` (hyper, chaotic, high-pitched).
- **Strict Teacher (`shukla_sir`)**: `en-IN-PrabhatNeural` / `hi-IN-MadhurNeural`, rate `-2%`, pitch `0.91×` + nasal midrange `1.4kHz` (stern, deadpan).

## 5. Audio Mix & Thumbnail Rules
- **Comedy BGM Cut:** Light playful pizzicato/funk bed sits at `-22 dB` under dialogue and **hard-mutes to 0%** during `bgm_cut: true` deadpan punchlines + `boom`/`scratch` SFX!
- **High-CTR Thumbnail (`1280×720`):** Bold 3–4 word comic title stacked left (yellow + white/red with `10px` black outline), dramatic spotlight rim lighting, hyper-exaggerated character face (veiny wide eyes / jaw drop / panic) foreground center-right + angry/shocked parents or teacher looming behind.
