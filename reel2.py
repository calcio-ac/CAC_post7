"""
CAC_post7 — Harry Kane "THE LEGACY" cut (kane_reel2.mp4).

A second, distinct edit: dark cinematic charcoal + gold grade, the official
ENGLAND FC 2022 display typeface, film grain, England crest, and an
epic-orchestral score. Same StatsBomb data, a legacy-documentary structure.

    python3 reel2.py            # full render @ 24fps -> videos/kane_reel2.mp4
    python3 reel2.py --probe    # one QA frame per scene -> probe2/
    python3 reel2.py --preview  # half-res draft
"""
import sys, os, subprocess, wave
import numpy as np
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle, Circle, Wedge, Polygon, FancyArrow, FancyBboxPatch
import imageio_ffmpeg
from PIL import Image

import reel_lib as RL
from reel_lib import (W, H, DPI, PT, DATA, TT, LABEL, YEAR, TLOGO, KANE_HERO, KANE_RUN,
                      clamp01, smooth, smoother, ease_out, ease_in, ease_back, seg, appear,
                      make_canvas, reset, grab, img, vgrad, Pitch, heat_grid)

PREVIEW = '--preview' in sys.argv
PROBE = '--probe' in sys.argv
FPS = 24
SCALE = 0.5 if PREVIEW else 1.0
STEP = 2 if PREVIEW else 1

# ---------------------------------------------------------------- palette
INK   = '#0C0C10'   # near-black background
INK2  = '#16161D'   # lifted panel
INK3  = '#22222C'
GOLD  = '#F5A623'
GOLD2 = '#D4AF37'
AMBER = '#FF8C00'
ERED  = '#D81E3F'   # England red (lifted for dark bg)
ENAVY = '#3D63C9'   # England navy (lifted for visibility)
WHITE = '#FFFFFF'
MUTE  = '#8A8C99'

# ---------------------------------------------------------------- fonts
EFC = fm.FontProperties(fname='/Users/preciousprince/Downloads/england-fc-2022/ENGLANDFC2022.ttf')
BLACK = RL.BLACK   # Arial Black — used only for +/- signed deltas
BODY = RL.BODYB

# ---------------------------------------------------------------- assets
CREST = RL._load('england_england-national-team_3000x3000.football-logos.cc.png', max_w=520)
HEAT_GOLD = LinearSegmentedColormap.from_list('gold_heat', [
    (0.00, (*to_rgb(INK), 0.0)),
    (0.20, (*to_rgb('#3A2A12'), 0.5)),
    (0.50, (*to_rgb(AMBER), 0.85)),
    (0.78, (*to_rgb(GOLD), 0.95)),
    (1.00, (*to_rgb('#FFF1C2'), 1.0)),
])
TOUCH_HEAT = {t['key']: heat_grid(DATA['touch_locs'][t['key']], half=False, sigma=2.4) for t in TT}
T = {t['key']: t for t in TT}
KEYS = [t['key'] for t in TT]
MATCHES = {'WC2018': 7, 'EURO2020': 7, 'WC2022': 5, 'EURO2024': 7}
SHORT = {'WC2018': 'WC 2018', 'EURO2020': 'EURO 2020', 'WC2022': 'WC 2022', 'EURO2024': 'EURO 2024'}

CAR = dict(goals=sum(t['goals'] for t in TT), assists=sum(t['assists'] for t in TT),
           xg=round(sum(t['xg'] for t in TT), 2), pens=sum(t['pens'] for t in TT),
           kp=sum(t['key_passes'] for t in TT), pp=sum(t['prog_passes'] for t in TT))
CAR['open'] = CAR['goals'] - CAR['pens']
ZON = dict(six=sum(t['zones']['six'] for t in TT), box=sum(t['zones']['box'] for t in TT),
           out=sum(t['zones']['out'] for t in TT))


