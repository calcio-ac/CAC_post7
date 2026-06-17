# CAC_post7 — Harry Kane: The Evolution of England's No. 9 (2018 → 2024)

A cinematic vertical football-analytics reel (1080×1920) for **Calcio Analytics
Company** built end-to-end from StatsBomb event data.

**Output:** `videos/kane_reel.mp4` — 1080×1920, H.264 (High), 30 fps, AAC audio,
80 s. Optimised for Instagram Reels / TikTok / YouTube Shorts.

## The story (all data-driven, StatsBomb open data, 26 England matches)

| Tournament | Goals/90 | Goals | xG | G−xG | Pen% | Avg touch X | Final-3rd % |
|---|---|---|---|---|---|---|---|
| World Cup 2018 | 1.07 | 7 | 4.81 | +2.19 | 57% | 82.4 | 60% |
| Euro 2020 | 0.68 | 5 | 4.13 | +0.87 | 20% | 78.5 | 48% |
| World Cup 2022 | 0.43 | 2 | 2.33 | −0.33 | 50% | 78.2 | 52% |
| Euro 2024 | 0.44 | 3 | 3.05 | −0.05 | 33% | 79.0 | 48% |

Career tournaments: **17 G · 3 A · 14.3 xG · 17 key passes · 64 progressive
passes**, 7 of 17 goals from the spot. The arc: a clinical penalty-box finisher
in 2018 (huge xG overperformance) evolving into a deeper-dropping facilitator.

## Pipeline (the four required scripts)

1. **`build_data.py`** — data processing. Pulls every England match across the
   four tournaments via `statsbombpy`, caches events to `england_events.pkl`,
   computes Kane's per-tournament profile → `web/kane.json`.
   `python3 build_data.py` (add `--refetch` to re-download).
2. **`reel_lib.py`** — visualization generation. Brand palette, broadcast fonts,
   easing, the vertical `Pitch` mapper, KDE heatmaps and all drawing helpers.
3. **`make_video.py`** — video assembly. 10 analytic scenes + intro/outro, frames
   piped to ffmpeg, procedural cinematic score, audio muxed.
   `python3 make_video.py` · `--probe` (QA contact sheet) · `--preview` (draft).
4. **`make_assets.py`** — rasterises `CAC logo.svg` → `assets/cac_logo.png`.

## Brand

Dark blue `#000040` (bg) · blue `#2B57AC` (charts) · red `#EA1F29` (highlights) ·
white text. CAC logo top-right at 90% throughout. Fonts: DIN Condensed Bold
(headers/stats), Arial Black (heavy numbers), Avenir Next (body).

## Reel structure

Intro → 01 Goal evolution (goals/90) → 02 Expected vs actual (xG) → 03 Finishing
zones → 04 Penalty dependency → 05 The creator (assists/key/progressive passes) →
06 Touch geography (heatmaps, dropping deeper, thirds) → 07 Ball retention KPIs →
08 Drop-deep impact (split-screen tactical) → Outro (career summary + CTA).
