"""Drawing helpers (cairo) shared by the video scenes."""
import math
import cairocffi as C
W, H, FPS = 1920, 1080, 30
rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
INK, SOFT, EM, GOLD, BAD, BG = map(rgb, "#F4F6F2 #C3D0C9 #22C98A #F0C24F #F0616D #0B100E".split())
sf = C.ImageSurface(C.FORMAT_RGB24, W, H); c = C.Context(sf); TAU = math.tau
cl = lambda x, a=0., b=1.: max(a, min(b, x)); ease = lambda x: 1 - (1 - cl(x)) ** 3
back = lambda x: 1 + 2.7 * (cl(x) - 1) ** 3 + 1.7 * (cl(x) - 1) ** 2
mix = lambda a, b, k: tuple(x + (y - x) * k for x, y in zip(a, b))
def src(col, a=1): c.set_source_rgba(*col, a)
def rr(x, y, w, h, r, col, a=1):
    if w <= 1 or h <= 1: return
    r = min(r, w / 2, h / 2); c.new_path(); c.arc(x+w-r, y+r, r, -TAU/4, 0); c.arc(x+w-r, y+h-r, r, 0, TAU/4); c.arc(x+r, y+h-r, r, TAU/4, TAU/2); c.arc(x+r, y+r, r, TAU/2, TAU*.75); c.close_path(); src(col, a); c.fill()
def el(x, y, rx, ry, col, a=1, rot=0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(rx, ry); c.new_path(); c.arc(0, 0, 1, 0, TAU); c.restore(); src(col, a); c.fill()
def line(pts, w, col, a=1):
    c.new_path(); c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.set_line_width(w); c.set_line_cap(C.LINE_CAP_ROUND); c.set_line_join(C.LINE_JOIN_ROUND); src(col, a); c.stroke()
def curve(p0, p1, p2, p3, w, col, a=1):
    c.new_path(); c.move_to(*p0); c.curve_to(*p1, *p2, *p3); c.set_line_width(w); c.set_line_cap(C.LINE_CAP_ROUND); src(col, a); c.stroke()
def text(x, y, s, size, col=INK, a=1, bold=True, al="l"):
    c.select_font_face("Inter", C.FONT_SLANT_NORMAL, C.FONT_WEIGHT_BOLD if bold else C.FONT_WEIGHT_NORMAL); c.set_font_size(size)
    w = c.text_extents(s)[4]; c.move_to(x - (w if al == "r" else w / 2 if al == "c" else 0), y); src(col, a); c.show_text(s); return w
