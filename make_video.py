"""
CAC_post7 — Harry Kane: The Evolution of England's No. 9 (2018 -> 2024).

Cinematic vertical analytics reel (1080x1920) built frame-by-frame in
matplotlib and piped to ffmpeg, with a procedural cinematic score.

    python3 make_video.py            # full render @ 30fps
    python3 make_video.py --probe    # one QA frame per scene -> probe/
    python3 make_video.py --preview  # half-res, every 2nd frame draft
    python3 make_video.py --fps 60   # override fps
"""
import sys, os, subprocess, wave, struct
import numpy as np
from matplotlib.patches import Rectangle, Circle, Wedge, Polygon, FancyArrow
import imageio_ffmpeg
from reel_lib import (W, H, DPI, NAVY, NAVY2, NAVY3, BLUE, LBLUE, RED, WHITE, GREY, GREEN,
                      DIN, BLACK, BODY, BODYB, IMPACT, DATA, TT, LABEL, YEAR, TLOGO,
                      KANE_HERO, KANE_RUN, HEAT,
                      clamp01, smooth, smoother, ease_out, ease_in, ease_back, seg, appear,
                      make_canvas, reset, grab, bg, vgrad, text, img, logo, footer, chip,
                      flash, vignette, section_tag, Pitch, heat_grid, arrow)

PREVIEW = '--preview' in sys.argv
PROBE = '--probe' in sys.argv
FPS = 60 if '--fps' in sys.argv and sys.argv[sys.argv.index('--fps') + 1] == '60' else 30
SCALE = 0.5 if PREVIEW else 1.0
STEP = 2 if PREVIEW else 1

T = {t['key']: t for t in TT}
KEYS = [t['key'] for t in TT]
# precompute touch heatmaps + finishing heatmaps
TOUCH_HEAT = {k: heat_grid(DATA['touch_locs'][k], half=False, sigma=2.4) for k in KEYS}
GOALS_BY_T = {k: [g for g in DATA['goal_locs'] if g['t'] == k] for k in KEYS}
SHOTS_BY_T = {k: [s for s in DATA['shots'] if s['t'] == k] for k in KEYS}

# career totals
CAR = dict(goals=sum(t['goals'] for t in TT), assists=sum(t['assists'] for t in TT),
           xg=round(sum(t['xg'] for t in TT), 1), kp=sum(t['key_passes'] for t in TT),
           pp=sum(t['prog_passes'] for t in TT), pens=sum(t['pens'] for t in TT))


# ======================================================================== util
def panel(ax, x, y, w, h, a=1.0, fc=NAVY2, ec=BLUE, lw=2.0, rs=22, z=3):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={rs}',
                 fc=fc, ec=ec, lw=lw, alpha=clamp01(a), zorder=z))

def tlogo_img(ax, key, cx, cy, size, alpha=1.0, z=8):
    img(ax, TLOGO[key], cx, cy, height=size, alpha=alpha, z=z)

def pitch_heat(ax, P, key, alpha=1.0, z=4):
    g = TOUCH_HEAT[key]
    ax.imshow(g, extent=[P.x0, P.x0 + P.w, P.y0 + P.h, P.y0], cmap=HEAT,
              vmin=0, vmax=1, alpha=clamp01(alpha), zorder=z, interpolation='bilinear',
              aspect='auto')

def counter(v, p, fmt='{:.0f}'):
    return fmt.format(v * smoother(p))

def trail_particles(ax, t, n=46, seed=7, color=WHITE, alpha=1.0):
    rng = np.random.default_rng(seed)
    px = rng.uniform(0, W, n); py = rng.uniform(0, H, n)
    spd = rng.uniform(18, 60, n); siz = rng.uniform(2, 6, n)
    cols = [color if rng.random() > 0.42 else RED for _ in range(n)]
    for i in range(n):
        yy = (py[i] - spd[i] * t) % (H + 200) - 100
        a = (0.25 + 0.5 * abs(np.sin(t * 0.7 + i))) * alpha
        ax.add_patch(Circle((px[i], yy), siz[i], color=cols[i], alpha=clamp01(a), zorder=1))