# ======================================================================== helpers
def txt(ax, x, y, s, px, color=WHITE, alpha=1.0, ha='center', va='center', fp=EFC, z=10):
    return RL.text(ax, x, y, s, px, fp=fp, color=color, alpha=alpha, ha=ha, va=va, z=z)

def bg(ax):
    ax.add_patch(Rectangle((0, 0), W, H, color=INK, zorder=-100))
    vgrad(ax, INK3, INK, 0, H, 0.7, 0.0, z=-90)
    # warm glow from top
    vgrad(ax, '#241A08', INK, 0, 900, 0.5, 0.0, z=-88)

def grain(ax, t, alpha=0.05):
    rng = np.random.default_rng(int(t * FPS) % 997)
    n = rng.random((120, 68))
    rgba = np.zeros((120, 68, 4)); rgba[:, :, :3] = 1.0; rgba[:, :, 3] = n * alpha
    ax.imshow(rgba, extent=[0, W, H, 0], zorder=58, interpolation='nearest', aspect='auto')

def vign(ax, a=0.62):
    RL.vignette(ax, a)

def panel(ax, x, y, w, h, a=1.0, fc=INK2, ec=GOLD, lw=2.0, rs=18, z=3):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={rs}',
                 fc=fc, ec=ec, lw=lw, alpha=clamp01(a), zorder=z))

def flash(ax, a, color=WHITE):
    if a > 0.001:
        ax.add_patch(Rectangle((0, 0), W, H, color=color, alpha=clamp01(a), zorder=200))

def crest(ax, alpha=0.85, size=120, margin=46):
    h0, w0 = CREST.shape[:2]
    img(ax, CREST, W - margin - size * w0 / h0 / 2, margin + size / 2, height=size, alpha=alpha, z=60)

def footer(ax, alpha=1.0):
    txt(ax, W / 2, H - 38, 'CALCIO ANALYTICS COMPANY   ·   CALCIOAC.COM', 22, MUTE,
        alpha=0.5 * alpha, z=60, fp=BODY)

def plusminus(ax, cx, cy, size, positive, color, alpha, z=12):
    a = clamp01(alpha)
    bar = size * 0.16
    ax.add_patch(Rectangle((cx - size / 2, cy - bar / 2), size, bar, color=color, alpha=a, zorder=z))
    if positive:
        ax.add_patch(Rectangle((cx - bar / 2, cy - size / 2), bar, size, color=color, alpha=a, zorder=z))

def delta(ax, cx, cy, val, px, alpha, color=None):
    """Signed xG delta: drawn +/- sign (England font lacks +) + magnitude (Arial Black)."""
    pos = val >= 0
    if color is None:
        color = GOLD if pos else ERED
    mag = f'{abs(val):.2f}'
    sgn = px * 0.42
    txt(ax, cx + sgn * 0.7, cy, mag, px, color, alpha=alpha, ha='left', fp=BLACK)
    plusminus(ax, cx - sgn * 0.2, cy, sgn, pos, color, alpha)

def section_title(ax, kicker, title, t, color=GOLD):
    a = appear(t, 0.05, 0.5)
    sx = -50 * (1 - ease_out(seg(t, 0.05, 0.6)))
    txt(ax, 70 + sx, 130, kicker, 30, MUTE, alpha=a, ha='left', fp=BODY)
    txt(ax, 70 + sx, 188, title, 70, color, alpha=a, ha='left')
    ax.add_patch(Rectangle((72, 232), 360 * ease_out(seg(t, 0.2, 0.9)), 5, color=color, alpha=a, zorder=11))


