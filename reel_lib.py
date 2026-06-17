"""Shared rendering infrastructure for the CAC Harry Kane evolution reel.

Pixel-space matplotlib canvas (1080x1920), brand palette + broadcast fonts,
easing, a vertical pitch mapper, precomputed KDE heatmaps and a stack of
drawing helpers used by the scene functions in make_video.py.
"""
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle, Circle, FancyArrow, Wedge, Polygon, FancyBboxPatch
import scipy.ndimage as ndi
from PIL import Image

# ---------------------------------------------------------------- canvas
W, H = 1080, 1920
DPI = 100
PT = 0.72  # data-units(px) -> points for text at this figure size

# ---------------------------------------------------------------- palette
NAVY   = '#000040'   # background / brand dark blue
NAVY2  = '#0B0B52'   # panel lift
NAVY3  = '#141466'   # panel lift brighter
BLUE   = '#2B57AC'   # charts
LBLUE  = '#5B86D6'   # light blue accents
RED    = '#EA1F29'   # highlight
WHITE  = '#FFFFFF'
GREY   = '#8C93B8'   # muted text / inactive
GREEN  = '#6BDB58'   # logo accent only

# ---------------------------------------------------------------- fonts
_F = '/System/Library/Fonts/'
_S = '/System/Library/Fonts/Supplemental/'
DIN   = fm.FontProperties(fname=_S + 'DIN Condensed Bold.ttf')   # headers / stats
BLACK = fm.FontProperties(fname=_S + 'Arial Black.ttf')          # heavy stats
IMPACT= fm.FontProperties(fname=_S + 'Impact.ttf')
BODY  = fm.FontProperties(fname=_F + 'Avenir Next.ttc')
BODYB = fm.FontProperties(fname=_F + 'Avenir Next.ttc', weight='bold')

# ---------------------------------------------------------------- data
DATA = json.load(open('web/kane.json'))
TT = sorted(DATA['tournaments'], key=lambda t: t['order'])
LABEL = {'WC2018': 'WORLD CUP 2018', 'EURO2020': 'EURO 2020',
         'WC2022': 'WORLD CUP 2022', 'EURO2024': 'EURO 2024'}
YEAR = {'WC2018': '2018', 'EURO2020': '2020', 'WC2022': '2022', 'EURO2024': '2024'}
LOGO_FILE = {
    'WC2018': 'tournaments_fifa-world-cup-2018_3000x3000.football-logos.cc.png',
    'EURO2020': 'tournaments_uefa-euro-2020_3000x3000.football-logos.cc.png',
    'WC2022': 'tournaments_fifa-world-cup-2022_3000x3000.football-logos.cc.png',
    'EURO2024': 'tournaments_uefa-euro-2024_3000x3000.football-logos.cc.png',
}

# ---------------------------------------------------------------- images
def _load(path, max_w=None):
    im = Image.open(path).convert('RGBA')
    if max_w and im.width > max_w:                 # downsample big art once,
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    return np.asarray(im, dtype=np.float32) / 255.0  # so per-frame imshow is cheap

CAC_LOGO = _load('assets/cac_logo.png', max_w=620)        # shown <=520px
KANE_HERO = _load('harry-kane-england-national-football-team-uefa-england-english-footballers-uniqrenders.com.png', max_w=900)
KANE_RUN = _load('harry-kane-england-national-football-team-uefa-england-english-footballers-uniqrenders.com-2.png', max_w=900)
TLOGO = {k: _load(v, max_w=260) for k, v in LOGO_FILE.items()}  # shown <=120px

# ---------------------------------------------------------------- heat cmap
HEAT = LinearSegmentedColormap.from_list('cac_heat', [
    (0.00, (*to_rgb(NAVY), 0.0)),
    (0.18, (*to_rgb('#1B2C6B'), 0.55)),
    (0.45, (*to_rgb(BLUE), 0.85)),
    (0.72, (*to_rgb('#9B4FB0'), 0.95)),
    (1.00, (*to_rgb(RED), 1.0)),
])

# ---------------------------------------------------------------- easing
def clamp01(p): return 0.0 if p < 0 else (1.0 if p > 1 else p)
def smooth(p):  p = clamp01(p); return p * p * (3 - 2 * p)
def smoother(p):p = clamp01(p); return p * p * p * (p * (p * 6 - 15) + 10)
def ease_out(p):p = clamp01(p); return 1 - (1 - p) ** 3
def ease_in(p): p = clamp01(p); return p ** 3
def ease_back(p):
    p = clamp01(p); c = 1.70158
    return 1 + (c + 1) * (p - 1) ** 3 + c * (p - 1) ** 2

def seg(t, a, b):
    """progress 0..1 of window [a,b] at local time t."""
    return clamp01((t - a) / max(b - a, 1e-6))

def appear(t, a, dur=0.5):
    """0..1 ease-out fade-in starting at a."""
    return ease_out(seg(t, a, a + dur))

# ---------------------------------------------------------------- canvas setup
def make_canvas(scale=1.0):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI * scale)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(H, 0)  # y-down, top-left origin
    ax.axis('off')
    return fig, ax

