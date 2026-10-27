"""Build a native, parametric FreeCAD model of the wodox keyboard case.

The model is built from Sketcher sketches and PartDesign features.  The board
outline and switch matrix come from ``wodox_geometry.py`` (extracted from the
KiCad Edge.Cuts / footprint data).  Every dimension of the printed parts is
driven by the ``Parameters`` spreadsheet; the switch and screw locations live
in the ``Switches`` and ``Screws`` spreadsheets.

Run from FreeCAD's macro editor, the Python console, or freecadcmd:

    exec(open('/home/p/git/wodox/freecad/wodox_build.py').read())

The document is written to ``freecad/wodox.FCStd``.
"""

import math
import os
import sys

import FreeCAD as App
import Part
import Sketcher

try:
    SCRIPT_FILE = os.path.abspath(__file__)
    HERE = os.path.dirname(SCRIPT_FILE)
except NameError:  # exec() from FreeCAD's console has no __file__
    SCRIPT_FILE = None
    HERE = '/home/p/git/wodox/freecad'
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from wodox_geometry import BOARD_OUTLINE, PCB_THICKNESS, SCREWS, SWITCHES

OUT_FILE = os.path.join(HERE, 'wodox.FCStd')

OUTLINE_TOLERANCE = 0.02  # Douglas-Peucker tolerance for the tessellated Edge.Cuts


# ---------------------------------------------------------------------------
# Parameters (mirrored into the Parameters spreadsheet on first build)
# ---------------------------------------------------------------------------
PARAMS = [
    # name, value, unit/comment
    ('BOARD_THICKNESS', 2.2, 'mm  switch plate thickness'),
    ('PCB_THICKNESS', PCB_THICKNESS, 'mm  PCB thickness (from KiCad)'),
    ('PCB_CLEARANCE', 0.30, 'mm  grown board outline, per side (FDM)'),
    ('OUTLINE', 3.5, 'mm  case wall outside the board'),
    ('CHOC_OUTER', 14.7, 'mm  switch cutout at the top face'),
    ('CHOC_RECESS', 16.0, 'mm  underside clip recess (>=1 mm/side)'),
    ('CHOC_LIP', 14.05, 'mm  switch retention lip (FDM fit)'),
    ('LIP_Z0', 0.90, 'mm  lip bottom'),
    ('LIP_Z1', 2.10, 'mm  lip top (1.2 mm lip band)'),
    ('PLATE_THICKNESS', 3.0, 'mm  bottom plate'),
    ('PCB_STANDOFF', 3.0, 'mm  PCB underside components clearance'),
    ('BOT_OUTLINE_H', 7.6, 'mm  = plate + PCB + standoff'),
    ('M3_INSERT_D', 4.0, 'mm  heat-set insert hole'),
    ('M3_INSERT_H', 5.1, 'mm  heat-set insert depth'),
    ('M3_CLEAR_D', 3.4, 'mm  M3 clearance hole'),
    ('SCREW_BOSS_WALL', 2.0, 'mm  wall around insert/clearance hole'),
    ('COMPONENT_CLEARANCE', 0.35, 'mm  around RP2040 body (FDM)'),
    ('RP2040_X', 32.898, 'mm  module centre'),
    ('RP2040_Y', 116.202, 'mm'),
    ('RP2040_ROT', 5.0, 'deg'),
    ('PJ320E_X', 91.95, 'mm  audio jack centre'),
    ('PJ320E_Y', 114.3325, 'mm'),
    ('PJ320E_ROT', -90.0, 'deg'),
    ('JACK_PLUG_D', 10.0, 'mm  plug clearance'),
    ('JACK_EXT', 10.0, 'mm  clearance past board edge'),
    ('JACK_PCB_EDGE', 104.2393, 'mm  board edge at the jack'),
    ('JACK_INNER_Y', 2.1, 'mm  jack body inner face (local)'),
    ('USB_GAP_W', 15.06959321212789, 'mm  USB opening between top screws'),
    ('USB_GAP_CX', -1.504973876113497, 'mm  USB opening centre (local)'),
    ('JACK_OUTER_Y', -22.289299999999997, 'mm  outer end of jack slot (local)'),
    ('GAP', 0.0, 'mm  assembly gap between halves / touchpad'),
    ('HALF_ROT', -15.0, 'deg  yaw of each half'),
    ('HALF_TILT', 6.0, 'deg  tilt about the bottom screw axis'),
    ('TP_LONG', 123.3, 'mm  touchpad inner depth'),
    ('TP_LONG2', 163.0, 'mm  touchpad inner width'),
    ('TP_WALL', 1.5, 'mm  touchpad wall'),
    ('TP_H1', 1.5, 'mm  flat-face edge offset'),
    ('TP_H2', 2.5, 'mm  edge step height'),
    ('TP_HW1', 13.2, 'mm  low-end thickness'),
    ('TP_HW2', 40.2, 'mm  high-end thickness'),
    ('TP_HW3', 13.0, 'mm  side/end thickness'),
    ('TP_INSET', 5.0, 'mm  lip screw inset'),
    ('TP_LIP_W', 12.0, 'mm  lip pocket width'),
    ('TP_LIP_T', 5.0, 'mm  lip pocket ceiling'),
    ('TP_LIP_MARGIN', 6.0, 'mm  lip material past screw'),
    ('TP_POCKET_C', 0.3, 'mm  lip pocket clearance'),
    ('TP_FINGER_R', 8.0, 'mm  finger scoop radius'),
    ('TP_FINGER_EDGE', 4.0, 'mm  scoop inset from edges'),
    ('TP_Y_DROP', 20.0, 'mm  touchpad front Y drop'),
    ('TP_LIFT', 0.0, 'mm  touchpad lift'),
]

PARAM = {name: value for name, value, _comment in PARAMS}