# ======================================================================== INTRO
def s_intro(ax, t, dur):
    bg(ax, NAVY)
    vgrad(ax, NAVY3, NAVY, 0, H, 0.9, 0.2, z=-60)
    trail_particles(ax, t, alpha=ease_out(seg(t, 0.0, 1.2)) * (1 - seg(t, dur - 0.6, dur)))
    # hero portrait — Ken Burns slow zoom + rise
    p = ease_out(seg(t, 0.0, 1.4))
    zoom = 1.02 + 0.06 * smooth(t / dur)
    hh = 1500 * zoom
    cy = H * 0.62 - 30 * smooth(t / dur)
    img(ax, KANE_HERO, W / 2, cy, height=hh, alpha=p, z=5, anchor='center')
    vgrad(ax, NAVY, NAVY, 0, 560, 1.0, 0.0, z=6)           # top scrim for title
    vgrad(ax, NAVY, NAVY, 0, 700, 0.55, 0.0, z=6)          # softer extension
    vgrad(ax, NAVY, NAVY, H - 560, H, 0.0, 0.97, z=6)      # bottom scrim
    # title
    a1 = appear(t, 0.7, 0.7)
    sx = -60 * (1 - ease_out(seg(t, 0.7, 1.4)))
    text(ax, W / 2 + sx, 340, 'HARRY KANE', 112, BLACK, WHITE, alpha=a1)
    ax.add_patch(Rectangle((W / 2 - 230, 408), 460 * ease_out(seg(t, 1.1, 1.8)), 7,
                 color=RED, alpha=a1, zorder=11))
    text(ax, W / 2, 470, "THE EVOLUTION OF ENGLAND'S No. 9", 40, DIN, LBLUE,
         alpha=appear(t, 1.3, 0.6))
    # 2018 -> 2024 lower band
    a3 = appear(t, 2.2, 0.7)
    text(ax, W / 2 - 90, H - 360, '2018', 96, DIN, WHITE, alpha=a3, ha='right')
    text(ax, W / 2 + 90, H - 360, '2024', 96, DIN, RED, alpha=a3, ha='left')
    arrow(ax, W / 2, H - 360, 96, GREY, alpha=a3, lw=9)
    text(ax, W / 2, H - 285, 'STATSBOMB EVENT DATA  ·  FOUR TOURNAMENTS', 28, BODYB, GREY,
         alpha=appear(t, 2.6, 0.6))
    vignette(ax, 0.5)
    flash(ax, ease_in(seg(t, dur - 0.45, dur)))   # build to flash cut


# ======================================================================== S1 goals/90
def s_goals90(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 1, 'GOAL EVOLUTION', t, 'GOALS PER 90 ACROSS TOURNAMENTS')
    # chart frame
    cx0, cy0, cw, ch = 130, 760, 820, 720
    vals = [T[k]['g90'] for k in KEYS]
    vmax = 1.2
    def X(i): return cx0 + i * (cw / 3)
    def Y(v): return cy0 + ch - (v / vmax) * ch
    # gridlines
    for gv in [0.25, 0.5, 0.75, 1.0]:
        a = appear(t, 0.3, 0.5)
        ax.plot([cx0, cx0 + cw], [Y(gv), Y(gv)], color=NAVY3, lw=1.5, alpha=a, zorder=3)
        text(ax, cx0 - 22, Y(gv), f'{gv:.2f}', 26, DIN, GREY, alpha=a, ha='right')
    # animated line drawing
    prog = smoother(seg(t, 0.5, 3.2))
    pts = [(X(i), Y(v)) for i, v in enumerate(vals)]
    drawn = prog * 3
    segpts = [pts[0]]
    for i in range(1, 4):
        if drawn >= i:
            segpts.append(pts[i])
        elif drawn > i - 1:
            f = drawn - (i - 1)
            x = pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f
            y = pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f
            segpts.append((x, y)); break
    xs = [p[0] for p in segpts]; ys = [p[1] for p in segpts]
    # area fill under line
    if len(xs) > 1:
        ax.fill_between(xs, ys, cy0 + ch, color=BLUE, alpha=0.18, zorder=4)
        ax.plot(xs, ys, color=LBLUE, lw=7, alpha=0.95, zorder=6, solid_capstyle='round')
    # nodes + values + logos
    for i, k in enumerate(KEYS):
        na = appear(t, 0.6 + i * 0.55, 0.45)
        if na <= 0: continue
        x, y = X(i), Y(vals[i])
        col = RED if i in (0,) else (RED if vals[i] == max(vals) else WHITE)
        ax.add_patch(Circle((x, y), 16 + 6 * np.sin(t * 3 + i), color=RED, alpha=0.25 * na, zorder=7))
        ax.add_patch(Circle((x, y), 13, color=WHITE, ec=RED, lw=4, alpha=na, zorder=8))
        # value counts up individually
        cp = seg(t, 0.6 + i * 0.55, 1.2 + i * 0.55)
        text(ax, x, y - 52, f'{vals[i] * smoother(cp):.2f}', 60, BLACK,
             RED if vals[i] == max(vals) else WHITE, alpha=na)
        tlogo_img(ax, k, x, cy0 + ch + 70, 86, alpha=na)
        text(ax, x, cy0 + ch + 140, YEAR[k], 34, DIN, GREY, alpha=na)
    # trend arrow / takeaway
    da = appear(t, 3.4, 0.6)
    text(ax, W / 2, 690, '−59%  PEAK-TO-PRESENT', 30, DIN, RED, alpha=da)
    qa = appear(t, 4.4, 0.7)
    panel(ax, 90, H - 300, W - 180, 150, a=qa * 0.96)
    text(ax, W / 2, H - 250, 'HAS KANE BECOME', 40, DIN, WHITE, alpha=qa)
    text(ax, W / 2, H - 198, 'LESS OF A PURE SCORER?', 40, DIN, RED, alpha=qa)


