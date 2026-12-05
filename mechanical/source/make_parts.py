"""MacroLink V1.1 enclosure — Base, Top Cover, Button Extension(s), OLED Support.
Model frame: X right, Y up (Y=0 at PCB bottom edge / USB side), Z up (Z=0 = underside of base).
All component positions come from params.py (photo estimates until measured)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mesh25d import Canvas, Part, write_stl, write_3mf
from params import *
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
H = 0.05

# ---------------- global stack (Z) ----------------
FLOOR = 2.0
WIRE = 5.0                      # free space under PCB for wires / solder
Z_PCB_BOT = FLOOR + WIRE        # 7.0
Z_PCB_TOP = Z_PCB_BOT + PCB_T   # 8.6
Z_SPLIT = Z_PCB_BOT             # base / cover joint
LID_T = 2.0
ESP_CLEAR = 1.5                               # clearance above tallest ESP32 part (asked 1–2)
Z_CEIL = Z_PCB_TOP + ESP_TOP_H + ESP_CLEAR     # inner ceiling
Z_TOP = Z_CEIL + LID_T                        # 34.5 outer top
WALL = 2.0
# ---------------- outline (XY) ----------------
IN_X0, IN_X1, IN_Y0, IN_Y1 = -5.5, 65.5, -5.5, 85.5
OUT_X0, OUT_X1, OUT_Y0, OUT_Y1 = IN_X0 - WALL, IN_X1 + WALL, IN_Y0 - WALL, IN_Y1 + WALL
R_OUT, R_IN = 6.0, 4.0
CORNERS = [(-2.5, -2.5), (62.5, -2.5), (-2.5, 82.5), (62.5, 82.5)]   # lid screw posts
POST_D = 6.0
# ---------------- buttons / extensions ----------------
HOLE_CL = 0.25                  # radial clearance per side (test 0.2 / 0.3 with Button_Fit_Test)
SHAFT_D = 8.0
HOLE_D = SHAFT_D + 2 * HOLE_CL
TUBE_OD = HOLE_D + 3.0
FLANGE_D, FLANGE_T = 11.0, 1.2
RECESS_D, RECESS_DEPTH = 5.4, 2.0
PROTRUDE = 1.0                  # extension top above cover
Z_STEM = Z_PCB_TOP + BTN_H      # 16.6
Z_EXT_BOT = Z_STEM - RECESS_DEPTH
Z_TUBE_BOT = Z_EXT_BOT + FLANGE_T + 0.5      # 0.5 mm gap → never pre-presses
Z_EXT_TOP = Z_TOP + PROTRUDE
# ---------------- OLED ----------------
Z_GLASS = Z_PCB_TOP + OLED_GLASS_H            # 25.6
Z_OLED_BOT = Z_PCB_TOP + OLED_PCB_Z           # 23.6 (underside of OLED pcb)
# window = visible area + 0.25/side, centred on the VISIBLE area.
# PROVISIONAL until measured: VIS_W/VIS_H and VIS_OFF (offset of visible-area centre from module centre, board coords)
VIS_W, VIS_H = 25.0, 17.0
VIS_OFF = (0.0, 0.0)
WIN_W, WIN_H = VIS_W + 0.5, VIS_H + 0.5
WIN_C = M(OLED_C[0] + VIS_OFF[0], OLED_C[1] + VIS_OFF[1])
BEZEL_T = 1.0                   # inner frame wall thickness
HDR_KEEP = (M(OLED_C[0] - 6.0, 6.0 + 1.6), M(OLED_C[0] + 6.0, 6.0 - 1.6))   # header pin strip (estimate)
HDR_TOP = Z_OLED_BOT + 1.2 + 2.5
# OLED lower mounting holes (far side from header)
OH = [M(OLED_C[0] + dx, OLED_C[1] + dy) for dx, dy in OLED_HOLES if dy > 0]
# ---------------- USB ----------------
Z_USB = Z_PCB_TOP + USB_Z
USB_OPEN = (14.0, 8.5)

BTN_M = {k: M(*v) for k, v in BTN.items()}
MH_M = [M(*p) for p in MH]
ESP_X0, ESP_X1 = ESP_C[0] - ESP_W / 2, ESP_C[0] + ESP_W / 2
SCREW_HOLES = [p for p in MH_M if not (ESP_X0 <= p[0] <= ESP_X1 and p[1] < 80 - (ESP_C[1] - ESP_L / 2))]
PIN_HOLES = [p for p in MH_M if p not in SCREW_HOLES]

LEG_L = (-3.6, -0.6)            # OLED support left leg X range (outside PCB edge)
SUP_Y = (OH[0][1] - 2.2, OH[0][1] + 2.2)


def canvas():
    return Canvas(OUT_X0 - 1, OUT_Y0 - 1, OUT_X1 + 1, OUT_Y1 + 1, h=H)


# ====================== BASE ======================
def make_base():
    c = canvas(); p = Part(c, 'base')
    outer = c.rrect(OUT_X0, OUT_Y0, OUT_X1, OUT_Y1, R_OUT)
    inner = c.rrect(IN_X0, IN_Y0, IN_X1, IN_Y1, R_IN)
    p.add(outer, 0, FLOOR)
    shelf = c.rrect(IN_X0 + 1.45, IN_Y0 + 1.45, IN_X1 - 1.45, IN_Y1 - 1.45, R_IN - 1.45)
    p.add(outer & ~shelf, FLOOR, Z_SPLIT)          # wall thickened so the lip has support
    # alignment lip inside the cover wall (0.25 clearance, 1.2 thick, 2.2 high)
    lip = c.rrect(IN_X0 + 0.25, IN_Y0 + 0.25, IN_X1 - 0.25, IN_Y1 - 0.25, R_IN - 0.25) & \
        ~c.rrect(IN_X0 + 1.45, IN_Y0 + 1.45, IN_X1 - 1.45, IN_Y1 - 1.45, R_IN - 1.45)
    for x, y in CORNERS:
        lip &= ~c.circle(x, y, POST_D + 0.8)
    p.add(lip, Z_SPLIT, Z_SPLIT + 2.2)
    # corner bosses with M2 clearance + counterbore from below
    for x, y in CORNERS:
        p.add(c.circle(x, y, POST_D), FLOOR, Z_SPLIT)
        p.sub(c.circle(x, y, 2.4), -1, Z_SPLIT + 1)
        p.sub(c.circle(x, y, 4.4), -1, 1.4)
    # PCB standoffs: screws (M2 self-tap) and one locating pin under the ESP32
    for x, y in SCREW_HOLES:
        p.add(c.circle(x, y, 5.5), FLOOR, Z_PCB_BOT)
        p.sub(c.circle(x, y, 1.8), 1.0, Z_PCB_BOT + 1)
    for x, y in PIN_HOLES:
        p.add(c.circle(x, y, 5.5), FLOOR, Z_PCB_BOT)
        p.add(c.circle(x, y, 1.7), Z_PCB_BOT, Z_PCB_TOP - 0.2)
    # socket for the OLED support left leg
    lx0, lx1 = LEG_L
    rim = c.rect(lx0 - 0.3 - 1.2, SUP_Y[0] - 0.3 - 1.2, lx1 + 0.3 + 1.2, SUP_Y[1] + 0.3 + 1.2) & \
        ~c.rect(lx0 - 0.3, SUP_Y[0] - 0.3, lx1 + 0.3, SUP_Y[1] + 0.3)
    p.add(rim & inner, FLOOR, FLOOR + 2.0)
    # engraved label on the underside
    p.sub(c.text('MacroLink V1.1', 30, 50, 5, mirror=True, **TXT_KW), -1, 0.6)
    p.sub(c.text('Eng.Turki07', 30, 41, 4.5, mirror=True, **TXT_KW), -1, 0.6)
    return p


# ====================== TOP COVER (assembled orientation) ======================
FONT = '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
TXT_KW = dict(font_path=FONT, tracking=0.4, thicken=0.20)
TXT_D = 0.7                     # raised height / engrave depth
COLX = 48.5
TITLES = [('MacroLink', COLX, 70.0, 4.5), ('V1.1', COLX, 63.0, 4.5), ('Eng.Turki07', COLX, 2.0, 4.0)]


def cover_texts():
    out = list(TITLES)
    for k, (x, y) in BTN_M.items():
        out.append((k, x, y - HOLE_D / 2 - 0.8 - 2.1 - 0.4, 4.0))
    return out


def make_cover(raised=False):
    c = canvas(); p = Part(c, 'cover')
    outer = c.rrect(OUT_X0, OUT_Y0, OUT_X1, OUT_Y1, R_OUT)
    inner = c.rrect(IN_X0, IN_Y0, IN_X1, IN_Y1, R_IN)
    p.add(outer & ~inner, Z_SPLIT, Z_CEIL)
    p.add(outer, Z_CEIL, Z_TOP)
    keep = c.empty()
    # screw posts
    for x, y in CORNERS:
        p.add(c.circle(x, y, POST_D) & outer, Z_SPLIT, Z_CEIL)
        p.sub(c.circle(x, y, 1.8), Z_SPLIT - 1, Z_SPLIT + 10)
    # OLED window + inner frame (bezel) down to 0.6 mm above the glass, never touching it
    wx, wy = WIN_C
    ring = c.rect_c(wx, wy, WIN_W + 2 * BEZEL_T, WIN_H + 2 * BEZEL_T)
    p.add(ring, Z_GLASS + 0.6, Z_CEIL)
    hdr = c.rect(*HDR_KEEP[0], *HDR_KEEP[1])
    hdr_grow = c.rect(HDR_KEEP[0][0] - 0.5, HDR_KEEP[0][1] - 0.5, HDR_KEEP[1][0] + 0.5, HDR_KEEP[1][1] + 0.5)
    p.sub(ring & hdr_grow, Z_GLASS, HDR_TOP + 0.5)          # frame stays clear of header pins
    p.sub(c.rect_c(wx, wy, WIN_W, WIN_H), Z_GLASS, Z_TOP + 1)
    for k, e in enumerate((0.4, 0.8, 1.2)):
        p.sub(c.rrect_c(wx, wy, WIN_W + 2 * e, WIN_H + 2 * e, 0.3 + e), Z_TOP - 1.2 + 0.4 * k, Z_TOP + 1)
    keep |= c.rect_c(wx, wy, WIN_W + 3.4, WIN_H + 3.4)
    # button guide tubes + holes
    for k, (x, y) in BTN_M.items():
        p.add(c.circle(x, y, TUBE_OD), Z_TUBE_BOT, Z_CEIL)
        p.sub(c.circle(x, y, HOLE_D), Z_TUBE_BOT - 1, Z_TOP + 1)
        p.sub(c.circle(x, y, HOLE_D + 0.8), Z_TOP - 0.4, Z_TOP + 1)
        keep |= c.circle(x, y, HOLE_D + 1.6)
    # USB opening (PROVISIONAL until the replacement board is measured)
    ux = USB_CX
    z0, z1 = Z_USB - USB_OPEN[1] / 2, Z_USB + USB_OPEN[1] / 2
    p.sub(c.rect_c(ux, OUT_Y0 + 1.5, USB_OPEN[0] - 3.0, 6.0), z0, z1)
    p.sub(c.rect_c(ux, OUT_Y0 + 1.5, USB_OPEN[0] - 1.2, 6.0), z0 + 0.4, z1 - 0.4)
    p.sub(c.rect_c(ux, OUT_Y0 + 1.5, USB_OPEN[0], 6.0), z0 + 1.2, z1 - 1.2)
    # ventilation: vertical slots in the right wall beside the ESP32 (plastic only near antenna)
    for k in range(6):
        y = 14.0 + k * 5.0
        p.sub(c.rect_c(OUT_X1 - 1.0, y, 4.0, 1.8), Z_PCB_TOP + 9.0, Z_PCB_TOP + 19.0)
    # text
    txt = c.empty()
    edge = c.rrect(OUT_X0 + 1.2, OUT_Y0 + 1.2, OUT_X1 - 1.2, OUT_Y1 - 1.2, R_OUT - 1.2)
    for s_, x, y, hh in cover_texts():
        m = c.text(s_, x, y, hh, **TXT_KW)
        assert not (m & keep).any(), f'{s_} hits a hole/window'
        assert not (m & ~edge).any(), f'{s_} too close to edge'
        assert not (m & txt).any(), f'{s_} overlaps text'
        txt |= m
        if raised:
            p.add(m, Z_TOP, Z_TOP + TXT_D)
        else:
            p.sub(m, Z_TOP - TXT_D, Z_TOP + 1)
    return p


# ====================== BUTTON EXTENSION (print orientation = assembled) ======================
def make_extension(label, cx=0.0, cy=0.0):
    c = Canvas(cx - 7, cy - 7, cx + 7, cy + 7, h=0.025)
    p = Part(c, 'ext' + label)
    z0 = 0.0
    L = Z_EXT_TOP - Z_EXT_BOT
    p.add(c.circle(cx, cy, FLANGE_D), z0, z0 + FLANGE_T)
    p.add(c.circle(cx, cy, SHAFT_D), z0 + FLANGE_T, L - 0.6)
    p.add(c.circle(cx, cy, SHAFT_D - 0.4), L - 0.6, L - 0.3)
    p.add(c.circle(cx, cy, SHAFT_D - 0.8), L - 0.3, L)
    p.sub(c.circle(cx, cy, RECESS_D), -1, RECESS_DEPTH)
    p.sub(c.text(label, cx, cy, 4.2, bold=True), L - 0.6, L + 1)
    return p


# ====================== OLED SUPPORT (print frame: lying on its side) ======================
def make_oled_support():
    """Built in print frame: u = model X, v = model Z, w = model Y - SUP_Y[0].
    Bar under the far edge of the OLED, left leg to the base socket, right leg on the PCB,
    square 1.5 mm pins into the two lower OLED holes."""
    xs = [x for x, _ in OH]
    rx0, rx1 = xs[1] - 2.2, xs[1] + 2.2
    c = Canvas(LEG_L[0] - 1, FLOOR - 1, rx1 + 1, Z_OLED_BOT + 3, h=H)
    W = SUP_Y[1] - SUP_Y[0]
    p = Part(c, 'oled_support')
    bar_top_low = Z_OLED_BOT - 1.5
    p.add(c.rect(LEG_L[0], bar_top_low - 3.0, rx1, bar_top_low), 0, W)           # bar
    p.add(c.rect(LEG_L[0], FLOOR + 0.0, LEG_L[1], bar_top_low), 0, W)             # left leg → floor
    p.add(c.rect(rx0, Z_PCB_TOP, rx1, bar_top_low), 0, W)                          # right leg → PCB top
    for x in xs:   # contact pads + pins
        p.add(c.rect(x - 2.0, bar_top_low - 0.1, x + 2.0, Z_OLED_BOT), 0, W)
        p.add(c.rect(x - 0.75, Z_OLED_BOT - 0.1, x + 0.75, Z_OLED_BOT + 1.0), W / 2 - 0.75, W / 2 + 0.75)
    return p


def make_button_fit_test():
    """Short guide section (2 mm plate + 10 mm tubes, printed like the cover: plate on bed)
    with radial clearances 0.2 and 0.3, plus two short test extensions."""
    c = Canvas(-2, -2, 60, 22, h=0.025)
    p = Part(c, 'btn_fit_plate')
    p.add(c.rrect(0, 0, 32, 18, 3), 0, 2.0)
    for k, cl in enumerate((0.2, 0.3)):
        x = 8 + k * 16
        d = SHAFT_D + 2 * cl
        p.add(c.circle(x, 9, d + 3.0), 2.0, 12.0)
        p.sub(c.circle(x, 9, d), -1, 13)
        p.sub(c.circle(x, 9, d + 0.8), -1, 0.4)
    p.sub(c.text('0.2', 8, 1.9, 2.6, mirror=True, **TXT_KW) & ~c.circle(8, 9, 9.6), -1, 0.6)
    p.sub(c.text('0.3', 24, 1.9, 2.6, mirror=True, **TXT_KW) & ~c.circle(24, 9, 9.6), -1, 0.6)
    exts = []
    for k in range(2):
        e = Part(c, f'btn_fit_ext{k}')
        x, y = 42 + k * 13, 9
        L = 2.0 + 10.0 + FLANGE_T + 0.5 + 4.0      # pokes 4 mm out of the plate face
        e.add(c.circle(x, y, FLANGE_D), 0, FLANGE_T)
        e.add(c.circle(x, y, SHAFT_D), FLANGE_T, L - 0.4)
        e.add(c.circle(x, y, SHAFT_D - 0.6), L - 0.4, L)
        e.sub(c.circle(x, y, RECESS_D), -1, RECESS_DEPTH)
        exts.append(e)
    return p, exts


def flip_cover(v):
    """rotate 180° about X: top face onto the bed (print orientation)"""
    out = v.copy()
    out[:, 1] = -v[:, 1]
    out[:, 2] = Z_TOP - v[:, 2]
    return out


def sup_to_model(v):
    """print frame (u,v,w) → model (X, Y, Z)"""
    return np.stack([v[:, 0], v[:, 2] + SUP_Y[0], v[:, 1]], 1)


def sup_to_print(v):
    out = v.copy(); out[:, 1] -= v[:, 1].min(); out[:, 2] -= v[:, 2].min(); return out


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    res = {}
    res['base'] = make_base().mesh()
    res['cover'] = make_cover(raised=False).mesh()
    res['cover_r'] = make_cover(raised=True).mesh()
    res['ext1'] = make_extension('1').mesh()
    exts = [make_extension(str(i + 1), cx=i * 14.0).mesh() for i in range(4)]
    res['sup'] = make_oled_support().mesh()

    def save(name, v, t, objs=None):
        write_stl(os.path.join(OUT, name + '.stl'), v, t)
        write_3mf(os.path.join(OUT, name + '.3mf'), objs or [(name, v, t)])

    vb, tb = res['base']; save('MacroLink_Base', vb, tb)
    vc, tc = res['cover']; vcp = flip_cover(vc); vcp[:, 1] -= vcp[:, 1].min(); save('MacroLink_Top_Cover_Engraved', vcp, tc)
    vr, tr_ = res['cover_r']; vrp = vr.copy(); vrp[:, 2] -= Z_SPLIT; save('MacroLink_Top_Cover_Raised', vrp, tr_)
    ve, te = res['ext1']; save('MacroLink_Button_Extension', ve, te)
    V = np.concatenate([v for v, t in exts]); off = np.cumsum([0] + [len(v) for v, t in exts[:-1]])
    T = np.concatenate([t + o for (v, t), o in zip(exts, off)])
    save('MacroLink_Button_Extensions_x4', V, T, [(f'Extension_{i+1}', v, t) for i, (v, t) in enumerate(exts)])
    fp, fe = make_button_fit_test()
    m0 = fp.mesh(); ms = [e.mesh() for e in fe]
    allm = [m0] + ms
    Vf = np.concatenate([v for v, t in allm]); offs = np.cumsum([0] + [len(v) for v, t in allm[:-1]])
    Tf = np.concatenate([t + o for (v, t), o in zip(allm, offs)])
    save('MacroLink_Button_Fit_Test', Vf, Tf, [('Fit_Plate', *m0), ('Fit_Ext_A', *ms[0]), ('Fit_Ext_B', *ms[1])])
    vs, ts = res['sup']; save('MacroLink_OLED_Support', sup_to_print(vs), ts)
    np.savez(os.path.join(OUT, '_asm.npz'), vb=vb, tb=tb, vc=vc, tc=tc, ve=ve, te=te,
             vs=sup_to_model(vs), ts=ts)
    print('stack: PCB bottom', Z_PCB_BOT, 'top', Z_PCB_TOP, 'ceiling', Z_CEIL, 'top', Z_TOP)
    print('extension length', round(Z_EXT_TOP - Z_EXT_BOT, 2), 'tube bottom', Z_TUBE_BOT,
          'screw holes', SCREW_HOLES, 'pin holes', PIN_HOLES, 'OLED holes', OH)
    print('outer size', OUT_X1 - OUT_X0, OUT_Y1 - OUT_Y0, Z_TOP)