# ---------------------------------------------------------------------------
# Small geometry helpers
# ---------------------------------------------------------------------------
def rdp(points, eps):
    """Douglas-Peucker simplification of a closed-ish point list."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    den = math.hypot(dx, dy)
    dmax, index = 0.0, 0
    for i in range(1, len(points) - 1):
        x0, y0 = points[i]
        d = (abs(dy * x0 - dx * y0 + x2 * y1 - y2 * x1) / den
             if den else math.hypot(x0 - x1, y0 - y1))
        if d > dmax:
            dmax, index = d, i
    if dmax > eps:
        return rdp(points[:index + 1], eps)[:-1] + rdp(points[index:], eps)
    return [points[0], points[-1]]


def board_wire(extra_offset=0.0):
    pts = rdp(BOARD_OUTLINE + [BOARD_OUTLINE[0]], OUTLINE_TOLERANCE)[:-1]
    wire = Part.makePolygon([App.Vector(x, y, 0) for x, y in pts], True)
    if extra_offset:
        wire = wire.makeOffset2D(extra_offset, 0, False, False)
    return wire


def rect_wire(width, depth, center=(0.0, 0.0), radius=0.0):
    cx, cy = center
    pts = [
        (cx - width / 2, cy - depth / 2),
        (cx + width / 2, cy - depth / 2),
        (cx + width / 2, cy + depth / 2),
        (cx - width / 2, cy + depth / 2),
    ]
    wire = Part.makePolygon([App.Vector(x, y, 0) for x, y in pts], True)
    if radius:
        wire = wire.makeOffset2D(radius, 0, False, False)
    return wire


def transform_wire(wire, mirror_y=False, angle_deg=0.0, move=(0.0, 0.0)):
    if mirror_y:
        wire = wire.mirror(App.Vector(0, 0, 0), App.Vector(0, 1, 0))
    if angle_deg:
        wire.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1), angle_deg)
    if move != (0.0, 0.0):
        wire.translate(App.Vector(move[0], move[1], 0))
    return wire


def add_wire(sketch, wire):
    """Add a wire (lines and circular arcs) to a sketch at z=0."""
    for edge in wire.Edges:
        curve = edge.Curve
        if isinstance(curve, Part.Line):
            sketch.addGeometry(
                Part.LineSegment(edge.Vertexes[0].Point, edge.Vertexes[1].Point),
                False)
        elif isinstance(curve, Part.Circle):
            sketch.addGeometry(
                Part.ArcOfCircle(curve, edge.FirstParameter, edge.LastParameter),
                False)
        else:
            # Fall back to a faceted approximation for unusual curve types.
            pts = [edge.valueAt(t) for t in
                   [edge.FirstParameter + (edge.LastParameter - edge.FirstParameter) * k / 16.0
                    for k in range(17)]]
            for a, b in zip(pts, pts[1:]):
                sketch.addGeometry(Part.LineSegment(a, b), False)


def add_anchored_circle(sketch, x, y, radius, radius_expr=None):
    g = sketch.addGeometry(Part.Circle(App.Vector(x, y, 0), App.Vector(0, 0, 1), radius), False)
    sketch.addConstraint(Sketcher.Constraint('DistanceX', -1, 1, g, 3, x))
    sketch.addConstraint(Sketcher.Constraint('DistanceY', -1, 1, g, 3, y))
    i = sketch.addConstraint(Sketcher.Constraint('Radius', g, radius))
    if radius_expr:
        sketch.setExpression('Constraints[%d]' % i, radius_expr)
    return g


# ---------------------------------------------------------------------------
# Spreadsheets
# ---------------------------------------------------------------------------
def make_spreadsheets(doc):
    params = doc.addObject('Spreadsheet::Sheet', 'Parameters')
    params.set('A1', 'Parameter')
    params.set('B1', 'Value')
    params.set('C1', 'Comment')
    for row, (name, _value, comment) in enumerate(PARAMS, start=2):
        params.set('A%d' % row, name)
        params.set('B%d' % row, str(PARAM[name]))
        params.set('C%d' % row, comment)
        params.setAlias('B%d' % row, name)

    switches = doc.addObject('Spreadsheet::Sheet', 'Switches')
    switches.set('A1', 'X'); switches.set('B1', 'Y'); switches.set('C1', 'Angle deg')
    for row, (x, y, angle) in enumerate(SWITCHES, start=2):
        switches.set('A%d' % row, str(x))
        switches.set('B%d' % row, str(y))
        switches.set('C%d' % row, str(angle))

    screws = doc.addObject('Spreadsheet::Sheet', 'Screws')
    screws.set('A1', 'X'); screws.set('B1', 'Y')
    for row, (x, y) in enumerate(SCREWS, start=2):
        screws.set('A%d' % row, str(x))
        screws.set('B%d' % row, str(y))

    doc.recompute()
    return params


# ---------------------------------------------------------------------------
# Switch cutout sketches
# ---------------------------------------------------------------------------
def add_switch_squares(body, name, size, z):
    """Sketch containing all 28 rotated Choc squares of the given edge size.

    Only coincidence is constrained: the solver must never get the chance to
    flip a square to the other side of its first edge.  Change the sheet values
    and re-run this script to regenerate the matrix.
    """
    sketch = body.newObject('Sketcher::SketchObject', name)
    sketch.MapMode = 'Deactivated'
    sketch.Placement.Base.z = z
    half = size / 2.0

    for row, (cx, cy, angle) in enumerate(SWITCHES, start=2):
        a = math.radians(angle)
        corners = [
            (cx + half * (math.sin(a) - math.cos(a)),
             cy - half * (math.sin(a) + math.cos(a))),
            (cx + half * (math.sin(a) + math.cos(a)),
             cy + half * (math.sin(a) - math.cos(a))),
            (cx + half * (math.cos(a) - math.sin(a)),
             cy + half * (math.sin(a) + math.cos(a))),
            (cx - half * (math.sin(a) + math.cos(a)),
             cy + half * (math.cos(a) - math.sin(a))),
        ]
        lines = []
        for i in range(4):
            lines.append(sketch.addGeometry(
                Part.LineSegment(App.Vector(*corners[i], z=0),
                                 App.Vector(*corners[(i + 1) % 4], z=0)),
                False))
        for i in range(4):
            sketch.addConstraint(
                Sketcher.Constraint('Coincident', lines[i], 2,
                                    lines[(i + 1) % 4], 1))
    return sketch


# ---------------------------------------------------------------------------
# Component cutouts
# ---------------------------------------------------------------------------
def component_wires():
    rp = (PARAM['RP2040_X'], PARAM['RP2040_Y'])
    rp_rot = PARAM['RP2040_ROT']
    comp_clear = PARAM['COMPONENT_CLEARANCE']

    body = rect_wire(16.0, 21.5, radius=1.0 + comp_clear)
    body = transform_wire(body, mirror_y=True, angle_deg=rp_rot, move=rp)

    usb = rect_wire(PARAM['USB_GAP_W'], 30.08,
                    center=(PARAM['USB_GAP_CX'], 10.91))
    usb = transform_wire(usb, mirror_y=True, angle_deg=rp_rot, move=rp)

    inner = PARAM['JACK_INNER_Y']
    outer = PARAM['JACK_OUTER_Y']
    jack = rect_wire(PARAM['JACK_PLUG_D'], inner - outer,
                     center=(2.75, (inner + outer) / 2.0))
    jack = transform_wire(jack, mirror_y=True, angle_deg=PARAM['PJ320E_ROT'],
                          move=(PARAM['PJ320E_X'], PARAM['PJ320E_Y']))
    return [body, usb, jack]


def add_component_sketch(body, z):
    sketch = body.newObject('Sketcher::SketchObject', 'ComponentCutouts')
    sketch.MapMode = 'Deactivated'
    sketch.Placement.Base.z = z
    for wire in component_wires():
        add_wire(sketch, wire)
    return sketch


# ---------------------------------------------------------------------------
# Part builders
# ---------------------------------------------------------------------------
def build_top_plate(doc):
    body = doc.addObject('PartDesign::Body', 'TopPlate_L')
    body.Label = 'Top plate (left)'

    outline = board_wire(PARAM['PCB_CLEARANCE'] + PARAM['OUTLINE'])
    sk = body.newObject('Sketcher::SketchObject', 'BoardOutline')
    sk.MapMode = 'Deactivated'
    add_wire(sk, outline)
    pad = body.newObject('PartDesign::Pad', 'BoardPad')
    pad.Profile = sk
    pad.Length = PARAM['BOARD_THICKNESS']
    pad.setExpression('Length', 'Parameters.BOARD_THICKNESS')

    lower = add_switch_squares(body, 'SwitchOuterBottom', PARAM['CHOC_RECESS'],
                               PARAM['LIP_Z0'])
    p_lower = body.newObject('PartDesign::Pocket', 'SwitchOuterBottomPocket')
    p_lower.Profile = lower
    p_lower.Length = PARAM['LIP_Z0']
    p_lower.setExpression('Length', 'Parameters.LIP_Z0')

    mid = add_switch_squares(body, 'SwitchLip', PARAM['CHOC_LIP'],
                             PARAM['BOARD_THICKNESS'])
    p_mid = body.newObject('PartDesign::Pocket', 'SwitchLipPocket')
    p_mid.Profile = mid
    p_mid.Type = 'ThroughAll'

    upper = add_switch_squares(body, 'SwitchOuterTop', PARAM['CHOC_OUTER'],
                               PARAM['BOARD_THICKNESS'])
    p_upper = body.newObject('PartDesign::Pocket', 'SwitchOuterTopPocket')
    p_upper.Profile = upper
    p_upper.Length = PARAM['BOARD_THICKNESS'] - PARAM['LIP_Z1']
    p_upper.setExpression('Length',
                          'Parameters.BOARD_THICKNESS - Parameters.LIP_Z1')

    boss_sk = body.newObject('Sketcher::SketchObject', 'ScrewBosses')
    boss_sk.MapMode = 'Deactivated'
    for x, y in SCREWS:
        add_anchored_circle(
            boss_sk, x, y, PARAM['M3_INSERT_D'] / 2 + PARAM['SCREW_BOSS_WALL'],
            'Parameters.M3_INSERT_D / 2 + Parameters.SCREW_BOSS_WALL')
    boss_pad = body.newObject('PartDesign::Pad', 'ScrewBossesPad')
    boss_pad.Profile = boss_sk
    boss_pad.Length = PARAM['BOARD_THICKNESS']
    boss_pad.setExpression('Length', 'Parameters.BOARD_THICKNESS')

    comp = add_component_sketch(body, PARAM['BOARD_THICKNESS'])
    p_comp = body.newObject('PartDesign::Pocket', 'ComponentPocket')
    p_comp.Profile = comp
    p_comp.Type = 'ThroughAll'

    clear_sk = body.newObject('Sketcher::SketchObject', 'ScrewClearance')
    clear_sk.MapMode = 'Deactivated'
    clear_sk.Placement.Base.z = PARAM['BOARD_THICKNESS']
    for x, y in SCREWS:
        add_anchored_circle(clear_sk, x, y, PARAM['M3_CLEAR_D'] / 2,
                            'Parameters.M3_CLEAR_D / 2')
    clear_pocket = body.newObject('PartDesign::Pocket', 'ScrewClearancePocket')
    clear_pocket.Profile = clear_sk
    clear_pocket.Type = 'ThroughAll'

    doc.recompute()
    return body


def build_bottom_plate(doc):
    body = doc.addObject('PartDesign::Body', 'BottomPlate_L')
    body.Label = 'Bottom plate (left)'

    outline = board_wire(PARAM['PCB_CLEARANCE'] + PARAM['OUTLINE'])
    sk = body.newObject('Sketcher::SketchObject', 'BoardOutline')
    sk.MapMode = 'Deactivated'
    add_wire(sk, outline)
    pad = body.newObject('PartDesign::Pad', 'WallPad')
    pad.Profile = sk
    pad.Length = PARAM['BOT_OUTLINE_H']
    pad.setExpression('Length', 'Parameters.BOT_OUTLINE_H')

    inner = board_wire(PARAM['PCB_CLEARANCE'])
    sk2 = body.newObject('Sketcher::SketchObject', 'BottomPlateTop')
    sk2.MapMode = 'Deactivated'
    sk2.Placement.Base.z = PARAM['BOT_OUTLINE_H']
    add_wire(sk2, inner)
    pocket = body.newObject('PartDesign::Pocket', 'BottomPlatePocket')
    pocket.Profile = sk2
    pocket.Length = PARAM['BOT_OUTLINE_H'] - PARAM['PLATE_THICKNESS']
    pocket.setExpression('Length',
                         'Parameters.BOT_OUTLINE_H - Parameters.PLATE_THICKNESS')

    boss_sk = body.newObject('Sketcher::SketchObject', 'ScrewBosses')
    boss_sk.MapMode = 'Deactivated'
    for x, y in SCREWS:
        add_anchored_circle(
            boss_sk, x, y, PARAM['M3_INSERT_D'] / 2 + PARAM['SCREW_BOSS_WALL'],
            'Parameters.M3_INSERT_D / 2 + Parameters.SCREW_BOSS_WALL')
    boss_pad = body.newObject('PartDesign::Pad', 'ScrewBossesPad')
    boss_pad.Profile = boss_sk
    boss_pad.Length = PARAM['BOT_OUTLINE_H']
    boss_pad.setExpression('Length', 'Parameters.BOT_OUTLINE_H')

    comp = add_component_sketch(body, PARAM['BOT_OUTLINE_H'])
    p_comp = body.newObject('PartDesign::Pocket', 'ComponentPocket')
    p_comp.Profile = comp
    p_comp.Type = 'ThroughAll'

    insert_sk = body.newObject('Sketcher::SketchObject', 'ScrewInserts')
    insert_sk.MapMode = 'Deactivated'
    insert_sk.Placement.Base.z = PARAM['BOT_OUTLINE_H']
    for x, y in SCREWS:
        add_anchored_circle(insert_sk, x, y, PARAM['M3_INSERT_D'] / 2,
                            'Parameters.M3_INSERT_D / 2')
    insert_pocket = body.newObject('PartDesign::Pocket', 'ScrewInsertPocket')
    insert_pocket.Profile = insert_sk
    insert_pocket.Length = PARAM['M3_INSERT_H']
    insert_pocket.setExpression('Length', 'Parameters.M3_INSERT_H')

    doc.recompute()
    return body


# ---------------------------------------------------------------------------
# Touchpad
# ---------------------------------------------------------------------------
def _rot_z3(p, a):
    return (p[0] * math.cos(a) - p[1] * math.sin(a),
            p[0] * math.sin(a) + p[1] * math.cos(a), p[2])


def _rot_x3(p, a):
    return (p[0],
            p[1] * math.cos(a) - p[2] * math.sin(a),
            p[1] * math.sin(a) + p[2] * math.cos(a))


def touchpad_layout():
    board_w = max(p[0] for p in BOARD_OUTLINE)
    board_h = max(p[1] for p in BOARD_OUTLINE)
    gap = PARAM['GAP']
    zbed = -gap - PARAM['PLATE_THICKNESS']

    screw_bl = SCREWS[2]
    screw_br = SCREWS[1]
    tilt_a = (screw_bl[0], screw_bl[1], zbed)
    tilt_b = (screw_br[0], screw_br[1], zbed)
    tilt_phi = math.atan2(tilt_b[1] - tilt_a[1], tilt_b[0] - tilt_a[0])
    half_tilt = math.radians(PARAM['HALF_TILT'])
    half_rot = math.radians(PARAM['HALF_ROT'])

    def half_xy(p, z=0.0):
        p0 = (p[0] - tilt_a[0], p[1] - tilt_a[1], z - tilt_a[2])
        p1 = _rot_z3(p0, -tilt_phi)
        p2 = _rot_x3(p1, half_tilt)
        p3 = _rot_z3(p2, tilt_phi)
        xt = p3[0] + tilt_a[0]
        yt = p3[1] + tilt_a[1]
        dx = xt - board_w / 2.0
        dy = yt - board_h / 2.0
        return (board_w / 2.0 + dx * math.cos(half_rot) - dy * math.sin(half_rot),
                board_h / 2.0 + dx * math.sin(half_rot) + dy * math.cos(half_rot))

    keycap_r = math.hypot(9.0, 8.5)
    front_y = max(half_xy(s)[1] for s in SWITCHES
                  if s[0] > 100 and s[1] < 50) + keycap_r + 2.0 - PARAM['TP_Y_DROP']

    inner = (-1e9, 0.0)
    for p in BOARD_OUTLINE:
        q = half_xy(p)
        if q[1] >= front_y and q[0] > inner[0]:
            inner = (q[0], q[1])

    left_x0 = inner[0] + PARAM['PCB_CLEARANCE']
    left_x = left_x0 + gap
    outer_w = PARAM['TP_LONG2'] + 2 * PARAM['TP_WALL']
    right_x0 = left_x0 + outer_w
    right_x = left_x + outer_w
    center_x = left_x + outer_w / 2.0

    h1, h2 = PARAM['TP_H1'], PARAM['TP_H2']
    long, long2 = PARAM['TP_LONG'], PARAM['TP_LONG2']
    wall = PARAM['TP_WALL']
    hw1, hw2, hw3 = PARAM['TP_HW1'], PARAM['TP_HW2'], PARAM['TP_HW3']
    profile1 = [
        (0, 0), (0, -h1), (long, -h1), (long, -h1 + h2),
        (long + wall, -h1 + h2), (long + wall, -h1 + h2 - hw2),
        (-wall, -h1 + h2 - hw1), (-wall, 0),
    ]
    profile2 = [
        (0, 0), (0, -h1), (long2, -h1), (long2, -h1 + h2),
        (long2 + wall, -h1 + h2), (long2 + wall, -h1 + h2 - hw3),
        (-wall, -h1 + h2 - hw3), (-wall, 0),
    ]
    level = math.atan2(hw2 - hw1, long + 2 * wall)
    level_pts = (profile1
                 + [(0, p[1]) for p in profile2]
                 + [(long, p[1]) for p in profile2])
    lx = [p[0] * math.cos(level) - p[1] * math.sin(level) for p in level_pts]
    ly = [p[0] * math.sin(level) + p[1] * math.cos(level) for p in level_pts]
    ymin, ymax, z0 = min(lx), max(lx), min(ly)
    cx, cy = long2 / 2.0, (ymin + ymax) / 2.0
    y_pos = front_y - ymin
    right_offset0 = 2 * left_x0 + outer_w

    return dict(
        zbed=zbed, half_xy=half_xy, front_y=front_y, inner=inner,
        left_x0=left_x0, left_x=left_x, right_x0=right_x0, right_x=right_x,
        center_x=center_x, outer_w=outer_w, profile1=profile1,
        profile2=profile2, level=level, ymin=ymin, ymax=ymax, z0=z0,
        cx=cx, cy=cy, y_pos=y_pos, right_offset0=right_offset0,
    )


def _main_rotation_matrix():
    """(x, y, z) -> (z, x, y), the touchpad back-face rotation."""
    m = App.Matrix()
    m.A11, m.A12, m.A13, m.A14 = 0, 0, 1, 0
    m.A21, m.A22, m.A23, m.A24 = 1, 0, 0, 0
    m.A31, m.A32, m.A33, m.A34 = 0, 1, 0, 0
    return m


def _profile_sketch(doc, name, points, placement=None, yz=False):
    sketch = doc.addObject('Sketcher::SketchObject', name)
    sketch.MapMode = 'Deactivated'
    if placement is not None:
        sketch.Placement = placement
    pts = [(p[1], PARAM['TP_LONG2'] - p[0]) if yz else p for p in points]
    for i in range(len(pts)):
        a = App.Vector(pts[i][0], pts[i][1], 0)
        b = App.Vector(pts[(i + 1) % len(pts)][0], pts[(i + 1) % len(pts)][1], 0)
        sketch.addGeometry(Part.LineSegment(a, b), False)
    return sketch


def build_touchpad(doc):
    lay = touchpad_layout()
    side = _profile_sketch(doc, 'TP_SideProfile', lay['profile1'])
    side.Label = 'Touchpad side profile'
    side.Placement.Base.z = -PARAM['TP_WALL']

    rot = App.Placement(App.Vector(0, 0, 0), App.Rotation(_main_rotation_matrix()))
    end = _profile_sketch(doc, 'TP_EndProfile', lay['profile2'],
                          placement=rot, yz=True)
    end.Label = 'Touchpad end profile'
    doc.recompute()

    side_face = Part.Face(side.Shape.Wires[0])
    side_wall = side_face.extrude(App.Vector(0, 0, lay['outer_w']))
    end_face = Part.Face(end.Shape.Wires[0])
    normal = rot.Rotation.multVec(App.Vector(0, 0, 1))
    end_wall = end_face.extrude(normal * PARAM['TP_LONG'])

    raw = side_wall.fuse(end_wall)
    raw.rotate(App.Vector(0, 0, 0), App.Vector(0, 0, 1),
               math.degrees(lay['level']))
    raw.transformShape(_main_rotation_matrix())
    raw.translate(App.Vector(lay['center_x'] - lay['cx'],
                            lay['y_pos'], -lay['z0']))

    cutters = []
    gap = PARAM['GAP']
    lip_w = PARAM['TP_LIP_W']
    pocket_c = PARAM['TP_POCKET_C']
    lip_l = PARAM['TP_INSET'] + PARAM['TP_LIP_MARGIN']
    pocket_h = PARAM['TP_LIP_T'] + pocket_c + 0.1
    mount_ys = [57.0, lay['inner'][1]]
    for y in mount_ys:
        cutters.append(Part.makeBox(
            lip_l + pocket_c + 0.5, lip_w + 2 * pocket_c, pocket_h,
            App.Vector(lay['left_x'] - 0.5,
                       y - (lip_w + 2 * pocket_c) / 2.0, -0.1)))
        cutters.append(Part.makeBox(
            lip_l + pocket_c + 0.5, lip_w + 2 * pocket_c, pocket_h,
            App.Vector(lay['right_x'] - lip_l - pocket_c,
                       y - (lip_w + 2 * pocket_c) / 2.0, -0.1)))

    pocket_z = PARAM['TP_LIP_T'] + pocket_c - PARAM['TP_LIFT']
    for y in mount_ys:
        for x in (lay['left_x'] + PARAM['TP_INSET'],
                  lay['right_x'] - PARAM['TP_INSET']):
            cutters.append(Part.makeCylinder(
                PARAM['M3_INSERT_D'] / 2.0, PARAM['M3_INSERT_H'] + 0.1,
                App.Vector(x, y, pocket_z), App.Vector(0, 0, 1)))

    fy0 = lay['front_y'] + PARAM['TP_FINGER_EDGE']
    fy1 = lay['y_pos'] + lay['ymax'] - PARAM['TP_FINGER_EDGE']
    fz0 = (-lay['z0'] + (fy0 - lay['y_pos']) * math.tan(lay['level']))
    fz1 = (-lay['z0'] + (fy1 - lay['y_pos']) * math.tan(lay['level']))
    cutters.append(Part.makeSphere(PARAM['TP_FINGER_R'],
                                   App.Vector(lay['center_x'], fy0, fz0)))
    cutters.append(Part.makeSphere(PARAM['TP_FINGER_R'],
                                   App.Vector(lay['center_x'], fy1, fz1)))

    half_xy = lay['half_xy']
    pcb = Part.makePolygon(
        [App.Vector(half_xy(p)[0], half_xy(p)[1], 0) for p in BOARD_OUTLINE],
        True).makeOffset2D(PARAM['PCB_CLEARANCE'], 0, False, False)
    pcb_col = Part.Face(pcb).extrude(App.Vector(0, 0, 2000))
    pcb_col.translate(App.Vector(0, 0, -1000))
    cutters.append(pcb_col)
    pcb_right = pcb_col.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
    pcb_right.translate(App.Vector(lay['right_offset0'], 0, 0))
    cutters.append(pcb_right)

    shape = raw
    for cutter in cutters:
        shape = shape.cut(cutter)

    obj = doc.addObject('Part::Feature', 'Touchpad')
    obj.Label = 'Touchpad base'
    obj.Shape = shape
    doc.recompute()
    return obj


# ---------------------------------------------------------------------------
# Printable bottom: tilt wedge + half transform
# ---------------------------------------------------------------------------
def _tilt_setup():
    board_w = max(p[0] for p in BOARD_OUTLINE)
    board_h = max(p[1] for p in BOARD_OUTLINE)
    # shifted frame: bottom plate occupies z=0..PLATE_THICKNESS
    a = App.Vector(SCREWS[2][0], SCREWS[2][1], 0)
    b = App.Vector(SCREWS[1][0], SCREWS[1][1], 0)
    phi = math.atan2(b.y - a.y, b.x - a.x)
    tilt = math.radians(PARAM['HALF_TILT'])
    rot = math.radians(PARAM['HALF_ROT'])
    axis_dir = App.Vector(math.cos(phi), math.sin(phi), 0)

    def tilt_axis_rotate(shape, angle_deg):
        shape.rotate(a, axis_dir, angle_deg)
        return shape

    def tilt_axis_rotate_at(shape, angle_deg, z_axis):
        shape.rotate(App.Vector(a.x, a.y, z_axis), axis_dir, angle_deg)
        return shape

    def tilt_z(x, y):
        p0 = (x - a.x, y - a.y, 0.0)
        p1 = _rot_z3(p0, -phi)
        p2 = _rot_x3(p1, tilt)
        p3 = _rot_z3(p2, phi)
        return p3[2]

    slope = abs(math.sin(tilt))
    edge = PARAM['OUTLINE'] + PARAM['PCB_CLEARANCE']
    boss_r = PARAM['M3_INSERT_D'] / 2.0 + PARAM['SCREW_BOSS_WALL']
    tilt_min = min(
        min(tilt_z(x, y) for x, y in BOARD_OUTLINE) - edge * slope,
        min(tilt_z(x, y) - boss_r * slope for x, y in SCREWS),
    )
    lift = max(0.0, -tilt_min)

    def half_transform_at(shape, yaw_deg, axis_z):
        shape = tilt_axis_rotate_at(shape, math.degrees(tilt), axis_z)
        shape.rotate(App.Vector(board_w / 2.0, board_h / 2.0, 0),
                     App.Vector(0, 0, 1), yaw_deg)
        shape.translate(App.Vector(0, 0, lift))
        return shape

    def half_transform(shape, yaw_deg):
        return half_transform_at(shape, yaw_deg, 0.0)

    def half_inverse(shape, yaw_deg):
        shape.rotate(App.Vector(board_w / 2.0, board_h / 2.0, 0),
                     App.Vector(0, 0, 1), -yaw_deg)
        shape.translate(App.Vector(0, 0, -lift))
        return tilt_axis_rotate(shape, -math.degrees(tilt))

    return half_transform, half_inverse, half_transform_at, board_w, board_h


def build_bottom_print(doc, bottom_body):
    half_transform, half_inverse, _half_transform_at, _bw, _bh = _tilt_setup()
    flat = bottom_body.Shape.copy()

    footprint = board_wire(PARAM['PCB_CLEARANCE'] + PARAM['OUTLINE'])
    prism = Part.Face(footprint).extrude(App.Vector(0, 0, 80))
    prism.translate(App.Vector(0, 0, -80))
    cube = Part.makeBox(220, 180, 80, App.Vector(-20, -20, 0))
    wedge = prism.common(half_inverse(cube, PARAM['HALF_ROT']))
    shape = flat.fuse(wedge)

    cutters = []
    for wire in component_wires():
        face = Part.Face(wire)
        cutter = face.extrude(App.Vector(0, 0, 110))
        cutter.translate(App.Vector(0, 0, -100))
        cutters.append(cutter)
    shape = shape.cut(cutters[0].fuse(cutters[1]).fuse(cutters[2]))

    shape = half_transform(shape, PARAM['HALF_ROT'])
    zmin = shape.optimalBoundingBox().ZMin
    if abs(zmin) > 1e-6:
        shape.translate(App.Vector(0, 0, -zmin))

    obj = doc.addObject('Part::Feature', 'BottomPlate_L_Print')
    obj.Label = 'Bottom plate print (left, wedge + tilt)'
    obj.Shape = shape
    doc.recompute()
    return obj


def build_top_print(doc, top_body):
    _hf, _hi, half_transform_at, _bw, _bh = _tilt_setup()
    tilt = math.radians(PARAM['HALF_TILT'])
    shape = half_transform_at(top_body.Shape.copy(), PARAM['HALF_ROT'],
                              -PARAM['PLATE_THICKNESS'])
    bed_lift = PARAM['PLATE_THICKNESS'] * (1 - math.cos(tilt))
    shape.translate(App.Vector(0, 0, bed_lift))
    shape.translate(App.Vector(0, 0, -shape.optimalBoundingBox().ZMin))

    obj = doc.addObject('Part::Feature', 'TopPlate_L_Print')
    obj.Label = 'Top plate print (left, tilted)'
    obj.Shape = shape
    doc.recompute()
    return obj


def mirror_print(doc, base_obj, name, label, right_offset):
    shape = base_obj.Shape.copy()
    shape = shape.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
    shape.translate(App.Vector(right_offset, 0, 0))
    obj = doc.addObject('Part::Feature', name)
    obj.Label = label
    obj.Shape = shape
    doc.recompute()
    return obj


def build_assembly(doc, top, bottom_print, touchpad, right_offset):
    board_w = max(p[0] for p in BOARD_OUTLINE)
    board_h = max(p[1] for p in BOARD_OUTLINE)
    a = App.Vector(SCREWS[2][0], SCREWS[2][1], 0)
    b = App.Vector(SCREWS[1][0], SCREWS[1][1], 0)
    phi = math.atan2(b.y - a.y, b.x - a.x)
    tilt = math.radians(PARAM['HALF_TILT'])
    axis = App.Vector(math.cos(phi), math.sin(phi), 0)
    slope = abs(math.sin(tilt))
    edge = PARAM['OUTLINE'] + PARAM['PCB_CLEARANCE']
    boss_r = PARAM['M3_INSERT_D'] / 2.0 + PARAM['SCREW_BOSS_WALL']

    def tilt_z(x, y):
        p0 = (x - a.x, y - a.y, 0.0)
        p1 = _rot_z3(p0, -phi)
        p2 = _rot_x3(p1, tilt)
        p3 = _rot_z3(p2, phi)
        return p3[2]

    tmin = min(
        min(tilt_z(x, y) for x, y in BOARD_OUTLINE) - edge * slope,
        min(tilt_z(x, y) - boss_r * slope for x, y in SCREWS))
    lift = max(0.0, -tmin)

    def place(shape, axis_z):
        shape.rotate(App.Vector(a.x, a.y, axis_z), axis, math.degrees(tilt))
        shape.rotate(App.Vector(board_w / 2.0, board_h / 2.0, 0),
                     App.Vector(0, 0, 1), PARAM['HALF_ROT'])
        shape.translate(App.Vector(0, 0, lift))
        return shape

    left_top = place(top.Shape.copy(), -PARAM['PLATE_THICKNESS'])
    left_bottom = bottom_print.Shape.copy()
    left_bottom.translate(App.Vector(0, 0, -PARAM['PLATE_THICKNESS']))
    tp = touchpad.Shape.copy()
    tp.translate(App.Vector(0, 0, -PARAM['PLATE_THICKNESS']))

    def right(shape):
        s = shape.copy()
        s = s.mirror(App.Vector(0, 0, 0), App.Vector(1, 0, 0))
        s.translate(App.Vector(right_offset, 0, 0))
        return s

    parts = [left_top, left_bottom, tp, right(left_top), right(left_bottom)]
    asm = doc.addObject('Part::Feature', 'Assembly')
    asm.Label = 'Assembly (display only)'
    asm.Shape = Part.makeCompound(parts)
    doc.recompute()
    return asm


# ---------------------------------------------------------------------------
# PCB reference and fit check
# ---------------------------------------------------------------------------
def build_pcb_reference(doc):
    wire = Part.makePolygon([App.Vector(x, y, 0) for x, y in BOARD_OUTLINE], True)
    shape = Part.Face(wire).extrude(App.Vector(0, 0, PCB_THICKNESS))
    shape.translate(App.Vector(0, 0, -PCB_THICKNESS))  # top face at z=0
    obj = doc.addObject('Part::Feature', 'PCB_Reference')
    obj.Label = 'PCB reference (1.6 mm, Edge.Cuts)'
    obj.Shape = shape
    try:
        obj.ViewObject.ShapeColor = (0.15, 0.55, 0.25)
        obj.ViewObject.Transparency = 35
    except Exception:
        pass
    doc.recompute()
    return obj


def build_fit_check(doc, top, bottom, pcb):
    """Local stack: bottom wall (shifted to top=0) + PCB + switch plate."""
    top_flat = top.Shape.copy()
    pcb_shape = pcb.Shape.copy()
    bottom_flat = bottom.Shape.copy()
    bottom_flat.translate(App.Vector(0, 0, -PARAM['BOT_OUTLINE_H']))

    pcb_wire = Part.makePolygon(
        [App.Vector(x, y, 0) for x, y in BOARD_OUTLINE], True)
    cavity_wire = board_wire(PARAM['PCB_CLEARANCE'])
    clearance = pcb_wire.distToShape(cavity_wire)[0]
    nearest = pcb_wire.distToShape(bottom_flat)[0]
    clash_top = pcb_shape.common(top_flat).Volume
    clash_bottom = pcb_shape.common(bottom_flat).Volume
    print('PCB fit: board-to-cavity wall %.3f mm (nominal %.3f mm)'
          % (clearance, PARAM['PCB_CLEARANCE']))
    print('PCB fit: nearest solid feature %.3f mm (component openings)' % nearest)
    print('PCB fit: interference with top plate %.3f mm^3' % clash_top)
    print('PCB fit: interference with bottom shell %.3f mm^3' % clash_bottom)

    fit_top = doc.addObject('Part::Feature', 'FitTop')
    fit_top.Label = 'Fit check: switch plate'
    fit_top.Shape = top_flat
    fit_pcb = doc.addObject('Part::Feature', 'FitPCB')
    fit_pcb.Label = 'Fit check: PCB (1.6 mm)'
    fit_pcb.Shape = pcb_shape
    fit_bottom = doc.addObject('Part::Feature', 'FitBottom')
    fit_bottom.Label = 'Fit check: bottom shell (wall top at z=0)'
    fit_bottom.Shape = bottom_flat
    for obj, color, transparency in (
            (fit_top, (0.25, 0.45, 0.75), 70),
            (fit_pcb, (0.15, 0.55, 0.25), 20),
            (fit_bottom, (0.55, 0.55, 0.55), 0)):
        try:
            obj.ViewObject.ShapeColor = color
            obj.ViewObject.Transparency = transparency
        except Exception:
            pass
    doc.recompute()
    return [fit_top, fit_pcb, fit_bottom]


# ---------------------------------------------------------------------------
# Document build
# ---------------------------------------------------------------------------
def read_existing_tables():
    """Read edits back from an already open wodox document.

    Run the script again after changing Parameters / Switches / Screws to
    regenerate the native sketches and features from the new values.
    """
    global SWITCHES, SCREWS
    doc = App.ActiveDocument
    if not doc or doc.Name != 'wodox':
        return
    params = doc.getObject('Parameters')
    if params:
        for row in range(2, 200):
            try:
                name = params.get('A%d' % row)
                value = params.get('B%d' % row)
            except Exception:
                break
            if not name:
                break
            if name in PARAM:
                try:
                    PARAM[name] = float(value)
                except (TypeError, ValueError):
                    pass
    switches = doc.getObject('Switches')
    if switches:
        rows = []
        for row in range(2, 200):
            try:
                x = switches.get('A%d' % row)
                y = switches.get('B%d' % row)
                a = switches.get('C%d' % row)
            except Exception:
                break
            if not x or not y or not a:
                break
            try:
                rows.append([float(x), float(y), float(a)])
            except (TypeError, ValueError):
                break
        if rows:
            SWITCHES = rows
    screws = doc.getObject('Screws')
    if screws:
        rows = []
        for row in range(2, 200):
            try:
                x = screws.get('A%d' % row)
                y = screws.get('B%d' % row)
            except Exception:
                break
            if not x or not y:
                break
            try:
                rows.append([float(x), float(y)])
            except (TypeError, ValueError):
                break
        if rows:
            SCREWS = rows


def build():
    read_existing_tables()
    if App.ActiveDocument:
        App.closeDocument(App.ActiveDocument.Name)
    doc = App.newDocument('wodox')
    make_spreadsheets(doc)
    top = build_top_plate(doc)
    bottom = build_bottom_plate(doc)
    touchpad = build_touchpad(doc)
    top_print = build_top_print(doc, top)
    bottom_print = build_bottom_print(doc, bottom)

    right_offset = (touchpad_layout()['right_offset0']
                    + 2 * PARAM['GAP'])
    top_print_r = mirror_print(doc, top_print, 'TopPlate_R_Print',
                               'Top plate print (right, tilted)', right_offset)
    bottom_print_r = mirror_print(doc, bottom_print, 'BottomPlate_R_Print',
                                  'Bottom plate print (right, wedge + tilt)',
                                  right_offset)
    assembly = build_assembly(doc, top, bottom_print, touchpad, right_offset)

    pcb = build_pcb_reference(doc)
    fit = build_fit_check(doc, top, bottom, pcb)

    params_group = doc.addObject('App::DocumentObjectGroup', 'ParametersGroup')
    params_group.Label = 'Parameters (edit, then re-run this script)'
    for name in ('Parameters', 'Switches', 'Screws'):
        params_group.addObject(doc.getObject(name))

    design_group = doc.addObject('App::DocumentObjectGroup', 'DesignGroup')
    design_group.Label = 'Design bodies (left half)'
    for name in ('TopPlate_L', 'BottomPlate_L', 'Touchpad',
                 'TP_SideProfile', 'TP_EndProfile'):
        obj = doc.getObject(name)
        if obj:
            design_group.addObject(obj)

    print_group = doc.addObject('App::DocumentObjectGroup', 'PrintGroup')
    print_group.Label = 'Print-ready parts (export one by one)'
    for name in ('TopPlate_L_Print', 'TopPlate_R_Print',
                 'BottomPlate_L_Print', 'BottomPlate_R_Print', 'Touchpad'):
        obj = doc.getObject(name)
        if obj:
            print_group.addObject(obj)

    fit_group = doc.addObject('App::DocumentObjectGroup', 'FitCheckGroup')
    fit_group.Label = 'PCB fit check (local stack)'
    for obj in [pcb] + fit:
        if obj:
            fit_group.addObject(obj)

    for obj in doc.Objects:
        obj.Visibility = False
    assembly.Visibility = True
    touchpad.Visibility = False
    top_print.Visibility = False
    bottom_print.Visibility = False
    for obj in fit:
        obj.Visibility = False
    pcb.Visibility = False

    doc.recompute()
    doc.saveAs(OUT_FILE)
    return (doc, top, bottom, top_print, bottom_print, touchpad, assembly,
            pcb, fit)


def _run_as_script():
    if __name__ == '__main__':
        return True
    return (SCRIPT_FILE is not None and len(sys.argv) > 1
            and os.path.abspath(sys.argv[1]) == SCRIPT_FILE)


if _run_as_script():
    doc, top, bottom, top_print, bottom_print, touchpad, assembly, pcb, fit = build()
    print('Built:', top.Name, top.Shape.Volume, bottom.Name, bottom.Shape.Volume,
          top_print.Name, top_print.Shape.Volume,
          bottom_print.Name, bottom_print.Shape.Volume,
          touchpad.Name, touchpad.Shape.Volume)
    print('Assembly bbox:', assembly.Shape.optimalBoundingBox())
    print('Saved:', OUT_FILE)