# ======================================================================== S2 xG vs Goals
def s_xg(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 2, 'EXPECTED vs ACTUAL', t, 'GOALS MINUS xG — FINISHER OR BENEFICIARY?')
    cx0, cy0, cw, ch = 120, 720, 840, 700
    gw = cw / 4
    gmax = 7.5
    def Y(v): return cy0 + ch - (v / gmax) * ch
    ax.plot([cx0, cx0 + cw], [cy0 + ch, cy0 + ch], color=NAVY3, lw=2, zorder=3)
    for i, k in enumerate(KEYS):
        d = T[k]
        ga = appear(t, 0.5 + i * 0.5, 0.5)
        if ga <= 0: continue
        bx = cx0 + i * gw + gw / 2
        gp = smoother(seg(t, 0.6 + i * 0.5, 1.6 + i * 0.5))
        bw = 76
        # xG bar (blue) behind, goals (red) front
        for j, (val, col, dx) in enumerate([(d['xg'], BLUE, -bw/2-6), (d['goals'], RED, bw/2+6)]):
            yb = cy0 + ch
            yt = cy0 + ch - (val / gmax) * ch * gp
            ax.add_patch(Rectangle((bx + dx - bw / 2, yt), bw, yb - yt, color=col, alpha=ga, zorder=6))
            text(ax, bx + dx, yt - 26, f'{val * gp:.1f}' if col == BLUE else f'{int(round(val*gp))}',
                 44, BLACK, col if col == RED else LBLUE, alpha=ga)
        # diff badge
        diff = d['g_minus_xg']
        dcol = RED if diff >= 0 else LBLUE
        sign = '+' if diff >= 0 else '−'
        db = appear(t, 1.4 + i * 0.5, 0.5)
        text(ax, bx, cy0 - 40, f'{sign}{abs(diff):.1f}', 40, DIN, dcol, alpha=db)
        tlogo_img(ax, k, bx, cy0 + ch + 64, 78, alpha=ga)
        text(ax, bx, cy0 + ch + 128, YEAR[k], 30, DIN, GREY, alpha=ga)
    # legend
    la = appear(t, 0.6, 0.5)
    ax.add_patch(Rectangle((cx0, cy0 - 96), 34, 34, color=BLUE, alpha=la, zorder=8))
    text(ax, cx0 + 50, cy0 - 79, 'EXPECTED  (xG)', 30, DIN, LBLUE, alpha=la, ha='left')
    ax.add_patch(Rectangle((cx0 + 320, cy0 - 96), 34, 34, color=RED, alpha=la, zorder=8))
    text(ax, cx0 + 370, cy0 - 79, 'ACTUAL  (GOALS)', 30, DIN, WHITE, alpha=la, ha='left')
    # cumulative headline
    ca = appear(t, 3.2, 0.7)
    diff = round(CAR['goals'] - CAR['xg'], 1)
    panel(ax, 90, H - 330, W - 180, 200, a=ca * 0.96)
    cp = seg(t, 3.2, 4.4)
    text(ax, W / 2, H - 268, f"{int(round(CAR['goals']*smoother(cp)))} GOALS   ·   {CAR['xg']*smoother(cp):.1f} xG",
         44, DIN, WHITE, alpha=ca)
    text(ax, W / 2, H - 185, f'+{diff:.1f} GOALS ABOVE EXPECTED', 56, BLACK, RED, alpha=appear(t, 4.0, 0.6))


