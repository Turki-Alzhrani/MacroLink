"""MacroLink V1.1 — shared parameters (mm).
Board coordinates: origin = PCB top-left corner seen from above with OLED top-left
and USB-C at the bottom; bx → right, by → down. Model coords: X = bx, Y = 80 - by.
ALL POSITIONS ARE PHOTO ESTIMATES (photo 05, perspective-corrected) until measured."""

PCB_W, PCB_L, PCB_T = 60.0, 80.0, 1.6

# tactile buttons 12x12 (body), centres  (B1 TL, B2 TR, B3 BL, B4 BR)
BTN = {'B1': (6.50, 50.10), 'B2': (21.74, 50.10), 'B3': (6.50, 67.88), 'B4': (21.74, 67.88)}
BTN_BODY = 12.0
BTN_H = 8.0          # stem top above PCB top
BTN_STEM = 3.5       # square stem side (estimate)

# OLED module 0.96" SSD1306 (typical 27.3 x 27.8), header on top edge
OLED_C = (10.20, 17.90)        # module centre
OLED_W, OLED_L = 27.3, 27.8
OLED_GLASS_H = 17.0            # glass top above PCB top
OLED_PCB_Z = 15.0              # underside of OLED pcb above PCB top (estimate)
OLED_HOLES = [(-11.75, -11.9), (11.75, -11.9), (-11.75, 11.9), (11.75, 11.9)]  # rel. to centre
OLED_HOLE_D = 2.0
OLED_ACTIVE = (21.74, 10.86)   # nominal active area
OLED_ACTIVE_C = (10.20, 16.20) # estimated centre of active area

# ESP32 DevKit 30 pin USB-C
ESP_C = (43.90, 52.20)
ESP_W, ESP_L = 28.5, 52.0
ESP_TOP_H = 23.0               # tallest point above PCB top (user estimate 20–23)
USB_CX = 44.0
USB_W, USB_H = 9.0, 3.3        # connector
USB_TIP_BY = 82.3              # connector tip (beyond PCB bottom edge at 80)
USB_Z = 14.5                   # connector centre above PCB top (estimate)

# PCB mounting holes
MH = [(2.5, 2.5), (57.5, 2.5), (2.5, 77.5), (57.5, 77.5)]
MH_D = 2.2


def M(bx, by):
    """board coords → model XY"""
    return bx, PCB_L - by