def reset(ax):
    ax.cla(); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')

def grab(fig):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())
    return buf[:, :, :3].copy()

# ---------------------------------------------------------------- primitives
def bg(ax, color=NAVY):
    ax.add_patch(Rectangle((0, 0), W, H, color=color, zorder=-100))

def vgrad(ax, top_color, bot_color, y0=0, y1=H, alpha_top=1.0, alpha_bot=1.0, z=-50):
    """Vertical gradient strip via imshow."""
    tc, bc = np.array(to_rgb(top_color)), np.array(to_rgb(bot_color))
    n = 256
    f = np.linspace(0, 1, n)[:, None]
    rgb = tc[None, :] * (1 - f) + bc[None, :] * f
    a = (alpha_top * (1 - f[:, 0]) + alpha_bot * f[:, 0])[:, None]
    img = np.concatenate([rgb, a], axis=1).reshape(n, 1, 4)
    ax.imshow(img, extent=[0, W, y1, y0], aspect='auto', zorder=z, interpolation='bilinear')

def text(ax, x, y, s, px, fp=DIN, color=WHITE, alpha=1.0, ha='center', va='center',
         z=10, ls=None, alpha_clamp=True):
    if alpha_clamp:
        alpha = clamp01(alpha)
    if alpha <= 0.001:
        return None
    kw = {}
    if ls is not None:
        # letter-spacing via matplotlib not native; approximate by spacing chars
        s = (' ' * 0).join(s)
    t = ax.text(x, y, s, fontproperties=fp, fontsize=px * PT, color=color,
                alpha=alpha, ha=ha, va=va, zorder=z)
    return t

def img(ax, image, cx, cy, width=None, height=None, alpha=1.0, z=5, anchor='center'):
    """Place RGBA image. Provide width or height (px); aspect preserved."""
    h0, w0 = image.shape[:2]
    ar = w0 / h0
    if width is None and height is None:
        width = w0
    if width is None:
        width = height * ar
    if height is None:
        height = width / ar
    if anchor == 'center':
        x0, x1 = cx - width / 2, cx + width / 2
        y0, y1 = cy - height / 2, cy + height / 2
    elif anchor == 'top':
        x0, x1 = cx - width / 2, cx + width / 2
        y0, y1 = cy, cy + height
    elif anchor == 'bottom':
        x0, x1 = cx - width / 2, cx + width / 2
        y0, y1 = cy - height, cy
    im = image.copy()
    im[:, :, 3] = im[:, :, 3] * clamp01(alpha)
    ax.imshow(im, extent=[x0, x1, y1, y0], zorder=z, interpolation='bilinear', aspect='auto')

def logo(ax, alpha=0.9, width=270, margin=46):
    """CAC logo, top-right, persistent watermark."""
    h0, w0 = CAC_LOGO.shape[:2]
    height = width * h0 / w0
    img(ax, CAC_LOGO, W - margin - width / 2, margin + height / 2, width=width, alpha=alpha, z=60)

def footer(ax, alpha=1.0):
    text(ax, W / 2, H - 40, 'CALCIO ANALYTICS COMPANY   ·   CALCIOAC.COM',
         24, BODYB, GREY, alpha=0.55 * alpha, z=60)

def chip(ax, cx, cy, w, h, label, px=30, fc=NAVY2, ec=BLUE, tcolor=WHITE, alpha=1.0, fp=DIN):
    p = FancyBboxPatch((cx - w / 2, cy - h / 2), w, h,
                       boxstyle='round,pad=0,rounding_size=14',
                       fc=fc, ec=ec, lw=2.2, alpha=alpha, zorder=11)
    ax.add_patch(p)
    text(ax, cx, cy + 2, label, px, fp, tcolor, alpha=alpha, z=12)

def arrow(ax, x, y, length, color=GREY, alpha=1.0, lw=7, z=12):
    """Draw a clean horizontal arrow centred at (x,y), font-independent."""
    a = clamp01(alpha)
    if a <= 0.001:
        return
    x0, x1 = x - length / 2, x + length / 2
    ax.plot([x0, x1 - length * 0.28], [y, y], color=color, lw=lw, alpha=a,
            solid_capstyle='round', zorder=z)
    hl = length * 0.34; hw = length * 0.30
    ax.add_patch(Polygon([(x1, y), (x1 - hl, y - hw / 2), (x1 - hl, y + hw / 2)],
                 closed=True, color=color, alpha=a, zorder=z))

def flash(ax, a):
    if a > 0.001:
        ax.add_patch(Rectangle((0, 0), W, H, color=WHITE, alpha=clamp01(a), zorder=200))

def vignette(ax, alpha=0.55):
    """Soft dark corners for cinematic depth."""
    yy, xx = np.mgrid[0:180, 0:120]
    cx, cy = 60, 90
    r = np.sqrt(((xx - cx) / 60) ** 2 + ((yy - cy) / 90) ** 2)
    a = np.clip((r - 0.72) / 0.5, 0, 1) ** 1.6 * alpha
    rgba = np.zeros((180, 120, 4)); rgba[:, :, 3] = a
    ax.imshow(rgba, extent=[0, W, H, 0], zorder=55, interpolation='bilinear', aspect='auto')