# ======================================================================== S3 finishing zones
def s_zones(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 3, 'WHERE HE SCORES', t, 'FINISHING ZONES — GOAL LOCATIONS')
    P = Pitch(190, 470, 700, 760, half=True)
    pa = appear(t, 0.3, 0.6)
    P.draw(ax, alpha=pa)
    # which tournament currently shown (cycle through 4)
    cyc = 1.7
    span = cyc * 4
    local = (t - 0.6) % span if t > 0.6 else 0
    idx = int(min(max((t - 0.6), 0) // cyc, 3))
    k = KEYS[idx]
    kp = seg(t, 0.6 + idx * cyc, 0.6 + idx * cyc + 0.4)
    # goal dots pulse in
    goals = GOALS_BY_T[k]
    for j, g in enumerate(goals):
        x, y = P.T(g['x'], g['y'])
        gp = seg(t, 0.6 + idx * cyc + 0.1 + j * 0.05, 0.6 + idx * cyc + 0.5 + j * 0.05)
        if gp <= 0: continue
        pulse = 1 + 0.4 * np.sin(t * 5 + j)
        col = LBLUE if g['pen'] else RED
        ax.add_patch(Circle((x, y), 26 * pulse, color=col, alpha=0.18 * gp, zorder=7))
        ax.add_patch(Circle((x, y), 15, color=col, ec=WHITE, lw=3, alpha=gp, zorder=8))
    # header for current tournament
    tlogo_img(ax, k, 150, 360, 120, alpha=appear(t, 0.6 + idx * cyc, 0.3))
    text(ax, 250, 340, LABEL[k], 46, DIN, WHITE, alpha=appear(t, 0.6 + idx * cyc, 0.3), ha='left')
    text(ax, 250, 392, f"{T[k]['goals']} GOALS  ·  {T[k]['pens']} PEN", 30, BODYB, LBLUE,
         alpha=appear(t, 0.6 + idx * cyc, 0.3), ha='left')
    # legend
    la = appear(t, 0.6, 0.5)
    ax.add_patch(Circle((300, 1250), 13, color=RED, ec=WHITE, lw=2, alpha=la, zorder=9))
    text(ax, 326, 1250, 'OPEN PLAY', 28, DIN, WHITE, alpha=la, ha='left')
    ax.add_patch(Circle((600, 1250), 13, color=LBLUE, ec=WHITE, lw=2, alpha=la, zorder=9))
    text(ax, 626, 1250, 'PENALTY', 28, DIN, LBLUE, alpha=la, ha='left')
    # zone stats
    z = T[k]['zones']; tot = max(sum(z.values()), 1)
    stats = [('6-YARD BOX', z['six']), ('PENALTY AREA', z['box']), ('OUTSIDE BOX', z['out'])]
    by = 1320
    for j, (lab, v) in enumerate(stats):
        xx = 200 + j * 240
        text(ax, xx, by, f'{round(100*v/tot)}%', 64, BLACK, RED if v == max(s[1] for s in stats) else WHITE,
             alpha=pa, ha='center')
        text(ax, xx, by + 56, lab, 26, DIN, GREY, alpha=pa, ha='center')
    qa = appear(t, dur - 2.0, 0.7)
    text(ax, W / 2, H - 230, "KANE'S FINISHING MAP", 42, DIN, WHITE, alpha=qa)
    text(ax, W / 2, H - 178, 'EVOLVED DRAMATICALLY', 42, DIN, RED, alpha=qa)


# ======================================================================== S4 penalty donut
def s_pen(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 4, 'PENALTY DEPENDENCY', t, 'HOW MANY GOALS CAME FROM THE SPOT?')
    cx, cy, r = W / 2, 820, 300
    pens = CAR['pens']; total = CAR['goals']; openp = total - pens
    pen_frac = pens / total
    fillp = smoother(seg(t, 0.5, 2.4))
    ax.add_patch(Circle((cx, cy), r, fc=NAVY2, ec=NAVY3, lw=2, zorder=3))
    # open play (blue) then penalties (red)
    start = 90
    ang_open = 360 * (openp / total) * fillp
    ax.add_patch(Wedge((cx, cy), r, start, start + ang_open, width=88, fc=BLUE, alpha=appear(t,0.5,0.4), zorder=5))
    ax.add_patch(Wedge((cx, cy), r, start + ang_open, start + 360 * fillp, width=88, fc=RED,
                 alpha=appear(t, 0.5, 0.4), zorder=5))
    ax.add_patch(Circle((cx, cy), r - 88, fc=NAVY, zorder=6))
    cp = seg(t, 0.5, 2.2)
    text(ax, cx, cy - 30, f'{round(100*pen_frac*smoother(cp))}%', 132, BLACK, RED, alpha=appear(t,0.8,0.4))
    text(ax, cx, cy + 70, 'FROM PENALTIES', 34, DIN, WHITE, alpha=appear(t, 1.0, 0.5))
    # legend counts
    la = appear(t, 1.4, 0.6)
    ax.add_patch(Circle((cx - 230, cy + 470), 18, color=RED, alpha=la, zorder=8))
    text(ax, cx - 200, cy + 470, f'{pens} PENALTY', 34, DIN, WHITE, alpha=la, ha='left')
    ax.add_patch(Circle((cx + 30, cy + 470), 18, color=BLUE, alpha=la, zorder=8))
    text(ax, cx + 60, cy + 470, f'{openp} OPEN PLAY', 34, DIN, LBLUE, alpha=la, ha='left')
    # per-tournament mini split
    ma = appear(t, 2.6, 0.6)
    by = cy + 600
    text(ax, W/2, by - 50, 'PENALTY SHARE BY TOURNAMENT', 28, DIN, GREY, alpha=ma)
    for i, k in enumerate(KEYS):
        d = T[k]; share = d['pen_pct'] / 100
        xx = 175 + i * 245
        bh = 150
        ax.add_patch(Rectangle((xx - 46, by + bh), 92, -bh * appear(t, 2.7 + i*0.15, 0.4), color=BLUE, alpha=ma, zorder=6))
        ax.add_patch(Rectangle((xx - 46, by + bh), 92, -bh * share * appear(t, 2.7 + i*0.15, 0.4), color=RED, alpha=ma, zorder=7))
        text(ax, xx, by + bh + 44, f'{round(d["pen_pct"])}%', 38, BLACK,
             RED if d['pen_pct'] >= 50 else WHITE, alpha=ma)
        text(ax, xx, by + bh + 90, YEAR[k], 26, DIN, GREY, alpha=ma)
    # dramatic zoom note when >30%
    if pen_frac > 0.30:
        za = appear(t, 3.4, 0.6) * (0.6 + 0.4*abs(np.sin(t*3)))
        text(ax, W/2, 560, 'HEAVY SPOT-KICK RELIANCE', 30, DIN, RED, alpha=za)


# ======================================================================== S5 playmaking
def s_play(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 5, 'THE CREATOR', t, 'ASSISTS · KEY PASSES · PROGRESSIVE PASSES')
    cx0, cy0, cw, ch = 120, 740, 840, 660
    groups = [('ASSISTS', 'assists', RED, 4), ('KEY PASSES', 'key_passes', LBLUE, 9),
              ('PROG. PASSES', 'prog_passes', WHITE, 22)]
    gh = ch / 3
    for gi, (lab, fld, col, vmax) in enumerate(groups):
        gy = cy0 + gi * gh + 26
        text(ax, cx0, gy - 4, lab, 30, DIN, col, alpha=appear(t, 0.3 + gi*0.2, 0.5), ha='left', va='center')
        x0, sp, bw = cx0 + 250, 168, 92
        for i, k in enumerate(KEYS):
            v = T[k][fld]
            ba = appear(t, 0.5 + gi * 0.25 + i * 0.08, 0.5)
            bp = smoother(seg(t, 0.6 + gi * 0.25 + i * 0.08, 1.5 + gi*0.25 + i*0.08))
            x = x0 + i * sp
            fillw = min(bw * (v / vmax) * bp, bw)
            ax.add_patch(Rectangle((x, gy - 26), bw, 52, fc=NAVY2, ec=NAVY3, lw=1, alpha=ba*0.5, zorder=4))
            ax.add_patch(Rectangle((x, gy - 26), fillw, 52, color=col, alpha=ba, zorder=5))
            text(ax, x + bw + 12, gy, f'{int(round(v*bp))}', 36, BLACK, col, alpha=ba, ha='left', z=12)
            if gi == 0:
                text(ax, x + bw/2, cy0 - 26, YEAR[k], 28, DIN, GREY, alpha=appear(t,0.4,0.5))
    qa = appear(t, 3.6, 0.7)
    panel(ax, 90, H - 470, W - 180, 150, a=qa*0.96)
    text(ax, W/2, H - 420, 'FROM FINISHER', 40, DIN, WHITE, alpha=qa)
    text(ax, W/2, H - 368, 'TO CREATOR', 40, DIN, RED, alpha=qa)
    # career creation totals
    ta = appear(t, 4.2, 0.6)
    text(ax, W/2, H - 250, f"{CAR['kp']} KEY PASSES   ·   {CAR['pp']} PROGRESSIVE PASSES",
         32, DIN, LBLUE, alpha=ta)


# ======================================================================== S6 touch geography
def s_touch(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 6, 'TOUCH GEOGRAPHY', t, 'FROM FINISHER TO FACILITATOR')
    P = Pitch(240, 430, 600, 980, half=False)
    pa = appear(t, 0.3, 0.6)
    P.draw(ax, alpha=pa, lw=2.2)
    # cycle tournaments with crossfade heatmaps
    cyc = 2.0
    idxf = max((t - 0.6), 0) / cyc
    idx = int(min(idxf, 3))
    nxt = min(idx + 1, 3)
    fade = clamp01((idxf - idx))
    if t > 0.6:
        pitch_heat(ax, P, KEYS[idx], alpha=(1 - fade) * pa)
        if nxt != idx:
            pitch_heat(ax, P, KEYS[nxt], alpha=fade * pa)
    k = KEYS[idx if fade < 0.5 else nxt]
    d = T[k]
    # average position marker
    ax_, ay_ = P.T(d['avg_x'], d['avg_y'])
    mp = appear(t, 0.8, 0.5)
    ax.add_patch(Circle((ax_, ay_), 30 + 8*np.sin(t*3), color=WHITE, alpha=0.18*mp, zorder=9))
    ax.add_patch(Circle((ax_, ay_), 18, fc=RED, ec=WHITE, lw=4, alpha=mp, zorder=10))
    # header
    ha = appear(t, 0.6, 0.3)
    tlogo_img(ax, k, 150, 360, 110, alpha=ha)
    text(ax, 250, 360, LABEL[k], 44, DIN, WHITE, alpha=ha, ha='left')
    # avg position readout + thirds
    text(ax, W/2, H - 360, f"AVG POSITION  ({d['avg_x']:.0f}, {d['avg_y']:.0f})",
         34, DIN, WHITE, alpha=pa)
    thirds = [('DEFENSIVE', d['third_def_pct'], GREY), ('MIDFIELD', d['third_mid_pct'], LBLUE),
              ('FINAL THIRD', d['third_fin_pct'], RED)]
    text(ax, W/2, H - 330, 'TOUCHES BY THIRD', 26, DIN, GREY, alpha=pa)
    bx = 150; bw = W - 300; xacc = bx
    for lab, pct, col in thirds:
        seglen = bw * pct / 100
        ax.add_patch(Rectangle((xacc, H - 300), seglen, 56, color=col, alpha=pa, zorder=6))
        if pct > 10:
            text(ax, xacc + seglen/2, H - 272, f'{pct:.0f}%', 30, BLACK, WHITE, alpha=pa, z=12)
        xacc += seglen
    # unambiguous legend naming each segment
    lx = bx
    for lab, pct, col in thirds:
        ax.add_patch(Circle((lx + 9, H - 218), 9, color=col, alpha=pa, zorder=8))
        text(ax, lx + 26, H - 218, f'{lab}  {pct:.0f}%', 24, DIN,
             WHITE if col != GREY else GREY, alpha=pa, ha='left')
        lx += 290
    # drop indicator
    da = appear(t, dur - 1.6, 0.6)
    text(ax, W/2, H - 150, 'AVG TOUCH FALLS  82  TO  79   ·   DROPPING DEEPER', 28, DIN, RED, alpha=da)


# ======================================================================== S7 retention KPIs
def s_kpi(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 7, 'BALL RETENTION', t, 'CONTROL UNDER PRESSURE — CAREER TOURNAMENTS')
    # aggregate
    npass = sum(t_['n_passes'] for t_ in TT);
    cpass = sum(t_['n_passes'] * t_['pass_pct']/100 for t_ in TT)
    pass_pct = round(100*cpass/npass, 1)
    ndr = sum(t_['n_drib'] for t_ in TT);
    cdr = sum(t_['n_drib'] * t_['drib_pct']/100 for t_ in TT)
    drib_pct = round(100*cdr/max(ndr,1), 1)
    recv = sum(t_['receipts'] for t_ in TT)
    carries = sum(t_['carries'] for t_ in TT)
    cards = [
        ('PASS COMPLETION', pass_pct, '%', RED),
        ('SUCCESSFUL DRIBBLES', drib_pct, '%', LBLUE),
        ('BALL RECEIPTS', recv, '', WHITE),
        ('CARRIES', carries, '', LBLUE),
    ]
    gx, gy, gw, gh = 110, 560, (W - 220 - 40) / 2, 380
    for i, (lab, val, unit, col) in enumerate(cards):
        r, c = divmod(i, 2)
        x = gx + c * (gw + 40); y = gy + r * (gh + 40)
        ca = appear(t, 0.3 + i * 0.2, 0.5)
        panel(ax, x, y, gw, gh, a=ca, ec=col, lw=2.4)
        cp = seg(t, 0.4 + i * 0.2, 1.6 + i * 0.2)
        if unit == '%':
            disp = f'{val * smoother(cp):.0f}'
        else:
            disp = f'{int(round(val * smoother(cp)))}'
        text(ax, x + gw/2, y + gh/2 - 6, disp + unit, 120, BLACK, col, alpha=ca)
        text(ax, x + gw/2, y + gh - 56, lab, 30, DIN, WHITE, alpha=ca)
    qa = appear(t, 2.6, 0.7)
    text(ax, W/2, H - 230, 'A No. 9 WHO KEEPS THE BALL', 40, DIN, WHITE, alpha=qa)
    text(ax, W/2, H - 178, 'LIKE A MIDFIELDER', 40, DIN, RED, alpha=qa)


# ======================================================================== S9 drop-deep impact
def s_drop(ax, t, dur):
    bg(ax, NAVY)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    section_tag(ax, 8, 'DROP-DEEP IMPACT', t, 'WHAT HAPPENS WHEN KANE LEAVES THE BOX?')
    # split screen: left classic #9, right drop-deep facilitator
    midx = W/2
    ax.plot([midx, midx], [430, 1330], color=NAVY3, lw=2, alpha=appear(t,0.3,0.5), zorder=3)
    PL = Pitch(70, 470, 440, 820, half=False)
    PR = Pitch(W/2 + 30, 470, 440, 820, half=False)
    pa = appear(t, 0.3, 0.6)
    PL.draw(ax, alpha=pa, lw=1.8); PR.draw(ax, alpha=pa, lw=1.8)
    text(ax, PL.x0 + PL.w/2, 430, 'KANE IN THE BOX', 30, DIN, GREY, alpha=pa)
    text(ax, PR.x0 + PR.w/2, 430, 'KANE DROPS DEEP', 30, DIN, RED, alpha=pa)
    # LEFT: Kane high (red) + static front line
    kx, ky = PL.T(112, 40)
    ax.add_patch(Circle((kx, ky), 18, fc=RED, ec=WHITE, lw=3, alpha=pa, zorder=10))
    for yy in (24, 56):
        sx, sy = PL.T(98, yy)
        ax.add_patch(Circle((sx, sy), 12, fc=BLUE, ec=WHITE, lw=2, alpha=pa, zorder=9))
    # RIGHT: Kane deep + runners beyond + arrows
    rp = smoother(seg(t, 0.8, 2.6))
    dkx, dky = PR.T(78, 40)
    ax.add_patch(Circle((dkx, dky), 16+6*np.sin(t*3), color=RED, alpha=0.2*pa, zorder=8))
    ax.add_patch(Circle((dkx, dky), 18, fc=RED, ec=WHITE, lw=3, alpha=pa, zorder=10))
    runners = [(108, 22), (114, 40), (108, 58)]
    starts = [(96, 26), (98, 40), (96, 54)]
    for (ex, ey), (sx0, sy0) in zip(runners, starts):
        ax0, ay0 = PR.T(sx0, sy0)
        ax1 = ax0 + (PR.T(ex, ey)[0] - ax0) * rp
        ay1 = ay0 + (PR.T(ex, ey)[1] - ay0) * rp
        ax.add_patch(FancyArrow(ax0, ay0, ax1-ax0, ay1-ay0, width=3, head_width=20,
                     head_length=22, length_includes_head=True, color=LBLUE, alpha=pa*0.9, zorder=8))
        ax.add_patch(Circle((ax1, ay1), 11, fc=BLUE, ec=WHITE, lw=2, alpha=pa, zorder=9))
    # pass from deep Kane to central runner
    if rp > 0.1:
        tgt = PR.T(*runners[1]); tx = dkx + (tgt[0]-dkx)*rp; ty = dky + (tgt[1]-dky)*rp
        ax.add_patch(FancyArrow(dkx, dky, tx-dkx, ty-dky, width=2.5, head_width=18, head_length=20,
                     length_includes_head=True, color=RED, alpha=pa, zorder=11))
    # stat callouts
    sa = appear(t, 2.6, 0.7)
    panel(ax, 90, 1380, W - 180, 150, a=sa)
    text(ax, W/2, 1430, 'KANE DROPS — RUNNERS ATTACK THE SPACE', 32, DIN, WHITE, alpha=sa)
    text(ax, W/2, 1486, '64 PROGRESSIVE PASSES  ·  17 KEY PASSES', 30, DIN, LBLUE, alpha=sa)
    # off-ball pulse note
    pa2 = appear(t, 3.4, 0.6)
    text(ax, W/2, H - 240, 'HE VACATES THE BOX —', 40, DIN, WHITE, alpha=pa2)
    text(ax, W/2, H - 188, 'AND CREATES IT FOR OTHERS', 40, DIN, RED, alpha=pa2)


# ======================================================================== OUTRO
def s_outro(ax, t, dur):
    bg(ax, NAVY)
    vgrad(ax, NAVY3, NAVY, 0, H, 0.7, 0.1, z=-60)
    flash(ax, 1 - ease_out(seg(t, 0, 0.3)))
    # headline
    a1 = appear(t, 0.2, 0.6)
    text(ax, W/2, 250, 'HARRY KANE', 96, BLACK, WHITE, alpha=a1)
    text(ax, W/2, 330, 'STRIKER OR PLAYMAKER?', 40, DIN, RED, alpha=appear(t, 0.6, 0.6))
    # career summary card
    ca = appear(t, 1.0, 0.7)
    panel(ax, 90, 430, W - 180, 720, a=ca, ec=BLUE, lw=2.6)
    text(ax, W/2, 500, 'CAREER TOURNAMENT SUMMARY', 32, DIN, LBLUE, alpha=ca)
    text(ax, W/2, 540, '2018 — 2024  ·  26 MATCHES', 26, BODYB, GREY, alpha=ca)
    rows = [('GOALS', CAR['goals'], RED), ('ASSISTS', CAR['assists'], WHITE),
            ('EXPECTED GOALS (xG)', CAR['xg'], LBLUE), ('KEY PASSES', CAR['kp'], WHITE),
            ('PROGRESSIVE PASSES', CAR['pp'], LBLUE)]
    for i, (lab, val, col) in enumerate(rows):
        y = 620 + i * 100
        ra = appear(t, 1.2 + i * 0.18, 0.5)
        cp = seg(t, 1.3 + i*0.18, 2.2 + i*0.18)
        text(ax, 150, y, lab, 34, DIN, WHITE, alpha=ra, ha='left')
        disp = f'{val*smoother(cp):.1f}' if isinstance(val, float) else f'{int(round(val*smoother(cp)))}'
        text(ax, W - 150, y, disp, 64, BLACK, col, alpha=ra, ha='right')
        ax.plot([150, W-150], [y+42, y+42], color=NAVY3, lw=1.4, alpha=ra, zorder=5)
    # logo + CTA fade in
    la = appear(t, 3.4, 0.8)
    from reel_lib import CAC_LOGO
    img(ax, CAC_LOGO, W/2, 1340, width=520, alpha=la, z=20)
    text(ax, W/2, 1520, 'CALCIO ANALYTICS COMPANY', 40, DIN, WHITE, alpha=appear(t, 3.8, 0.6))
    text(ax, W/2, 1585, 'CALCIOAC.COM', 44, BLACK, RED, alpha=appear(t, 4.0, 0.6))
    cta = appear(t, 4.4, 0.7)
    chip(ax, W/2, 1700, 760, 96, 'FOLLOW CAC FOR ELITE FOOTBALL ANALYTICS', 30, fc=NAVY2, ec=BLUE)
    # gentle fade out at very end
    flash(ax, 0)
    if t > dur - 0.6:
        ax.add_patch(Rectangle((0, 0), W, H, color=NAVY, alpha=ease_in(seg(t, dur-0.6, dur)), zorder=210))


# ======================================================================== timeline
SCENES = [
    (s_intro,   6.5),
    (s_goals90, 8.5),
    (s_xg,      8.5),
    (s_zones,   8.0),
    (s_pen,     8.0),
    (s_play,    8.0),
    (s_touch,   9.5),
    (s_kpi,     6.5),
    (s_drop,    8.0),
    (s_outro,   8.5),
]
TOTAL = sum(d for _, d in SCENES)


# ======================================================================== audio
def build_audio(path, total, cuts):
    sr = 44100
    n = int(total * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)

    def add(sig, at):
        i = int(at * sr); j = min(i + len(sig), n)
        out[i:j] += sig[:j - i]

    # ambient pad: minor chord (A2,C3,E3,A3) slow swell
    chord = [55.0, 65.41, 82.41, 110.0]
    pad = np.zeros(n)
    for f in chord:
        pad += np.sin(2*np.pi*f*t) * (0.6/len(chord))
        pad += np.sin(2*np.pi*f*2*t) * (0.15/len(chord))
    trem = 0.85 + 0.15*np.sin(2*np.pi*0.12*t)
    swell = np.clip(t/4.0, 0, 1)
    out += pad * trem * swell * 0.16

    # riser into first drop (end of intro)
    drop = cuts[0]
    rt = np.linspace(0, 1, int(drop*sr))
    noise = np.random.default_rng(1).normal(0, 1, len(rt))
    riser = noise * (rt**2.5) * 0.18 + np.sin(2*np.pi*(200+600*rt**2)*rt/ (sr) *sr/ sr)*0  # noise sweep
    # simple rising tone
    riser += np.sin(2*np.pi*np.cumsum(120+300*rt**2)/sr) * (rt**3) * 0.12
    add(riser, 0)

    # kick pulse after drop (house-ish, 100 bpm)
    bpm = 100; beat = 60/bpm
    klen = int(0.28*sr)
    kt = np.arange(klen)/sr
    kenv = np.exp(-kt*16)
    kf = 110*np.exp(-kt*30) + 46
    kick = np.sin(2*np.pi*np.cumsum(kf)/sr) * kenv * 0.9
    b = drop
    while b < total - 0.1:
        add(kick, b); b += beat

    # off-beat hat (noise tick)
    hlen = int(0.05*sr); ht = np.arange(hlen)/sr
    hat = np.random.default_rng(3).normal(0,1,hlen) * np.exp(-ht*80) * 0.12
    b = drop + beat/2
    while b < total - 0.1:
        add(hat, b); b += beat

    # boom + reverse-swell on each section cut
    blen = int(1.0*sr); bt = np.arange(blen)/sr
    boom = np.sin(2*np.pi*(60*np.exp(-bt*8)+38))*np.exp(-bt*4)*0.7
    swlen = int(0.7*sr); swt = np.arange(swlen)/sr
    swell_noise = np.random.default_rng(5).normal(0,1,swlen)*(swt/swt[-1])**2*0.16
    for c in cuts:
        add(boom, c)
        add(swell_noise, max(c-0.7, 0))

    # master: gentle fade in/out + soft clip
    fade = np.ones(n)
    fi = int(0.3*sr); fo = int(0.8*sr)
    fade[:fi] = np.linspace(0,1,fi); fade[-fo:] = np.linspace(1,0,fo)
    out *= fade
    out = np.tanh(out*1.1)
    out = (out/np.max(np.abs(out)+1e-9))*0.92
    pcm = (out*32767).astype(np.int16)
    with wave.open(path, 'w') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    print(f'audio: {total:.1f}s -> {path}')


# ======================================================================== probe
def probe():
    os.makedirs('probe', exist_ok=True)
    fig, ax = make_canvas(1.0)
    offs = []
    acc = 0
    for fn, d in SCENES:
        offs.append((fn, d, acc)); acc += d
    for i, (fn, d, off) in enumerate(offs):
        reset(ax)
        lt = d * 0.62  # representative mid-late frame
        fn(ax, lt, d)
        logo(ax); footer(ax)
        from PIL import Image
        Image.fromarray(grab(fig)).save(f'probe/{i:02d}_{fn.__name__}.png')
        print('probe', fn.__name__)
    # contact sheet
    from PIL import Image
    ims = [Image.open(f'probe/{i:02d}_{fn.__name__}.png').resize((324, 576))
           for i, (fn, d, off) in enumerate(offs)]
    cols = 5; rows = (len(ims)+cols-1)//cols
    sheet = Image.new('RGB', (cols*324, rows*576), (0,0,32))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols)*324, (i//cols)*576))
    sheet.save('probe/_contact.png')
    print('wrote probe/_contact.png')


# ======================================================================== render
def render():
    out_mp4 = 'videos/kane_reel.mp4'
    os.makedirs('videos', exist_ok=True)
    tmp_video = 'videos/_silent.mp4'
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    pw, ph = int(W*SCALE), int(H*SCALE)
    cmd = [ffmpeg, '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{pw}x{ph}',
           '-r', str(FPS), '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'medium',
           '-crf', '16', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp_video]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fig, ax = make_canvas(SCALE)

    total_frames = int(TOTAL * FPS)
    cuts = []
    acc = 0
    for fn, d in SCENES[1:]:
        acc_prev = sum(dd for _, dd in SCENES[:SCENES.index((fn, d))])
        cuts.append(acc_prev)
    # compute scene offsets
    offs = []; acc = 0
    for fn, d in SCENES:
        offs.append((fn, d, acc)); acc += d

    import time
    t0 = time.time()
    for f in range(0, total_frames, STEP):
        gt = f / FPS
        # find scene
        for fn, d, off in offs:
            if gt < off + d or fn is offs[-1][0]:
                if gt < off + d:
                    cur = (fn, d, off); break
        else:
            cur = offs[-1]
        fn, d, off = cur
        lt = gt - off
        reset(ax)
        fn(ax, lt, d)
        logo(ax); footer(ax)
        frame = grab(fig)
        proc.stdin.write(frame.tobytes())
        if f % 60 == 0:
            el = time.time() - t0
            print(f'  frame {f}/{total_frames}  {gt:5.1f}s  {fn.__name__:12s}  {el:5.1f}s')
    proc.stdin.close(); proc.wait()
    print('video frames done')

    # audio
    build_audio('videos/_score.wav', TOTAL, cuts)
    cmd2 = [ffmpeg, '-y', '-i', tmp_video, '-i', 'videos/_score.wav',
            '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', out_mp4]
    subprocess.run(cmd2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(tmp_video)
    print(f'\nDONE -> {out_mp4}  ({TOTAL:.1f}s, {FPS}fps, {pw}x{ph})')


if __name__ == '__main__':
    if PROBE:
        probe()
    else:
        render()
