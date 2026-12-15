"""HealthOS icon: Midnight palette, a gauge arc (like the Food summary) around a heartbeat line."""
import math
import cairocffi as cairo
import numpy as np
import cv2
from PIL import Image

N = 1024
NAVY_TOP, NAVY_BOT = (0x10/255, 0x1b/255, 0x3a/255), (0x06/255, 0x0a/255, 0x16/255)
ICE, TEAL, INK, TRACK = (0x5c/255, 0xc8/255, 1.0), (0x3e/255, 0xe0/255, 0xb4/255), (0xee/255, 0xf3/255, 1.0), (0x1c/255, 0x25/255, 0x41/255)
C, R, W = (512, 512), 316, 66
A0, SWEEP, FILL = 135, 270, 0.74
PULSE = [(round(512+(x-512)*1.09), round(512+(y-512)*1.09)) for x, y in [(318, 548), (428, 548), (470, 462), (526, 640), (582, 388), (632, 548), (706, 548)]]


def surface():
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N)
    return s, cairo.Context(s)


def arr(s):
    a = np.frombuffer(s.get_data(), np.uint8).reshape(N, N, 4).copy()
    return a  # BGRA premultiplied


def draw_marks(ctx, glow=False):
    rad = math.radians
    # track
    if not glow:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(W)
        ctx.set_source_rgb(*TRACK)
        ctx.arc(*C, R, rad(A0), rad(A0 + SWEEP))
        ctx.stroke()
    # filled part, teal -> ice blue along the sweep
    a1 = A0 + SWEEP * FILL
    steps = 120
    ctx.set_line_cap(cairo.LINE_CAP_BUTT)
    ctx.set_line_width(W)
    for k in range(steps):
        t = k / (steps - 1)
        col = tuple(TEAL[i] + (ICE[i] - TEAL[i]) * t for i in range(3))
        ctx.set_source_rgb(*col)
        s0 = A0 + (a1 - A0) * k / steps
        s1 = A0 + (a1 - A0) * (k + 1) / steps + 0.3
        ctx.arc(*C, R, rad(s0), rad(s1))
        ctx.stroke()
    # round start cap and knob
    ctx.set_source_rgb(*TEAL)
    x0, y0 = C[0] + R * math.cos(rad(A0)), C[1] + R * math.sin(rad(A0))
    ctx.arc(x0, y0, W / 2, 0, 2 * math.pi); ctx.fill()
    xe, ye = C[0] + R * math.cos(rad(a1)), C[1] + R * math.sin(rad(a1))
    ctx.set_source_rgb(*ICE)
    ctx.arc(xe, ye, W * 0.62, 0, 2 * math.pi); ctx.fill()
    if not glow:
        ctx.set_source_rgb(*NAVY_BOT)
        ctx.arc(xe, ye, W * 0.26, 0, 2 * math.pi); ctx.fill()
    # heartbeat
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(54)
    ctx.set_source_rgb(*INK)
    ctx.move_to(*PULSE[0])
    for p in PULSE[1:]:
        ctx.line_to(*p)
    ctx.stroke()


def build():
    # background
    bg, ctx = surface()
    g = cairo.LinearGradient(0, 0, 0, N)
    g.add_color_stop_rgb(0, *NAVY_TOP); g.add_color_stop_rgb(1, *NAVY_BOT)
    ctx.set_source(g); ctx.paint()
    rg = cairo.RadialGradient(512, 470, 40, 512, 470, 520)
    rg.add_color_stop_rgba(0, *ICE, 0.20); rg.add_color_stop_rgba(1, *ICE, 0.0)
    ctx.set_source(rg); ctx.paint()
    base = arr(bg).astype(np.float32)

    # glow layer, blurred at quarter size
    gl, gctx = surface()
    draw_marks(gctx, glow=True)
    glow = arr(gl).astype(np.float32)
    small = cv2.resize(glow, (N // 4, N // 4), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 9)
    glow = cv2.resize(small, (N, N), interpolation=cv2.INTER_LINEAR) * 0.55

    # crisp marks
    mk, mctx = surface()
    draw_marks(mctx)
    marks = arr(mk).astype(np.float32)

    out = np.clip(base + glow, 0, 255)  # additive glow
    a = marks[..., 3:4] / 255.0
    out = marks + out * (1 - a)  # premultiplied over
    out = np.clip(out, 0, 255).astype(np.uint8)
    rgb = cv2.cvtColor(out, cv2.COLOR_BGRA2RGB)
    return Image.fromarray(rgb)


img = build()
img.resize((512, 512), Image.LANCZOS).save('/home/claude/lift15-app/icon4-512.png')
img.resize((512, 512), Image.LANCZOS).save('/home/claude/lift15-app/icon4-maskable-512.png')
img.resize((192, 192), Image.LANCZOS).save('/home/claude/lift15-app/icon4-192.png')
img.resize((180, 180), Image.LANCZOS).save('/home/claude/lift15-app/icon4-180.png')
print('ok')