# ======================================================================== 1 HOOK
def s_hook(ax, t, dur):
    bg(ax)
    # portrait flash montage feel: hero rises with high contrast + grade
    p = ease_out(seg(t, 0.0, 1.2))
    zoom = 1.04 + 0.07 * smooth(t / dur)
    img(ax, KANE_HERO, W / 2, H * 0.6 - 20 * smooth(t / dur), height=1520 * zoom, alpha=p, z=5)
    vgrad(ax, INK, INK, 0, 640, 1.0, 0.0, z=6)
    vgrad(ax, INK, INK, H - 640, H, 0.0, 1.0, z=6)
    # subtle stutter darkening on early "cuts"
    for cut in (0.9, 1.6):
        if 0 <= t - cut < 0.08:
            flash(ax, 0.5, INK)
    # gold glow behind title
    a1 = appear(t, 1.0, 0.7)
    txt(ax, W / 2, 360, 'HARRY KANE', 124, GOLD, alpha=a1)
    txt(ax, W / 2, 460, 'MAJOR TOURNAMENTS', 42, WHITE, alpha=appear(t, 1.5, 0.6))
    txt(ax, W / 2, 520, '2018  ·  2020  ·  2022  ·  2024', 26, MUTE, alpha=appear(t, 2.0, 0.6), fp=BODY)
    crest(ax, alpha=appear(t, 0.4, 0.6))
    grain(ax, t, 0.06)
    vign(ax, 0.6)
    flash(ax, ease_in(seg(t, dur - 0.4, dur)), GOLD)


# ======================================================================== 2 TIMELINE
def s_timeline(ax, t, dur):
    bg(ax)
    section_title(ax, 'THE STAGE', 'FOUR TOURNAMENTS', t)
    crest(ax, alpha=0.8)
    # vertical timeline of 4 cards
    y0 = 360; gap = 300
    line_p = ease_out(seg(t, 0.3, 1.4))
    ax.plot([140, 140], [y0, y0 + gap * 3 * line_p], color=GOLD, lw=4, alpha=0.7, zorder=4)
    for i, k in enumerate(KEYS):
        cy = y0 + i * gap
        ap = appear(t, 0.6 + i * 0.35, 0.5)
        if ap <= 0: continue
        ax.add_patch(Circle((140, cy), 16, fc=GOLD, ec=WHITE, lw=3, alpha=ap, zorder=8))
        ax.add_patch(Circle((140, cy), 26 + 6 * np.sin(t * 3 + i), color=GOLD, alpha=0.18 * ap, zorder=7))
        panel(ax, 210, cy - 95, W - 290, 190, a=ap, ec=GOLD2, lw=2)
        RL.img(ax, TLOGO[k], 320, cy, height=130, alpha=ap, z=9)
        txt(ax, 430, cy - 34, SHORT[k], 56, WHITE, alpha=ap, ha='left')
        txt(ax, 430, cy + 30, f'{MATCHES[k]} MATCHES', 36, GOLD, alpha=ap, ha='left')
        txt(ax, W - 130, cy, f"{T[k]['goals']}", 96, GOLD, alpha=ap, ha='right')
        txt(ax, W - 130, cy + 64, 'GOALS', 24, MUTE, alpha=ap, ha='right', fp=BODY)
    # total
    ta = appear(t, 2.2, 0.7)
    txt(ax, W / 2, H - 200, '26 MATCHES   ·   17 GOALS', 44, WHITE, alpha=ta, fp=BODY)
    grain(ax, t); vign(ax)


