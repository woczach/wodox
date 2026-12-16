"""Draw the wodox PCB images in the README straight from the KiCad file.

Reads board outline, copper pours, tracks, vias, pads, holes and silkscreen
from a .kicad_pcb and writes pcb-front.png, pcb-back.png, pcb-layers.png and
pcb-detail.png. Needs pycairo; Pillow (optional) shrinks the PNGs.

usage: python3 docs/pcb/render_pcb.py outputs/pcbs/main_pcb.kicad_pcb docs/pcb
"""
import math
import os
import sys

import cairo


# ---------------------------------------------------------------- s-expr parse
def tokenize(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in ' \t\r\n':
            i += 1
        elif c in '()':
            yield c
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == '\\':
                    j += 1
                buf.append(text[j])
                j += 1
            yield ('s', ''.join(buf))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()':
                j += 1
            yield ('a', text[i:j])
            i = j


def parse(text):
    stack = [[]]
    for t in tokenize(text):
        if t == '(':
            stack.append([])
        elif t == ')':
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1])
    return stack[0][0]


def kids(node, head):
    return [c for c in node if isinstance(c, list) and c and c[0] == head]


def kid(node, head):
    for c in node:
        if isinstance(c, list) and c and c[0] == head:
            return c
    return None


def nums(node, head, default=None):
    k = kid(node, head)
    if k is None:
        return default
    out = []
    for v in k[1:]:
        if isinstance(v, str):
            try:
                out.append(float(v))
            except ValueError:
                pass
    return out


def layers_of(node):
    k = kid(node, 'layers')
    if k:
        return [v for v in k[1:] if isinstance(v, str)]
    k = kid(node, 'layer')
    return [k[1]] if k else []


def stroke_w(node, default=0.12):
    s = kid(node, 'stroke')
    if s:
        w = nums(s, 'width')
        if w:
            return w[0]
    w = nums(node, 'width')
    return w[0] if w else default


def is_filled(node):
    f = kid(node, 'fill')
    return bool(f) and len(f) > 1 and f[1] in ('yes', 'solid')


