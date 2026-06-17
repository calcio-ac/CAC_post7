"""Rasterize the CAC logo (SVG paths -> transparent PNG) for the reel.

The logo is recoloured for a dark background: brackets in white, the central
frame in its brand green. Even-odd hole handled by supersampled point-in-poly.
Outputs assets/cac_logo.png.
"""
import os
import numpy as np
from matplotlib.path import Path as MPath
from PIL import Image

VIEW_W, VIEW_H = 868, 440
SS = 4  # supersample for antialiasing
WHITE = (255, 255, 255)
GREEN = (107, 219, 88)

# --- SVG sub-paths (M/L/Z), coords lifted straight from CAC logo.svg ---
LEFT = [(143, 67), (47, 161), (141, 256), (168, 230), (100, 161), (168, 93)]
RIGHT = [(741, 67), (716, 94), (783, 160), (716, 229), (742, 256), (836, 160)]
FRAME_OUT = [(208, 76), (208, 327), (247, 327), (247, 183), (249, 181), (635, 181),
             (637, 183), (637, 327), (675, 327), (675, 75)]
FRAME_HOLE = [(247, 116), (251, 113), (635, 113), (637, 115), (637, 141), (635, 143),
              (249, 143), (247, 141)]


def mask(coords, W, H):
    p = MPath(coords + [coords[0]], closed=True)
    xs, ys = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    pts = np.column_stack([xs.ravel(), ys.ravel()])
    return p.contains_points(pts).reshape(H, W)


def build():
    W, H = VIEW_W * SS, VIEW_H * SS
    sc = lambda c: [(x * SS, y * SS) for x, y in c]
    img = np.zeros((H, W, 4), dtype=np.uint8)

    frame = mask(sc(FRAME_OUT), W, H) & ~mask(sc(FRAME_HOLE), W, H)
    brackets = mask(sc(LEFT), W, H) | mask(sc(RIGHT), W, H)

    for m, col in ((frame, GREEN), (brackets, WHITE)):
        img[m, 0], img[m, 1], img[m, 2], img[m, 3] = col[0], col[1], col[2], 255

    im = Image.fromarray(img, 'RGBA').resize((VIEW_W * 2, VIEW_H * 2), Image.LANCZOS)
    os.makedirs('assets', exist_ok=True)
    im.save('assets/cac_logo.png')
    print('Wrote assets/cac_logo.png', im.size)


if __name__ == '__main__':
    build()
