"""Draws one logged canvas frame (test/dom.js LOG) to a PNG, so that the stage can be looked at without a browser. An approximation: python3 raster.py ops.json out.png"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, S = (int(sys.argv[4]) if len(sys.argv) > 4 else 360), int(sys.argv[3]) if len(sys.argv) > 3 else 330, 2
def color(c, a=1.0):
    if isinstance(c, dict): c = c["stops"][-1][1]
    if c.startswith("#"): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (int(255 * a),)
    v = c[c.index("(") + 1:-1].split(","); return tuple(int(float(x)) for x in v[:3]) + (int(255 * a * (float(v[3]) if len(v) > 3 else 1)),)
img = np.zeros((H * S, W * S, 3), np.float32)
st, path = {"globalAlpha": 1, "lineWidth": 1, "font": "700 14px x", "textAlign": "left", "globalCompositeOperation": "source-over", "strokeStyle": "#fff", "fillStyle": "#fff"}, []
dash, clips = [], [None]
def blend(rgb, alpha, add=False):
    global img
    if clips[-1] is not None:
        x0, y0, x1, y1 = clips[-1]; m = np.zeros(alpha.shape, np.float32); m[max(0, y0):y1, max(0, x0):x1] = 1; alpha = alpha * m
    a = alpha[..., None]
    img = np.minimum(255, img + rgb * a) if add else img * (1 - a) + rgb * a
def shape(fn, c):
    layer = Image.new("L", (W * S, H * S), 0); fn(ImageDraw.Draw(layer)); col = np.array(c[:3], np.float32); blend(col[None, None], np.asarray(layer, np.float32) / 255 * c[3] / 255, st["globalCompositeOperation"] == "lighter")
T = lambda m, x, y: (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])
k = None
for op in json.load(open(sys.argv[1])):
    if op[0] == "=": st[op[1]] = op[2]; continue
    name, m, a = op[0], op[1], op[2:]; sc = math.hypot(m[0], m[1]) or 1
    if name == "beginPath": path = []
    elif name == "moveTo": path.append([T(m, *a)])
    elif name == "lineTo": (path[-1] if path else path.append([]) or path[-1]).append(T(m, *a))
    elif name == "closePath" and path: path[-1].append(path[-1][0])
    elif name == "arc":
        path.append([T(m, a[0] + a[2] * math.cos(a[3] + (a[4] - a[3]) * i / 40), a[1] + a[2] * math.sin(a[3] + (a[4] - a[3]) * i / 40)) for i in range(41)])
    elif name == "ellipse":
        path.append([T(m, a[0] + a[2] * math.cos(t), a[1] + a[3] * math.sin(t)) for t in [i * math.pi / 20 for i in range(41)]])
    elif name == "rect": path.append([T(m, a[0], a[1]), T(m, a[0] + a[2], a[1]), T(m, a[0] + a[2], a[1] + a[3]), T(m, a[0], a[1] + a[3])])
    elif name == "setLineDash": dash = a[0]
    elif name == "save": clips.append(clips[-1])
    elif name == "restore": clips.pop()
    elif name == "clip": p = path[-1]; clips[-1] = (int(p[0][0]), int(p[0][1]), int(p[2][0]), int(p[2][1]))
    elif name == "fill": shape(lambda d: [d.polygon(p, fill=255) for p in path if len(p) > 2], color(st["fillStyle"], st["globalAlpha"]))
    elif name == "stroke":
        def go(d):
            w = max(1, round(st["lineWidth"] * sc))
            for p in path:
                if dash:
                    for i in range(0, len(p) - 1, 2): d.line(p[i:i + 2], fill=255, width=w)
                else: d.line(p, fill=255, width=w, joint="curve")
        shape(go, color(st["strokeStyle"], st["globalAlpha"]))
    elif name in ("fillRect", "strokeRect"):
        p = [T(m, a[0], a[1]), T(m, a[0] + a[2], a[1] + a[3])]; g = st["fillStyle"]
        if name == "strokeRect": shape(lambda d: d.rectangle(p, outline=255, width=max(1, round(st["lineWidth"] * sc))), color(st["strokeStyle"], st["globalAlpha"]))
        elif isinstance(g, dict):
            yy, xx = np.mgrid[0:H * S, 0:W * S].astype(np.float32) / S; q = g["a"]
            t = np.clip((yy - q[1]) / max(q[3] - q[1], 1e-6), 0, 1) if g["kind"] == "lin" else np.clip((np.hypot(xx - q[0], yy - q[1]) - q[2]) / (q[5] - q[2]), 0, 1)
            c0, c1 = np.array(color(g["stops"][0][1]), np.float32), np.array(color(g["stops"][1][1]), np.float32)
            al = (c0[3] + (c1[3] - c0[3]) * t) / 255 * st["globalAlpha"]; rgb = c0[:3] + (c1[:3] - c0[:3]) * t[..., None] if g["kind"] == "lin" else np.broadcast_to(c0[:3], t.shape + (3,)); blend(rgb, al)
        else: shape(lambda d: d.rectangle(p, fill=255), color(g, st["globalAlpha"]))
    elif name == "drawImage" and a[0]["pix"]:
        n = int(math.sqrt(len(a[0]["pix"]) / 4)); src = Image.fromarray(np.array(a[0]["pix"], np.uint8).reshape(n, n, 4)); x, y, w, h = a[1:5]
        M = np.array([[m[0], m[2], m[4]], [m[1], m[3], m[5]], [0, 0, 1]]) @ np.array([[w / n, 0, x], [0, h / n, y], [0, 0, 1]]); I = np.linalg.inv(M)
        rgba = np.asarray(src, np.float32); rgba = np.dstack([rgba[..., :3] * rgba[..., 3:] / 255, rgba[..., 3]]); out = [np.asarray(Image.fromarray(rgba[..., c]).transform((W * S, H * S), Image.AFFINE, tuple(I[:2].ravel()), Image.BICUBIC)) for c in range(4)]
        al = np.clip(out[3], 0, 255) / 255; rgb = np.dstack(out[:3]) / np.maximum(al, 1e-3)[..., None]; blend(np.clip(rgb, 0, 255), al * st["globalAlpha"], st["globalCompositeOperation"] == "lighter")
    elif name in ("fillText", "strokeText"):
        size = float(st["font"].split("px")[0].split()[-1]); f = next((ImageFont.truetype(q, int(size * sc)) for q in ("/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf") if __import__("os").path.exists(q)), ImageFont.load_default()); X, Y = T(m, a[1], a[2]); an = {"center": "mm", "right": "rm", "left": "lm"}[st["textAlign"]]
        shape(lambda d: d.text((X, Y), a[0], font=f, fill=255, anchor=an, stroke_width=3 if name[0] == "s" else 0), color(st["strokeStyle" if name[0] == "s" else "fillStyle"], st["globalAlpha"]))
Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(sys.argv[2])
