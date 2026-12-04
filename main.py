# THE WORLD TODAY - Friday 4 December 2026
# A program that draws, in code only, a one-page newspaper front page summing
# up the world's news of Friday 4 December 2026, and writes it to
# /output/entry.png (1024x1024 PNG, under 1 MiB). Python 3.13 standard library
# only. No network, no clock, no randomness: two runs write byte-identical
# output. MIT licensed.
import os
import struct
import zlib
from pathlib import Path

W, H = 1024, 1024

# ------------------------------------------------------------------ palette
PAPER = (247, 243, 232)
INK = (25, 25, 25)
RED = (179, 38, 30)
GREY = (107, 107, 107)
RULE = (201, 194, 176)
LAND = (214, 207, 185)
LANDLINE = (122, 112, 88)
SEA = (233, 230, 214)
WHITE = (255, 255, 255)

# ------------------------------------------------------------------ canvas
# One flat RGB buffer; every drawing helper writes into it.
canvas = bytearray(W * H * 3)


def set_px(x, y, colour):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        canvas[i] = colour[0]
        canvas[i + 1] = colour[1]
        canvas[i + 2] = colour[2]


def fill_all(colour):
    for y in range(H):
        row = y * W * 3
        for x in range(W):
            canvas[row + x * 3] = colour[0]
            canvas[row + x * 3 + 1] = colour[1]
            canvas[row + x * 3 + 2] = colour[2]


def fill_rect(x, y, w, h, colour):
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = yy * W * 3
        for xx in range(x0, x1):
            canvas[base + xx * 3] = colour[0]
            canvas[base + xx * 3 + 1] = colour[1]
            canvas[base + xx * 3 + 2] = colour[2]


def hline(x0, x1, y, colour):
    if x0 > x1:
        x0, x1 = x1, x0
    for x in range(max(0, x0), min(W, x1 + 1)):
        set_px(x, y, colour)


def vline(x, y0, y1, colour):
    if y0 > y1:
        y0, y1 = y1, y0
    for y in range(max(0, y0), min(H, y1 + 1)):
        set_px(x, y, colour)


def outline_rect(x, y, w, h, colour):
    hline(x, x + w - 1, y, colour)
    hline(x, x + w - 1, y + h - 1, colour)
    vline(x, y, y + h - 1, colour)
    vline(x + w - 1, y, y + h - 1, colour)


def draw_line(x0, y0, x1, y1, colour):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        set_px(x0, y0, colour)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def fill_circle(cx, cy, r, colour):
    for yy in range(cy - r, cy + r + 1):
        for xx in range(cx - r, cx + r + 1):
            if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                set_px(xx, yy, colour)