def section_tag(ax, num, title, t, sub=None):
    """Top section header used across analytic scenes."""
    a = appear(t, 0.05, 0.5)
    sy = -120 * (1 - ease_out(seg(t, 0.05, 0.6)))
    text(ax, 70, 150 + sy, f'{num:02d}', 92, BLACK, RED, alpha=a, ha='left')
    ax.add_patch(Rectangle((70, 188 + sy), 150, 6, color=RED, alpha=a, zorder=11))
    text(ax, 240, 132 + sy, title, 58, DIN, WHITE, alpha=a, ha='left', va='center')
    if sub:
        text(ax, 240, 182 + sy, sub, 30, BODYB, LBLUE, alpha=a, ha='left', va='center')

# ---------------------------------------------------------------- pitch
class Pitch:
    """Vertical pitch (attack UP). StatsBomb 120x80 -> screen rect."""
    def __init__(self, x0, y0, w, h, half=False):
        self.x0, self.y0, self.w, self.h, self.half = x0, y0, w, h, half
        self.xlen = 60.0 if half else 120.0
        self.xoff = 60.0 if half else 0.0

    def T(self, px, py):
        # pitch_x (length, 0..120 toward goal) -> vertical; pitch_y (0..80) -> horizontal
        sx = self.x0 + (py / 80.0) * self.w
        sy = self.y0 + (1 - (px - self.xoff) / self.xlen) * self.h
        return sx, sy

    def draw(self, ax, lc=LBLUE, lw=2.0, alpha=1.0, fill=NAVY2, z=2):
        x0, y0, w, h = self.x0, self.y0, self.w, self.h
        ax.add_patch(Rectangle((x0, y0), w, h, fc=fill, ec=lc, lw=lw, alpha=alpha, zorder=z))
        line = dict(color=lc, lw=lw, alpha=alpha, zorder=z + 1, solid_capstyle='round')
        # goal-line box features (top = attacking goal)
        def box(px_lo, half_w, depth):
            xa, ya = self.T(px_lo, 40 - half_w)
            xb, yb = self.T(px_lo, 40 + half_w)
            ax.plot([xa, xb], [ya, yb], **line)
            xc, yc = self.T(120 - 0, 40 - half_w)  # not used
        # 18-yard box
        for hw, d in [(20.16, 18)]:
            p_line = 120 - d
            sx1, sy1 = self.T(p_line, 40 - hw); sx2, sy2 = self.T(p_line, 40 + hw)
            tx1, ty1 = self.T(120, 40 - hw); tx2, ty2 = self.T(120, 40 + hw)
            ax.plot([sx1, sx2], [sy1, sy2], **line)
            ax.plot([sx1, tx1], [sy1, ty1], **line)
            ax.plot([sx2, tx2], [sy2, ty2], **line)
        # 6-yard box
        hw, d = 9.16, 6
        p_line = 120 - d
        sx1, sy1 = self.T(p_line, 40 - hw); sx2, sy2 = self.T(p_line, 40 + hw)
        tx1, ty1 = self.T(120, 40 - hw); tx2, ty2 = self.T(120, 40 + hw)
        ax.plot([sx1, sx2], [sy1, sy2], **line)
        ax.plot([sx1, tx1], [sy1, ty1], **line)
        ax.plot([sx2, tx2], [sy2, ty2], **line)
        # penalty spot
        sx, sy = self.T(108, 40); ax.add_patch(Circle((sx, sy), 3, color=lc, alpha=alpha, zorder=z + 1))
        if not self.half:
            # halfway line + centre circle
            sx1, sy1 = self.T(60, 0); sx2, sy2 = self.T(60, 80)
            ax.plot([sx1, sx2], [sy1, sy2], **line)
            cx, cy = self.T(60, 40)
            rpix = (10 / 80.0) * self.w
            ax.add_patch(Circle((cx, cy), rpix, fill=False, ec=lc, lw=lw, alpha=alpha, zorder=z + 1))

def heat_grid(locs, half=False, sigma=2.6, nx=40, ny=60):
    """KDE-ish density over pitch coords -> normalised array oriented for imshow
    with extent [x0,x1,y1,y0] (goal at top)."""
    locs = np.array(locs, dtype=float).reshape(-1, 2)
    xlo = 60.0 if half else 0.0
    px = np.clip(locs[:, 0], xlo, 120); py = np.clip(locs[:, 1], 0, 80)
    Hh, _, _ = np.histogram2d(px, py, bins=[ny, nx], range=[[xlo, 120], [0, 80]])
    Hh = ndi.gaussian_filter(Hh, sigma=sigma)
    if Hh.max() > 0:
        Hh = Hh / Hh.max()
    # rows: pitch_x low..high (index0 = xlo). For goal-at-top we want high x at top
    Hh = Hh[::-1, :]            # flip so row0 = pitch_x=120 (goal)
    return Hh ** 0.78           # gamma to spread mid densities