# ---------------------------------------------------------------- geometry
def rot(x, y, deg):
    """KiCad RotatePoint: y-down coordinates, positive angle = CCW on screen."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c + y * s, -x * s + y * c


def arc_points(p0, pm, p1, steps=24):
    (x1, y1), (x2, y2), (x3, y3) = p0, pm, p1
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-9:
        return [p0, p1]
    ux = ((x1 * x1 + y1 * y1) * (y2 - y3) + (x2 * x2 + y2 * y2) * (y3 - y1) + (x3 * x3 + y3 * y3) * (y1 - y2)) / d
    uy = ((x1 * x1 + y1 * y1) * (x3 - x2) + (x2 * x2 + y2 * y2) * (x1 - x3) + (x3 * x3 + y3 * y3) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a0 = math.atan2(y1 - uy, x1 - ux)
    am = math.atan2(y2 - uy, x2 - ux)
    a1 = math.atan2(y3 - uy, x3 - ux)

    def norm(a):
        return a % (2 * math.pi)

    sweep = norm(a1 - a0)
    if norm(am - a0) > sweep:  # mid point not on the CCW sweep: go the other way
        sweep -= 2 * math.pi
    return [(ux + r * math.cos(a0 + sweep * t / steps), uy + r * math.sin(a0 + sweep * t / steps)) for t in range(steps + 1)]


def bezier_points(pts, steps=24):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = pts
    out = []
    for i in range(steps + 1):
        t = i / steps
        m = 1 - t
        out.append((m ** 3 * x0 + 3 * m * m * t * x1 + 3 * m * t * t * x2 + t ** 3 * x3,
                    m ** 3 * y0 + 3 * m * m * t * y1 + 3 * m * t * t * y2 + t ** 3 * y3))
    return out


def chain(segments, tol=0.01):
    """Join open polylines into closed loops by matching end points."""
    segs = [list(s) for s in segments if len(s) >= 2]
    loops = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while changed:
            changed = False
            if math.dist(cur[0], cur[-1]) < tol and len(cur) > 2:
                break
            for i, s in enumerate(segs):
                if math.dist(cur[-1], s[0]) < tol:
                    cur += s[1:]
                elif math.dist(cur[-1], s[-1]) < tol:
                    cur += s[::-1][1:]
                elif math.dist(cur[0], s[-1]) < tol:
                    cur = s[:-1] + cur
                elif math.dist(cur[0], s[0]) < tol:
                    cur = s[::-1][:-1] + cur
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        loops.append(cur)
    return loops


# ---------------------------------------------------------------- board model
class Board:
    def __init__(self, root):
        self.tracks = []      # (layer, (x1,y1), (x2,y2), width)
        self.vias = []        # ((x,y), size, drill)
        self.zones = []       # (layer, [pts])
        self.pads = []        # dict
        self.graphics = []    # (layer, kind, data, width, filled)
        self.edge_open = []   # polylines on Edge.Cuts
        self.edge_closed = [] # closed loops on Edge.Cuts
        self.texts = []       # (layer, text, (x,y), angle, size)

        for s in kids(root, 'segment'):
            self.tracks.append((kid(s, 'layer')[1], tuple(nums(s, 'start')), tuple(nums(s, 'end')), nums(s, 'width')[0]))
        for a in kids(root, 'arc'):
            pts = arc_points(tuple(nums(a, 'start')), tuple(nums(a, 'mid')), tuple(nums(a, 'end')))
            for p, q in zip(pts, pts[1:]):
                self.tracks.append((kid(a, 'layer')[1], p, q, nums(a, 'width')[0]))
        for v in kids(root, 'via'):
            self.vias.append((tuple(nums(v, 'at')[:2]), nums(v, 'size')[0], nums(v, 'drill')[0]))
        for z in kids(root, 'zone'):
            for fp in kids(z, 'filled_polygon'):
                pts = [(float(xy[1]), float(xy[2])) for xy in kids(kid(fp, 'pts'), 'xy')]
                self.zones.append((kid(fp, 'layer')[1], pts))

        for g in root:
            if isinstance(g, list) and g and g[0].startswith('gr_'):
                self._graphic(g, lambda x, y: (x, y))

        for fp in kids(root, 'footprint'):
            at = nums(fp, 'at')
            fx, fy = at[0], at[1]
            fa = at[2] if len(at) > 2 else 0.0

            def tf(x, y, fx=fx, fy=fy, fa=fa):
                rx, ry = rot(x, y, fa)
                return fx + rx, fy + ry

            for g in fp:
                if isinstance(g, list) and g and g[0].startswith('fp_'):
                    self._graphic(g, tf)
            for p in kids(fp, 'pad'):
                self._pad(p, tf)

    def _graphic(self, g, tf):
        kind = g[0][3:]
        lays = layers_of(g)
        if not lays:
            return
        layer = lays[0]
        w = stroke_w(g)
        filled = is_filled(g)
        if kind == 'line':
            pts = [tf(*nums(g, 'start')), tf(*nums(g, 'end'))]
        elif kind == 'arc':
            pts = arc_points(tf(*nums(g, 'start')), tf(*nums(g, 'mid')), tf(*nums(g, 'end')))
        elif kind == 'curve':
            pts = bezier_points([tf(float(xy[1]), float(xy[2])) for xy in kids(kid(g, 'pts'), 'xy')])
        elif kind == 'poly':
            pts = [tf(float(xy[1]), float(xy[2])) for xy in kids(kid(g, 'pts'), 'xy')]
            pts.append(pts[0])
        elif kind == 'rect':
            (x1, y1), (x2, y2) = nums(g, 'start'), nums(g, 'end')
            pts = [tf(x1, y1), tf(x2, y1), tf(x2, y2), tf(x1, y2), tf(x1, y1)]
        elif kind == 'circle':
            cx, cy = nums(g, 'center')
            ex, ey = nums(g, 'end')
            r = math.hypot(ex - cx, ey - cy)
            pts = [tf(cx + r * math.cos(t / 48 * 2 * math.pi), cy + r * math.sin(t / 48 * 2 * math.pi)) for t in range(49)]
        elif kind == 'text':
            at = nums(g, 'at')
            eff = kid(g, 'effects')
            size = nums(kid(eff, 'font'), 'size', [1, 1])[1] if eff and kid(eff, 'font') else 1.0
            text = g[2] if g[0] == 'fp_text' else g[1]
            if text.startswith('${') or 'hide' in g or kid(g, 'hide') or (eff and ('hide' in eff or kid(eff, 'hide'))):
                return
            self.texts.append((layer, text, tf(at[0], at[1]), at[2] if len(at) > 2 else 0, size))
            return
        else:
            return
        if layer == 'Edge.Cuts':
            if kind in ('poly', 'rect', 'circle'):
                self.edge_closed.append(pts)
            else:
                self.edge_open.append(pts)
        else:
            self.graphics.append((layer, kind, pts, w, filled or kind == 'poly' and filled))

    def _pad(self, p, tf):
        ptype, shape = p[2], p[3]
        at = nums(p, 'at')
        x, y = tf(at[0], at[1])
        ang = at[2] if len(at) > 2 else 0.0
        size = nums(p, 'size', [0, 0])
        drill = kid(p, 'drill')
        d = None
        if drill:
            vals = [float(v) for v in drill[1:] if isinstance(v, str) and v not in ('oval',)]
            oval = 'oval' in drill[1:]
            if vals:
                d = (vals[0], vals[1] if oval and len(vals) > 1 else vals[0])
        rr = nums(p, 'roundrect_rratio', [0.25])[0]
        prims = []
        if shape == 'custom':
            pr = kid(p, 'primitives')
            for g in (pr[1:] if pr else []):
                if isinstance(g, list) and g[0] == 'gr_poly':
                    pts = [(float(xy[1]), float(xy[2])) for xy in kids(kid(g, 'pts'), 'xy')]
                    prims.append(('poly', pts, stroke_w(g, 0)))
                elif isinstance(g, list) and g[0] == 'gr_circle':
                    c, e = nums(g, 'center'), nums(g, 'end')
                    prims.append(('circle', (c[0], c[1], math.hypot(e[0] - c[0], e[1] - c[1])), stroke_w(g, 0)))
                elif isinstance(g, list) and g[0] == 'gr_line':
                    prims.append(('line', (tuple(nums(g, 'start')), tuple(nums(g, 'end'))), stroke_w(g, 0)))
        self.pads.append(dict(type=ptype, shape=shape, pos=(x, y), angle=ang, size=size, drill=d,
                              layers=layers_of(p), rratio=rr, prims=prims))

    def outline_loops(self):
        return chain([e for e in self.edge_open]) + self.edge_closed

    def bbox(self):
        pts = [p for loop in self.outline_loops() for p in loop]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)


# ---------------------------------------------------------------- drawing
def on_layer(pad_layers, layer):
    side = layer.split('.')[0]
    kind = layer.split('.', 1)[1]
    return layer in pad_layers or f'*.{kind}' in pad_layers or f'F&B.{kind}' in pad_layers or \
        (kind == 'Cu' and side in ('F', 'B') and '*.Cu' in pad_layers)


def pad_path(ctx, pad, grow=0.0):
    x, y = pad['pos']
    w, h = pad['size'][0] + 2 * grow, pad['size'][1] + 2 * grow
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-math.radians(pad['angle']))
    shape = pad['shape']
    if shape == 'circle':
        ctx.arc(0, 0, w / 2, 0, 2 * math.pi)
    elif shape == 'oval':
        r = min(w, h) / 2
        if w >= h:
            ctx.arc(-(w / 2 - r), 0, r, math.pi / 2, 3 * math.pi / 2)
            ctx.arc(w / 2 - r, 0, r, -math.pi / 2, math.pi / 2)
        else:
            ctx.arc(0, -(h / 2 - r), r, math.pi, 2 * math.pi)
            ctx.arc(0, h / 2 - r, r, 0, math.pi)
        ctx.close_path()
    elif shape == 'roundrect':
        r = min(w, h) * pad['rratio']
        ctx.new_sub_path()
        ctx.arc(w / 2 - r, -h / 2 + r, r, -math.pi / 2, 0)
        ctx.arc(w / 2 - r, h / 2 - r, r, 0, math.pi / 2)
        ctx.arc(-w / 2 + r, h / 2 - r, r, math.pi / 2, math.pi)
        ctx.arc(-w / 2 + r, -h / 2 + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()
    elif shape == 'custom':
        ctx.rectangle(-w / 2, -h / 2, w, h) if w and h else None
        for kind, data, sw in pad['prims']:
            if kind == 'poly':
                ctx.move_to(*data[0])
                for q in data[1:]:
                    ctx.line_to(*q)
                ctx.close_path()
            elif kind == 'circle':
                cx, cy, r = data
                ctx.new_sub_path()
                ctx.arc(cx, cy, r + sw / 2, 0, 2 * math.pi)
    else:  # rect, trapezoid
        ctx.rectangle(-w / 2, -h / 2, w, h)
    ctx.restore()


def hole_path(ctx, pad):
    x, y = pad['pos']
    dw, dh = pad['drill']
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(-math.radians(pad['angle']))
    if abs(dw - dh) < 1e-6:
        ctx.new_sub_path()
        ctx.arc(0, 0, dw / 2, 0, 2 * math.pi)
    else:
        r = min(dw, dh) / 2
        if dw >= dh:
            ctx.new_sub_path()
            ctx.arc(-(dw / 2 - r), 0, r, math.pi / 2, 3 * math.pi / 2)
            ctx.arc(dw / 2 - r, 0, r, -math.pi / 2, math.pi / 2)
        else:
            ctx.new_sub_path()
            ctx.arc(0, -(dh / 2 - r), r, math.pi, 2 * math.pi)
            ctx.arc(0, dh / 2 - r, r, 0, math.pi)
        ctx.close_path()
    ctx.restore()


def poly(ctx, pts, close=True):
    ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    if close:
        ctx.close_path()


def hexrgb(h, a=1.0):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (a,)


def make_surface(board, scale, margin, mirror, bg=None, crop=None):
    x0, y0, x1, y1 = crop or board.bbox()
    W = int(math.ceil((x1 - x0 + 2 * margin) * scale))
    H = int(math.ceil((y1 - y0 + 2 * margin) * scale))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    if bg:
        ctx.set_source_rgba(*hexrgb(bg))
        ctx.paint()
    ctx.scale(scale, scale)
    if mirror:
        ctx.translate(x1 + margin, -y0 + margin)
        ctx.scale(-1, 1)
    else:
        ctx.translate(-x0 + margin, -y0 + margin)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    return surf, ctx


def board_clip(ctx, board):
    for loop in board.outline_loops():
        poly(ctx, loop)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)


def draw_copper(ctx, board, layer, rgba, with_zones=True, zone_rgba=None, with_pads=True):
    if with_zones:
        ctx.set_source_rgba(*(zone_rgba or rgba))
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        for zl, pts in board.zones:
            if zl == layer:
                poly(ctx, pts)
                ctx.fill()
    ctx.set_source_rgba(*rgba)
    for tl, a, b, w in board.tracks:
        if tl == layer:
            ctx.set_line_width(w)
            ctx.move_to(*a)
            ctx.line_to(*b)
            ctx.stroke()
    for (x, y), size, drill in board.vias:
        ctx.new_sub_path()
        ctx.arc(x, y, size / 2, 0, 2 * math.pi)
        ctx.fill()
    if with_pads:
        for p in board.pads:
            if p['type'] != 'np_thru_hole' and on_layer(p['layers'], layer):
                pad_path(ctx, p)
                ctx.fill()


def draw_silk(ctx, board, layer, rgba):
    ctx.set_source_rgba(*rgba)
    for gl, kind, pts, w, filled in board.graphics:
        if gl != layer:
            continue
        poly(ctx, pts, close=False)
        if filled:
            ctx.close_path()
            ctx.fill_preserve()
        ctx.set_line_width(max(w, 0.1))
        ctx.stroke()
    for tl, text, (x, y), ang, size in board.texts:
        if tl != layer:
            continue
        ctx.save()
        ctx.translate(x, y)
        if layer.startswith('B.'):
            ctx.scale(-1, 1)
        ctx.rotate(-math.radians(ang))
        ctx.select_font_face('DejaVu Sans', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(size * 1.2)
        ext = ctx.text_extents(text)
        ctx.move_to(-ext.width / 2 - ext.x_bearing, -ext.height / 2 - ext.y_bearing)
        ctx.show_text(text)
        ctx.restore()


def punch_holes(ctx, board, rgba=None):
    """Cut drill holes (transparent), or paint them with rgba."""
    ctx.save()
    if rgba:
        ctx.set_source_rgba(*rgba)
    else:
        ctx.set_operator(cairo.OPERATOR_CLEAR)
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    for p in board.pads:
        if p['drill']:
            hole_path(ctx, p)
            ctx.fill()
    for (x, y), size, drill in board.vias:
        ctx.new_sub_path()
        ctx.arc(x, y, drill / 2, 0, 2 * math.pi)
        ctx.fill()
    ctx.restore()


# ---------------------------------------------------------------- views
MASK = '#173f9e'       # blue solder mask, like the real board
COPPER_UNDER = '#2a5fcf'
PAD_EXPOSED = '#d9d7cf'  # HASL
SILK = '#f4f4f0'


def realistic(board, side, scale, margin=2.0, crop=None):
    mirror = side == 'B'
    surf, ctx = make_surface(board, scale, margin, mirror, crop=crop)
    ctx.save()
    board_clip(ctx, board)
    ctx.clip()
    ctx.set_source_rgba(*hexrgb(MASK))
    ctx.paint()
    draw_copper(ctx, board, f'{side}.Cu', hexrgb(COPPER_UNDER), with_pads=False)
    ctx.set_source_rgba(*hexrgb(PAD_EXPOSED))
    for p in board.pads:
        if p['type'] != 'np_thru_hole' and on_layer(p['layers'], f'{side}.Cu') and on_layer(p['layers'], f'{side}.Mask'):
            pad_path(ctx, p)
            ctx.fill()
    draw_silk(ctx, board, f'{side}.SilkS', hexrgb(SILK))
    ctx.restore()
    punch_holes(ctx, board)
    return surf


def layers_view(board, scale, margin=4.0, crop=None):
    """KiCad-editor style: both copper layers over a dark background."""
    surf, ctx = make_surface(board, scale, margin, False, bg='#0e1621', crop=crop)
    ctx.save()
    board_clip(ctx, board)
    ctx.set_source_rgba(*hexrgb('#16263a'))
    ctx.fill()
    ctx.restore()
    draw_copper(ctx, board, 'B.Cu', hexrgb('#4d7fc4', 0.95), zone_rgba=hexrgb('#4d7fc4', 0.16))
    draw_copper(ctx, board, 'F.Cu', hexrgb('#d04545', 0.85), zone_rgba=hexrgb('#d04545', 0.12))
    for p in board.pads:  # plated through-hole pads: gold, like KiCad
        if p['type'] == 'thru_hole':
            ctx.set_source_rgba(*hexrgb('#c9b037'))
            pad_path(ctx, p)
            ctx.fill()
    ctx.set_source_rgba(*hexrgb('#c2c2c2'))
    for (x, y), size, drill in board.vias:
        ctx.new_sub_path()
        ctx.arc(x, y, size / 2, 0, 2 * math.pi)
        ctx.fill()
    draw_silk(ctx, board, 'F.SilkS', hexrgb('#f2eda1', 0.7))
    punch_holes(ctx, board, rgba=hexrgb('#0e1621'))
    ctx.set_source_rgba(*hexrgb('#d0d2cd'))
    ctx.set_line_width(0.25)
    for loop in board.outline_loops():
        poly(ctx, loop)
        ctx.stroke()
    return surf


DETAIL_CROP = (70, 24, 140, 82)  # board mm (x0, y0, x1, y1): controller, header and the first keys


def save(surf, path):
    surf.write_to_png(path)
    try:  # shrink to a 256-colour palette when Pillow is available (about 4x smaller)
        from PIL import Image
        im = Image.open(path).convert('RGBA')
        im.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(path, optimize=True)
    except ImportError:
        pass
    print('wrote', path)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    board = Board(parse(open(src, encoding='utf-8').read()))
    print(f'{len(board.tracks)} track segments, {len(board.vias)} vias, {len(board.pads)} pads')
    save(realistic(board, 'F', 10), os.path.join(out, 'pcb-front.png'))
    save(realistic(board, 'B', 10), os.path.join(out, 'pcb-back.png'))
    save(layers_view(board, 10), os.path.join(out, 'pcb-layers.png'))
    save(layers_view(board, 24, margin=0, crop=DETAIL_CROP), os.path.join(out, 'pcb-detail.png'))


if __name__ == '__main__':
    main()