def fill_polygon(points, colour):
    # Scanline even-odd fill over integer pixel rows.
    if len(points) < 3:
        return
    ys = [p[1] for p in points]
    for y in range(max(0, min(ys)), min(H, max(ys) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(int(x0 + (y - y0) * (x1 - x0) / (y1 - y0)))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            for x in range(max(0, nodes[k]), min(W, nodes[k + 1] + 1)):
                set_px(x, y, colour)


def outline_polygon(points, colour):
    n = len(points)
    for i in range(n):
        x0, y0 = points[i]
        x1, y1 = points[(i + 1) % n]
        draw_line(x0, y0, x1, y1, colour)


# ------------------------------------------------------------------ 5x7 font
# Each glyph is 7 rows of 5 bits, written fresh for this entry.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(x, y, s, scale, colour):
    # The bitmap font holds capitals only; render everything upper-case,
    # which also matches the newspaper style.
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "1":
                    fill_rect(cx + col * scale, y + row * scale, scale, scale, colour)
        cx += 6 * scale
    return cx


def draw_text_centred(cx, y, s, scale, colour):
    draw_text(cx - text_width(s, scale) // 2, y, s, scale, colour)


def wrap_text(s, scale, max_w):
    words = s.split(" ")
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if text_width(trial, scale) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines

# ------------------------------------------------------------------ world map
# Map frame and equirectangular projection (lon -180..180, lat 83..-58).
MAP_X0, MAP_X1 = 24, 1000
MAP_Y0, MAP_Y1 = 124, 316


def project(lon, lat):
    x = MAP_X0 + (lon + 180.0) / 360.0 * (MAP_X1 - MAP_X0)
    y = MAP_Y0 + (83.0 - lat) / 141.0 * (MAP_Y1 - MAP_Y0)
    return (int(round(x)), int(round(y)))


def project_poly(coords):
    return [project(lon, lat) for lon, lat in coords]


# Simplified continent outlines (lon, lat), drawn fresh for this entry.
NORTH_AMERICA = [(-168, 66), (-165, 60), (-158, 58), (-152, 60), (-140, 60),
                 (-135, 57), (-130, 54), (-125, 49), (-124, 42), (-120, 34),
                 (-114, 29), (-110, 24), (-105, 20), (-97, 16), (-94, 17),
                 (-90, 14), (-86, 12), (-83, 9), (-79, 9), (-81, 13),
                 (-84, 16), (-87, 21), (-90, 21), (-91, 19), (-96, 19),
                 (-97, 22), (-97, 26), (-93, 30), (-89, 30), (-84, 30),
                 (-81, 26), (-80, 32), (-76, 35), (-74, 39), (-70, 42),
                 (-68, 45), (-65, 44), (-60, 47), (-55, 47), (-60, 50),
                 (-65, 52), (-60, 55), (-64, 58), (-68, 58), (-72, 62),
                 (-78, 62), (-85, 66), (-92, 66), (-95, 69), (-110, 68),
                 (-125, 70), (-140, 70), (-155, 71), (-165, 68)]
GREENLAND = [(-58, 64), (-52, 60), (-45, 60), (-40, 64), (-32, 68),
             (-25, 70), (-20, 74), (-25, 78), (-35, 80), (-55, 80),
             (-60, 76), (-62, 70)]
SOUTH_AMERICA = [(-79, 9), (-77, 4), (-80, -3), (-81, -6), (-77, -12),
                 (-72, -18), (-70, -23), (-70, -30), (-72, -37), (-73, -44),
                 (-74, -50), (-70, -54), (-66, -55), (-68, -50), (-65, -45),
                 (-62, -40), (-58, -34), (-52, -32), (-48, -28), (-41, -23),
                 (-35, -18), (-35, -9), (-40, -3), (-44, -2), (-50, 0),
                 (-53, 4), (-58, 6), (-62, 9), (-68, 11), (-72, 12), (-76, 10)]
AFRICA = [(-6, 35), (-10, 31), (-15, 27), (-17, 21), (-17, 15), (-15, 11),
          (-12, 8), (-8, 5), (-4, 5), (0, 6), (6, 4), (9, 4), (9, -1),
          (12, -5), (13, -10), (12, -17), (14, -22), (16, -28), (19, -34),
          (26, -34), (32, -29), (35, -24), (36, -18), (40, -15), (40, -10),
          (42, -4), (46, -1), (51, 2), (51, 11), (48, 11), (44, 11),
          (40, 15), (38, 18), (37, 22), (35, 28), (33, 31), (30, 31),
          (25, 32), (20, 32), (15, 32), (11, 34), (10, 37), (5, 37), (0, 36)]
EURASIA = [(-9, 37), (-9, 43), (-2, 44), (-1, 46), (-4, 48), (0, 50),
           (3, 51), (7, 54), (8, 57), (11, 58), (10, 59), (6, 58), (5, 60),
           (10, 62), (13, 64), (18, 69), (25, 71), (31, 70), (36, 66),
           (40, 67), (45, 68), (50, 69), (55, 69), (60, 69), (66, 70),
           (70, 72), (75, 73), (80, 73), (85, 74), (95, 76), (105, 77),
           (110, 74), (115, 73), (125, 72), (135, 72), (145, 72), (155, 70),
           (162, 69), (170, 67), (178, 65), (178, 62), (170, 60), (162, 58),
           (160, 55), (158, 52), (156, 50), (152, 58), (148, 59), (142, 59),
           (141, 52), (140, 47), (138, 44), (135, 43), (132, 42), (130, 42),
           (127, 40), (126, 38), (124, 40), (122, 38), (120, 34), (121, 30),
           (120, 27), (118, 25), (112, 22), (109, 20), (108, 18), (106, 15),
           (105, 9), (104, 9), (102, 8), (100, 7), (98, 10), (96, 15),
           (93, 18), (91, 22), (89, 22), (87, 21), (84, 19), (82, 17),
           (80, 15), (80, 10), (77, 8), (75, 11), (73, 16), (71, 20),
           (69, 22), (67, 24), (65, 25), (62, 25), (59, 25), (57, 26),
           (55, 26), (53, 27), (51, 28), (50, 29), (48, 30), (50, 26),
           (52, 25), (54, 24), (56, 26), (58, 24), (59, 22), (57, 20),
           (55, 18), (53, 17), (51, 17), (49, 16), (47, 15), (44, 13),
           (43, 12), (42, 15), (40, 16), (39, 21), (38, 24), (37, 28),
           (35, 29), (34, 31), (36, 36), (34, 36), (30, 36), (28, 37),
           (26, 38), (23, 36), (22, 37), (20, 39), (19, 42), (17, 40),
           (15, 40), (14, 42), (12, 44), (10, 44), (8, 44), (6, 43),
           (3, 43), (0, 40), (-2, 37), (-6, 36)]
BRITAIN = [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)]
JAPAN = [(130, 31), (132, 33), (135, 34), (137, 35), (139, 37), (140, 39),
         (141, 41), (142, 43), (144, 44), (143, 42), (141, 40), (139, 38),
         (137, 37), (135, 35), (133, 34), (131, 33)]
BORNEO = [(109, 1), (113, 4), (117, 6), (119, 0), (117, -3), (113, -3), (110, -2)]
SUMATRA = [(95, 5), (100, 0), (104, -3), (106, -6), (103, -4), (99, 1)]
JAVA = [(105, -6), (110, -7), (114, -7), (114, -9), (108, -8)]
NEW_GUINEA = [(131, -1), (136, -2), (141, -3), (146, -6), (147, -8),
              (143, -8), (138, -7), (133, -4)]
PHILIPPINES = [(120, 18), (122, 17), (122, 14), (120, 13), (121, 11),
               (123, 10), (122, 13)]
AUSTRALIA = [(113, -22), (114, -30), (115, -33), (118, -35), (124, -33),
             (129, -32), (132, -32), (135, -35), (138, -35), (140, -38),
             (145, -38), (150, -37), (153, -32), (153, -27), (150, -22),
             (146, -19), (142, -15), (142, -11), (140, -17), (136, -15),
             (135, -12), (132, -11), (130, -13), (126, -14), (122, -17),
             (118, -20)]
NEW_ZEALAND = [(167, -45), (170, -43), (173, -41), (175, -38), (177, -38),
               (175, -40), (172, -42), (168, -46)]
CONTINENTS = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, AFRICA, EURASIA,
              BRITAIN, JAPAN, BORNEO, SUMATRA, JAVA, NEW_GUINEA,
              PHILIPPINES, AUSTRALIA, NEW_ZEALAND]


def draw_map():
    fill_rect(MAP_X0, MAP_Y0, MAP_X1 - MAP_X0, MAP_Y1 - MAP_Y0, SEA)
    for poly in CONTINENTS:
        px = project_poly(poly)
        fill_polygon(px, LAND)
        outline_polygon(px, LANDLINE)
    outline_rect(MAP_X0, MAP_Y0, MAP_X1 - MAP_X0, MAP_Y1 - MAP_Y0, RULE)


def draw_dot(number, lon, lat, dx=0, dy=0):
    tx, ty = project(lon, lat)
    cx, cy = tx + dx, ty + dy
    if dx or dy:
        draw_line(cx, cy, tx, ty, GREY)
        fill_circle(tx, ty, 2, GREY)
    fill_circle(cx, cy, 11, RED)
    label = str(number)
    if len(label) == 1:
        draw_text(cx - 5, cy - 7, label, 2, WHITE)
    else:
        draw_text(cx - 5, cy - 3, label, 1, WHITE)

# ------------------------------------------------------------------ the news
# 12 featured stories, all reported on Friday 4 December 2026.
# (headline, summary, lon, lat, dot offset dx, dy)
FEATURED = [
    ("KIM HEADS HOME AS BEIJING VISIT ENDS",
     "North Korea's Kim Jong Un returns home on Friday after his first state visit to China, saying ties reached a new stage.",
     116.4, 39.9, 0, 0),
    ("SENATE GRILLS NVIDIA CHIEF OVER CHINA",
     "Nvidia chief Jensen Huang faces the Senate Banking Committee over the firm's China business and national security.",
     -77.0, 38.9, 0, 0),
    ("INDIA PASSES LANDMARK BILLS TO REDRAW MAP",
     "Parliament approves bills to expand legislatures, redraw the electoral map and reserve a third of seats for women.",
     77.2, 28.6, 0, 0),
    ("TRUMP OPENS TSMC PLANT IN ARIZONA",
     "The president speaks at the chipmaker's Arizona groundbreaking, then at the Reagan National Defense Forum in California.",
     -112.0, 33.4, 0, 0),
    ("STRONGEST EL NINO ON RECORD TO PEAK",
     "The UN says the strongest El Nino ever recorded is set to peak in December and January.",
     6.1, 46.2, 0, 0),
    ("UAE QUITS SUDAN PEACE GROUP",
     "The Emirates withdraws from the Quad working on Sudan, citing differences over how to reach peace.",
     54.4, 24.5, 0, 0),
    ("UN SEEKS $2.8BN TO FIGHT HUNGER",
     "The UN appeals for $2.8 billion as famine risk grows across the Horn of Africa.",
     36.8, -1.3, 0, 0),
    ("QUAKE SHAKES CENTRAL TURKEY",
     "A magnitude 5.5 earthquake strikes Corum province, the disaster agency says.",
     34.8, 40.5, -18, -16),
    ("EISENKOT BACK IN BID TO OUST NETANYAHU",
     "Israel's Eisenkot is back on track in his bid to oust Netanyahu after a brief coalition snag.",
     35.2, 31.8, 0, 0),
    ("RUSSIA SUMMONS WESTERN ENVOYS",
     "Moscow summons the French and British ambassadors over a fake transcript of a leaders' call.",
     37.6, 55.8, 0, 0),
    ("GUKESH DRAWS GAME SEVEN IN GENEVA",
     "The world champion draws with Sindarov in game seven of the world chess championship in Geneva.",
     6.1, 46.2, 27, -16),
    ("AI PROOF OF RIEMANN STIRS PRIZE ROW",
     "An AI-assisted proof of the Riemann hypothesis raises questions over the $1m Clay prize.",
     -71.1, 42.4, 21, -17),
]

# 23 more real stories of Friday 4 December 2026, numbered 13-35.
ALSO = [
    "Senate passes Epstein bill unanimously",
    "Musk pledges two SpaceX shares for every US child",
    "Vance lays out early 2028 pitch",
    "Schumer reelected Senate Democratic leader",
    "Trump secures 300th judge appointment",
    "Big Tech warns AI is outrunning encryption",
    "Norway party moves to axe Nobel Peace Prize chief",
    "Nepal flood toll jumps to 5,366",
    "Nepal declares 3,915 missing in floods dead",
    "Nepal unveils Kathmandu Valley Vision 2040",
    "ADB approves $350m education package for Bangladesh",
    "South Korea unveils EV plan to 2030",
    "German EV sales top hybrids in November",
    "Torino FC marks 120 years",
    "Rubio warns Ukraine war could spill over at NATO",
    "Kenya court backs case against election chief",
    "Romania leader rejects corruption speech reading",
    "Ecuador journalist's murder condemned",
    "CAT 2026 answer key released in India",
    "Abhishek Sharma stars for India",
    "Gagan Narang confirmed as next Olympic chief in India",
    "US court clears way for Fort Hood gunman's execution",
    "UK asylum rules could cost taxpayers 1bn pounds, council warns",
]

SOURCES = "Sources: Reuters, AP, BBC, AFP, Al Jazeera, The Hindu, Washington Post, ESPN"


# ------------------------------------------------------------------ layout
def build():
    fill_all(PAPER)

    # Masthead.
    draw_text_centred(W // 2, 14, "THE WORLD TODAY", 7, INK)
    draw_text_centred(W // 2, 72, "FRIDAY 4 DECEMBER 2026", 3, RED)
    draw_text_centred(W // 2, 100, "35 STORIES FROM EVERY CONTINENT - ONE DAY'S NEWS", 1, GREY)
    hline(24, 1000, 114, INK)
    hline(24, 1000, 117, INK)

    # Numbered world map.
    draw_map()
    for i, item in enumerate(FEATURED, start=1):
        draw_dot(i, item[2], item[3], item[4], item[5])
    draw_text(24, 322, "WHERE THE NEWS HAPPENED - NUMBERED BY STORY", 1, GREY)

    # Featured stories, two columns of six.
    draw_text(24, 338, "THE DAY'S NEWS", 3, INK)
    col_x = [24, 524]
    row_y = 368
    row_h = 73
    for idx, item in enumerate(FEATURED):
        col = idx // 6
        row = idx % 6
        x = col_x[col]
        y = row_y + row * row_h
        head, summ = item[0], item[1]
        draw_text(x, y, str(idx + 1), 3, RED)
        head_lines = wrap_text(head, 2, 436)
        assert len(head_lines) <= 2, "headline too long: %s" % head
        hy = y
        for line in head_lines:
            draw_text(x + 40, hy, line, 2, INK)
            hy += 16
        summ_lines = wrap_text(summ, 1, 436)
        assert len(summ_lines) <= 2, "summary too long: %s" % summ
        sy = hy + 2
        for line in summ_lines:
            draw_text(x + 40, sy, line, 1, INK)
            sy += 9

    # Also on Friday, two columns.
    draw_text(24, 818, "ALSO ON FRIDAY", 2, INK)
    for j, item in enumerate(ALSO):
        col = 0 if j < 12 else 1
        row = j if j < 12 else j - 12
        x = col_x[col]
        y = 844 + row * 11
        label = "%d. %s" % (13 + j, item)
        assert text_width(label, 1) <= 476, "also item too long: %s" % label
        draw_text(x, y, str(13 + j) + ".", 1, RED)
        draw_text(x + 24, y, item, 1, INK)

    # Foot.
    hline(24, 1000, 986, INK)
    draw_text(24, 994, SOURCES, 1, GREY)


# ------------------------------------------------------------------ PNG out
def chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def encode_png():
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas[y * W * 3:(y + 1) * W * 3]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    build()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "entry.png").write_bytes(encode_png())


if __name__ == "__main__":
    main()