# ======================================================================== 3 GOALS + SHOT MAP
def s_goals(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    section_title(ax, 'THE NUMBERS', '17 GOALS', t)
    P = Pitch(150, 360, 780, 560, half=True)
    pa = appear(t, 0.3, 0.6)
    P.draw(ax, lc=MUTE, fill=INK2, alpha=pa, lw=2)
    # plot shots one-by-one
    shots = DATA['shots']
    reveal = smoother(seg(t, 0.5, 3.0))
    nshow = int(reveal * len(shots))
    for j, s in enumerate(shots[:nshow]):
        x, y = P.T(s['x'], s['y'])
        r = 6 + 26 * s['xg']
        if s['goal']:
            gp = 0.5 + 0.5 * abs(np.sin(t * 3 + j))
            ax.add_patch(Circle((x, y), r + 8 * gp, color=GOLD, alpha=0.18, zorder=7))
            if s['pen']:
                d = r
                ax.add_patch(Polygon([(x, y - d), (x + d, y), (x, y + d), (x - d, y)],
                             closed=True, fc=AMBER, ec=WHITE, lw=2, alpha=0.95, zorder=9))
            else:
                ax.add_patch(Circle((x, y), r, fc=GOLD, ec=WHITE, lw=2, alpha=0.95, zorder=9))
        else:
            ax.add_patch(Circle((x, y), max(r * 0.6, 5), fc=MUTE, alpha=0.35, zorder=6))
    # counters appear after shot map
    ca = appear(t, 3.1, 0.6)
    cp = seg(t, 3.1, 4.2)
    panel(ax, 90, 1000, W - 180, 230, a=ca, ec=GOLD2)
    # penalties vs open play
    txt(ax, 250, 1075, f'{int(round(CAR["pens"]*smoother(cp)))}', 96, AMBER, alpha=ca)
    txt(ax, 250, 1150, 'PENALTIES', 28, MUTE, alpha=ca, fp=BODY)
    txt(ax, 540, 1075, f'{int(round(CAR["open"]*smoother(cp)))}', 96, GOLD, alpha=ca)
    txt(ax, 540, 1150, 'OPEN PLAY', 28, MUTE, alpha=ca, fp=BODY)
    txt(ax, 850, 1075, f'{int(round((ZON["six"]+ZON["box"])*smoother(cp)))}', 96, WHITE, alpha=ca)
    txt(ax, 850, 1150, 'INSIDE BOX', 28, MUTE, alpha=ca, fp=BODY)
    # legend
    la = appear(t, 1.0, 0.6)
    ax.add_patch(Circle((180, 1290), 14, fc=GOLD, ec=WHITE, lw=2, alpha=la, zorder=9))
    txt(ax, 210, 1290, 'GOAL', 26, WHITE, alpha=la, ha='left', fp=BODY)
    ax.add_patch(Polygon([(400, 1276), (414, 1290), (400, 1304), (386, 1290)], closed=True,
                 fc=AMBER, ec=WHITE, lw=2, alpha=la, zorder=9))
    txt(ax, 430, 1290, 'PENALTY', 26, WHITE, alpha=la, ha='left', fp=BODY)
    ax.add_patch(Circle((680, 1290), 10, fc=MUTE, alpha=la, zorder=9))
    txt(ax, 706, 1290, 'OFF TARGET / SAVED', 26, MUTE, alpha=la, ha='left', fp=BODY)
    qa = appear(t, dur - 1.6, 0.6)
    txt(ax, W / 2, H - 200, 'EVERY GOAL FROM INSIDE THE BOX', 38, GOLD, alpha=qa)
    grain(ax, t); vign(ax)


# ======================================================================== 4 xG
def s_xg(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    section_title(ax, 'FINISHING', 'GOALS vs EXPECTED', t)
    rows_y = 410; rh = 195
    for i, k in enumerate(KEYS):
        d = T[k]; cy = rows_y + i * rh
        ap = appear(t, 0.5 + i * 0.4, 0.5)
        if ap <= 0: continue
        cp = smoother(seg(t, 0.6 + i * 0.4, 1.6 + i * 0.4))
        txt(ax, 80, cy - 40, SHORT[k], 34, WHITE, alpha=ap, ha='left')
        # bars: goals (gold) and xg (navy)
        bx, bw = 80, 620
        gmax = 7.5
        ax.add_patch(Rectangle((bx, cy), bw * (d['goals'] / gmax) * cp, 40, color=GOLD, alpha=ap, zorder=6))
        ax.add_patch(Rectangle((bx, cy + 48), bw * (d['xg'] / gmax) * cp, 40, color=ENAVY, alpha=ap, zorder=6))
        txt(ax, bx + bw * (d['goals'] / gmax) * cp + 16, cy + 20, f'{int(round(d["goals"]*cp))}', 40, GOLD, alpha=ap, ha='left')
        txt(ax, bx + bw * (d['xg'] / gmax) * cp + 16, cy + 68, f'{d["xg"]*cp:.2f}', 34, ENAVY, alpha=ap, ha='left')
        # delta badge
        da = appear(t, 1.3 + i * 0.4, 0.5)
        delta(ax, W - 150, cy + 30, d['g_minus_xg'], 64, da)
    # legend
    la = appear(t, 0.6, 0.5)
    ax.add_patch(Rectangle((80, 330), 30, 30, color=GOLD, alpha=la, zorder=8))
    txt(ax, 122, 345, 'GOALS', 26, WHITE, alpha=la, ha='left', fp=BODY)
    ax.add_patch(Rectangle((260, 330), 30, 30, color=ENAVY, alpha=la, zorder=8))
    txt(ax, 302, 345, 'EXPECTED', 26, WHITE, alpha=la, ha='left', fp=BODY)
    # total
    tot = round(CAR['goals'] - CAR['xg'], 2)
    ba = appear(t, 2.6, 0.7)
    panel(ax, 90, H - 320, W - 180, 190, a=ba, ec=GOLD)
    txt(ax, W / 2, H - 268, 'OVER FOUR TOURNAMENTS', 30, MUTE, alpha=ba, fp=BODY)
    txt(ax, W / 2 - 120, H - 185, 'GOALS ABOVE EXPECTED', 32, WHITE, alpha=ba, ha='right')
    delta(ax, W / 2 + 80, H - 185, tot, 90, appear(t, 3.0, 0.5))
    grain(ax, t); vign(ax)


# ======================================================================== 5 PLAYMAKING
def s_play(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    section_title(ax, 'CREATION', 'MORE THAN A STRIKER', t, color=GOLD)
    groups = [('PROGRESSIVE PASSES', 'prog_passes', WHITE, 22),
              ('KEY PASSES', 'key_passes', ENAVY, 9),
              ('ASSISTS', 'assists', GOLD, 4)]
    gy0 = 400; gh = 230
    for gi, (lab, fld, col, vmax) in enumerate(groups):
        gy = gy0 + gi * gh
        txt(ax, 80, gy - 60, lab, 34, col, alpha=appear(t, 0.3 + gi * 0.25, 0.5), ha='left')
        x0, sp, bw = 110, 232, 150
        for i, k in enumerate(KEYS):
            v = T[k][fld]
            ap = appear(t, 0.5 + gi * 0.25 + i * 0.08, 0.5)
            cp = smoother(seg(t, 0.6 + gi * 0.25 + i * 0.08, 1.5 + gi * 0.25 + i * 0.08))
            x = x0 + i * sp
            ax.add_patch(Rectangle((x, gy - 12), bw, 24, fc=INK2, ec=INK3, lw=1, alpha=ap * 0.6, zorder=4))
            ax.add_patch(Rectangle((x, gy - 12), min(bw * v / vmax * cp, bw), 24, color=col, alpha=ap, zorder=5))
            txt(ax, x + bw / 2, gy - 48, YEAR[k], 24, MUTE, alpha=ap, fp=BODY)
            txt(ax, x + bw / 2, gy + 44, f'{int(round(v*cp))}', 44, col, alpha=ap)
    # WC2022 assist pop
    pa = appear(t, 3.0, 0.6)
    txt(ax, W / 2, H - 210, '3 ASSISTS IN QATAR — A NEW DIMENSION', 36, GOLD, alpha=pa)
    grain(ax, t); vign(ax)


# ======================================================================== 6 HEAT
def s_heat(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    section_title(ax, 'MOVEMENT', 'DROPPING DEEPER', t)
    # two pitches side by side: WC2018 vs EURO2024
    PL = Pitch(70, 420, 440, 820, half=False)
    PR = Pitch(W / 2 + 30, 420, 440, 820, half=False)
    pa = appear(t, 0.3, 0.6)
    PL.draw(ax, lc=MUTE, fill=INK2, alpha=pa, lw=1.8)
    PR.draw(ax, lc=MUTE, fill=INK2, alpha=pa, lw=1.8)
    for P, k in ((PL, 'WC2018'), (PR, 'EURO2024')):
        ax.imshow(TOUCH_HEAT[k], extent=[P.x0, P.x0 + P.w, P.y0 + P.h, P.y0], cmap=HEAT_GOLD,
                  vmin=0, vmax=1, alpha=pa, zorder=4, interpolation='bilinear', aspect='auto')
        d = T[k]; mx, my = P.T(d['avg_x'], d['avg_y'])
        ax.add_patch(Circle((mx, my), 16, fc=ERED, ec=WHITE, lw=3, alpha=pa, zorder=10))
    txt(ax, PL.x0 + PL.w / 2, 390, 'WC 2018', 40, WHITE, alpha=pa)
    txt(ax, PR.x0 + PR.w / 2, 390, 'EURO 2024', 40, GOLD, alpha=pa)
    txt(ax, PL.x0 + PL.w / 2, 1290, 'FINAL THIRD 60%', 30, GOLD, alpha=appear(t, 1.0, 0.6))
    txt(ax, PR.x0 + PR.w / 2, 1290, 'FINAL THIRD 48%', 30, ENAVY, alpha=appear(t, 1.3, 0.6))
    # shift readout
    ra = appear(t, 2.2, 0.7)
    panel(ax, 90, H - 360, W - 180, 230, a=ra, ec=GOLD2)
    txt(ax, W / 2, H - 300, 'TOUCHES IN THE FINAL THIRD', 30, MUTE, alpha=ra, fp=BODY)
    delta(ax, W / 2, H - 215, -11.6, 86, appear(t, 2.6, 0.5), color=ENAVY)
    txt(ax, W / 2, H - 150, 'A FINISHER TURNED FACILITATOR', 32, GOLD, alpha=appear(t, 3.0, 0.6))
    grain(ax, t); vign(ax)


# ======================================================================== 7 PRESSURE
def s_pressure(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    section_title(ax, 'WORK RATE', 'LEADS FROM THE FRONT', t)
    per90 = {k: T[k]['pressures'] / max(T[k]['nineties'], 1e-6) for k in KEYS}
    pmax = max(per90.values())
    cx0, cy, r = 200, 760, 130
    for i, k in enumerate(KEYS):
        x = cx0 + (i % 2) * 540
        y = cy + (i // 2) * 360
        ap = appear(t, 0.5 + i * 0.25, 0.5)
        if ap <= 0: continue
        cp = smoother(seg(t, 0.6 + i * 0.25, 1.8 + i * 0.25))
        frac = per90[k] / pmax
        ax.add_patch(Circle((x, y), r, fc='none', ec=INK3, lw=18, alpha=ap, zorder=4))
        ax.add_patch(Wedge((x, y), r, 90, 90 - 360 * frac * cp, width=18, fc=GOLD, alpha=ap, zorder=5))
        txt(ax, x, y - 6, f'{per90[k]*cp:.1f}', 70, WHITE, alpha=ap)
        txt(ax, x, y + 52, 'PER 90', 24, MUTE, alpha=ap, fp=BODY)
        txt(ax, x, y - r - 36, SHORT[k], 32, GOLD, alpha=ap)
        txt(ax, x, y + r + 44, f"{T[k]['pressures']} TOTAL", 26, MUTE, alpha=ap, fp=BODY)
    qa = appear(t, 2.8, 0.6)
    txt(ax, W / 2, H - 180, 'PRESSURES PER 90 MINUTES', 34, GOLD, alpha=qa)
    grain(ax, t); vign(ax)


# ======================================================================== 8 LEGACY
def s_legacy(ax, t, dur):
    bg(ax)
    flash(ax, (1 - ease_out(seg(t, 0, 0.3))) * 0.8, GOLD)
    # hero run portrait, graded
    p = appear(t, 0.0, 1.0)
    img(ax, KANE_RUN, W * 0.7, H * 0.58, height=1300, alpha=0.5 * p, z=4)
    vgrad(ax, INK, INK, 0, H, 0.55, 0.55, z=5)
    a1 = appear(t, 0.3, 0.7)
    txt(ax, W / 2, 300, 'GOLDEN BOOT WINNER', 40, WHITE, alpha=appear(t, 0.5, 0.6))
    txt(ax, W / 2, 430, '17', 240, GOLD, alpha=a1)
    txt(ax, W / 2, 590, 'TOURNAMENT GOALS', 44, WHITE, alpha=appear(t, 0.9, 0.6))
    # summary line
    sa = appear(t, 1.6, 0.7)
    panel(ax, 90, 720, W - 180, 360, a=sa, ec=GOLD2)
    rows = [('ASSISTS', CAR['assists']), ('EXPECTED GOALS', f"{CAR['xg']:.1f}"),
            ('KEY PASSES', CAR['kp']), ('PROGRESSIVE PASSES', CAR['pp'])]
    for i, (lab, val) in enumerate(rows):
        ry = 800 + i * 75
        ra = appear(t, 1.8 + i * 0.15, 0.5)
        txt(ax, 150, ry, lab, 32, WHITE, alpha=ra, ha='left')
        txt(ax, W - 150, ry, f'{val}', 48, GOLD, alpha=ra, ha='right')
    crest(ax, alpha=appear(t, 2.6, 0.6), size=150, margin=60)
    # closing
    txt(ax, W / 2, 1280, 'ENGLAND’S CAPTAIN', 52, WHITE, alpha=appear(t, 2.8, 0.6))
    txt(ax, W / 2, 1370, '2018   ·   2020   ·   2022   ·   2024', 30, MUTE, alpha=appear(t, 3.1, 0.6), fp=BODY)
    la = appear(t, 3.6, 0.7)
    txt(ax, W / 2, 1500, 'THE LEGACY', 60, GOLD, alpha=la)
    txt(ax, W / 2, 1580, 'CONTINUES', 60, GOLD, alpha=appear(t, 4.0, 0.6) * (1 + 0.0))
    txt(ax, W / 2, 1700, 'CALCIOAC.COM', 36, WHITE, alpha=appear(t, 4.3, 0.6))
    grain(ax, t); vign(ax, 0.7)
    if t > dur - 0.6:
        ax.add_patch(Rectangle((0, 0), W, H, color=INK, alpha=ease_in(seg(t, dur - 0.6, dur)), zorder=210))


# ======================================================================== timeline
SCENES = [
    (s_hook,     4.5),
    (s_timeline, 8.0),
    (s_goals,    10.0),
    (s_xg,       9.5),
    (s_play,     8.0),
    (s_heat,     7.5),
    (s_pressure, 6.5),
    (s_legacy,   8.5),
]
TOTAL = sum(d for _, d in SCENES)


# ======================================================================== audio (epic hybrid)
def build_audio(path, total, cuts):
    sr = 44100; n = int(total * sr); tt = np.arange(n) / sr
    out = np.zeros(n)
    def add(sig, at):
        i = int(at * sr); j = min(i + len(sig), n); out[i:j] += sig[:j - i]
    # heroic pad — major-ish chord (D minor-add lift): D2 A2 D3 F3 A3
    chord = [73.42, 110.0, 146.83, 174.61, 220.0]
    pad = np.zeros(n)
    for f in chord:
        pad += np.sin(2 * np.pi * f * tt) / len(chord)
        pad += 0.2 * np.sin(2 * np.pi * 2 * f * tt) / len(chord)
    swell = np.clip(tt / 3.5, 0, 1)
    out += pad * (0.8 + 0.2 * np.sin(2 * np.pi * 0.1 * tt)) * swell * 0.17
    # riser into first drop
    drop = cuts[0] if cuts else 4.5
    rt = np.linspace(0, 1, int(drop * sr))
    out[:len(rt)] += np.sin(2 * np.pi * np.cumsum(150 + 350 * rt ** 2) / sr) * (rt ** 3) * 0.12
    out[:len(rt)] += np.random.default_rng(1).normal(0, 1, len(rt)) * rt ** 3 * 0.12
    # taiko-ish heartbeat after drop (90 bpm, doubled hits)
    bpm = 90; beat = 60 / bpm
    klen = int(0.34 * sr); kt = np.arange(klen) / sr
    kick = np.sin(2 * np.pi * np.cumsum(150 * np.exp(-kt * 26) + 50) / sr) * np.exp(-kt * 11) * 0.9
    b = drop
    while b < total - 0.1:
        add(kick, b); add(0.6 * kick, b + beat * 0.5); b += beat
    # epic booms + reverse swells on cuts
    blen = int(1.3 * sr); bt = np.arange(blen) / sr
    boom = np.sin(2 * np.pi * (62 * np.exp(-bt * 6) + 40)) * np.exp(-bt * 3.2) * 0.8
    swl = int(0.8 * sr); st = np.arange(swl) / sr
    rev = np.random.default_rng(5).normal(0, 1, swl) * (st / st[-1]) ** 2 * 0.18
    for c in cuts:
        add(boom, c); add(rev, max(c - 0.8, 0))
    # final crescendo chord
    add(boom, total - 1.2)
    fade = np.ones(n); fi = int(0.3 * sr); fo = int(1.0 * sr)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    out *= fade
    out = np.tanh(out * 1.15)
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.93
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((out * 32767).astype(np.int16).tobytes())
    print(f'audio {total:.1f}s -> {path}')


# ======================================================================== probe / render
def offsets():
    offs = []; acc = 0
    for fn, d in SCENES:
        offs.append((fn, d, acc)); acc += d
    return offs

def probe():
    os.makedirs('probe2', exist_ok=True)
    fig, ax = make_canvas(1.0)
    offs = offsets()
    for i, (fn, d, off) in enumerate(offs):
        reset(ax); fn(ax, d * 0.6, d); footer(ax)
        Image.fromarray(grab(fig)).save(f'probe2/{i:02d}_{fn.__name__}.png')
        print('probe', fn.__name__)
    ims = [Image.open(f'probe2/{i:02d}_{fn.__name__}.png').resize((324, 576)) for i, (fn, d, o) in enumerate(offs)]
    cols = 4; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new('RGB', (cols * 324, rows * 576), (12, 12, 16))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * 324, (i // cols) * 576))
    sheet.save('probe2/_contact.png'); print('probe2/_contact.png')

def render():
    os.makedirs('videos', exist_ok=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    pw, ph = int(W * SCALE), int(H * SCALE)
    tmp = 'videos/_silent2.mp4'
    cmd = [ffmpeg, '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{pw}x{ph}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '16',
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fig, ax = make_canvas(SCALE)
    offs = offsets()
    cuts = [off for fn, d, off in offs[1:]]
    total_frames = int(TOTAL * FPS)
    import time; t0 = time.time()
    for f in range(0, total_frames, STEP):
        gt = f / FPS
        cur = offs[-1]
        for fn, d, off in offs:
            if gt < off + d:
                cur = (fn, d, off); break
        fn, d, off = cur
        reset(ax); fn(ax, gt - off, d); footer(ax)
        proc.stdin.write(grab(fig).tobytes())
        if f % 48 == 0:
            print(f'  frame {f}/{total_frames}  {gt:5.1f}s  {fn.__name__:12s}  {time.time()-t0:5.1f}s')
    proc.stdin.close(); proc.wait()
    build_audio('videos/_score2.wav', TOTAL, cuts)
    out = 'videos/kane_reel2.mp4'
    subprocess.run([ffmpeg, '-y', '-i', tmp, '-i', 'videos/_score2.wav', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '256k', '-shortest', out],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(tmp)
    print(f'\nDONE -> {out}  ({TOTAL:.1f}s, {FPS}fps, {pw}x{ph})')


if __name__ == '__main__':
    if PROBE:
        probe()
    else:
        render()
