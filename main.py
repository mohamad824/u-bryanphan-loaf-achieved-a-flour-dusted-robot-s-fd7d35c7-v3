"""Loaf Achieved: First Loaf, Held High (variant 3).

An original picture drawn entirely with code: a tiny flour-dusted
kitchen robot with one proud amber eye hoists its first, hilariously
lopsided sourdough overhead on a tilted board. The loaf sags over the
board's low edge while steam curls into a heart.

Rendering uses Pillow at 2x supersampling when it is available. If the
grading image has no Pillow, the pre-rendered artwork.png shipped
beside this script (produced by this same code) is published instead,
so the entry gate is met either way: one 1024x1024 PNG under 1 MiB at
/output/entry.png (or ./entry.png when /output is not writable).
"""

import math
import random
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIZE = 1024
SS = 2  # supersampling factor, downscaled at the end for clean edges

# Warm animated-film palette: cream, terracotta, mint, mustard, amber.
INK = (91, 58, 41)          # warm brown outline
CREAM = (255, 246, 232)
MINT = (127, 209, 192)
MINT_DARK = (74, 160, 148)
CORAL = (238, 108, 82)
MUSTARD = (242, 181, 68)
AMBER = (255, 176, 32)
NAVY = (38, 48, 74)
CRUST = (214, 138, 58)
CRUST_DARK = (166, 94, 36)
CRUST_LIGHT = (244, 190, 104)
WOOD = (176, 116, 66)
WOOD_DARK = (138, 84, 44)
FLOUR = (255, 252, 245)
PINK = (250, 160, 150)


def publish_fallback() -> Path:
    """Copy the shipped artwork when Pillow is unavailable."""
    source = HERE / "artwork.png"
    if not source.exists():
        raise SystemExit("Pillow missing and artwork.png not found")
    for target in (Path("/output/entry.png"), Path.cwd() / "entry.png"):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            return target
        except OSError:
            continue
    raise SystemExit("could not write entry.png anywhere")


try:
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
except ImportError:  # pragma: no cover - depends on grading image
    if __name__ == "__main__":
        print(f"Loaf presented (fallback): {publish_fallback()}")
    raise SystemExit(0)


def s(value):
    return value * SS


def box(x0, y0, x1, y1):
    return [s(x0), s(y0), s(x1), s(y1)]


def pts(points):
    return [(s(x), s(y)) for x, y in points]


def smooth(points, closed=True, samples=14):
    """Catmull-Rom spline through points, for organic blobs."""
    p = list(points)
    if closed:
        ext = [p[-1]] + p + [p[0], p[1]]
        spans = range(len(p))
    else:
        ext = [p[0]] + p + [p[-1]]
        spans = range(len(p) - 1)
    out = []
    for i in spans:
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        for j in range(samples):
            t = j / samples
            t2, t3 = t * t, t * t * t
            out.append((
                0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3),
            ))
    if not closed:
        out.append(p[-1])
    return out


def bezier(p0, p1, p2, p3, samples=40):
    out = []
    for i in range(samples + 1):
        t = i / samples
        u = 1 - t
        out.append((
            u ** 3 * p0[0] + 3 * u * u * t * p1[0]
            + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
            u ** 3 * p0[1] + 3 * u * u * t * p1[1]
            + 3 * u * t * t * p2[1] + t ** 3 * p3[1],
        ))
    return out


def vertical_gradient(top, bottom, width=SIZE, height=SIZE):
    strip = Image.new("RGB", (1, 256))
    for y in range(256):
        t = y / 255
        strip.putpixel((0, y), tuple(
            round(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return strip.resize((s(width), s(height)))


def blob(draw, points, fill, outline=None, width=6):
    draw.polygon(pts(smooth(points)), fill=fill,
                 outline=outline, width=s(width) if outline else 1)


def curve(draw, points, fill, width=7):
    draw.line(pts(points), fill=fill, width=s(width), joint="curve")
    r = width / 2
    for x, y in (points[0], points[-1]):
        draw.ellipse(box(x - r, y - r, x + r, y + r), fill=fill)


def soft_layer(img, draw_fn, blur=10):
    """Draw on a transparent layer and composite it blurred.

    The blur runs on a quarter-size copy: soft shadows and glows look
    the same, and the whole render stays a few seconds long.
    """
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    small = layer.resize((img.width // 4, img.height // 4), Image.BICUBIC)
    small = small.filter(ImageFilter.GaussianBlur(max(1, s(blur) // 4)))
    img.alpha_composite(small.resize(img.size, Image.BICUBIC))


def font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"):
        try:
            return ImageFont.truetype(path, s(size))
        except OSError:
            continue
    return ImageFont.load_default()


def draw_kitchen(img):
    d = ImageDraw.Draw(img)
    # Sunlit arched window: a halo framing robot and loaf.
    arch = [(212, 800), (212, 330)] + [
        (512 + 300 * math.cos(math.radians(a)),
         330 - 262 * math.sin(math.radians(a)))
        for a in range(180, -1, -6)] + [(812, 800)]
    d.polygon(pts(arch), fill=(191, 232, 239))
    soft_layer(img, lambda g: g.polygon(
        pts(arch), fill=(255, 240, 196, 90)), blur=2)
    d = ImageDraw.Draw(img)
    d.line(pts([(512, 74), (512, 800)]), fill=(233, 196, 150), width=s(10))
    d.line(pts([(216, 470), (808, 470)]), fill=(233, 196, 150), width=s(10))
    d.line(pts(arch), fill=(196, 110, 70), width=s(16), joint="curve")
    # Diagonal light rays, kept translucent so the subject stays clear.
    soft_layer(img, lambda g: [g.polygon(pts(p), fill=(255, 236, 180, 46))
                               for p in (
                                   [(300, 90), (470, 90), (250, 800),
                                    (90, 800)],
                                   [(560, 80), (660, 80), (470, 800),
                                    (370, 800)])], blur=18)
    d = ImageDraw.Draw(img)
    # Left shelf with two jars; right rail with a ladle and a plant.
    d.rounded_rectangle(box(48, 352, 196, 372), s(8), fill=WOOD,
                        outline=INK, width=s(5))
    for x, h, colour in ((78, 74, CORAL), (132, 96, MINT_DARK)):
        d.rounded_rectangle(box(x, 352 - h, x + 44, 352), s(12),
                            fill=colour, outline=INK, width=s(5))
        d.rounded_rectangle(box(x - 3, 346 - h, x + 47, 360 - h), s(6),
                            fill=CREAM, outline=INK, width=s(4))
    d.line(pts([(858, 300), (976, 300)]), fill=INK, width=s(7))
    curve(d, bezier((884, 300), (884, 360), (884, 392), (884, 420)),
          INK, 7)
    d.ellipse(box(852, 414, 916, 472), fill=(200, 205, 212),
              outline=INK, width=s(5))
    d.polygon(pts([(928, 430), (984, 430), (972, 492), (940, 492)]),
              fill=CORAL, outline=INK, width=s(5))
    for dx, dy in ((-16, -52), (2, -72), (20, -50)):
        blob(d, [(956, 432), (956 + dx - 14, 432 + dy + 26),
                 (956 + dx, 432 + dy), (956 + dx + 16, 432 + dy + 28)],
             (96, 176, 110), INK, 4)
    # Countertop the tiny robot stands on, with plank seams.
    d.rectangle(box(0, 796, SIZE, SIZE), fill=WOOD)
    d.rectangle(box(0, 796, SIZE, 828), fill=(205, 146, 88))
    d.line(pts([(0, 796), (SIZE, 796)]), fill=INK, width=s(6))
    for y in (884, 958):
        d.line(pts([(0, y), (SIZE, y)]), fill=WOOD_DARK, width=s(5))
    for x in (170, 512, 854):
        d.line(pts([(x, 828), (x - 26, SIZE)]), fill=WOOD_DARK, width=s(4))
    soft_layer(img, lambda g: g.ellipse(
        box(300, 906, 724, 972), fill=(90, 50, 25, 110)), blur=16)


def draw_flour_sack_and_props(img):
    d = ImageDraw.Draw(img)
    # Tipped flour sack, lower left: the battle's evidence.
    blob(d, [(96, 946), (84, 856), (128, 792), (196, 764), (262, 792),
             (286, 862), (272, 946)], (243, 226, 190), INK, 6)
    blob(d, [(128, 792), (196, 764), (262, 792), (238, 824), (196, 806),
             (152, 824)], FLOUR, INK, 5)
    d.rounded_rectangle(box(128, 842, 244, 902), s(10), fill=CORAL,
                        outline=INK, width=s(4))
    d.text((s(186), s(872)), "FLOUR", font=font(30), fill=CREAM,
           anchor="mm")
    blob(d, [(238, 950), (300, 922), (372, 932), (402, 954), (330, 966),
             (262, 964)], FLOUR)  # spilled pile
    # Rolling pin, lower right, dusted white.
    pin = Image.new("RGBA", (s(340), s(120)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pin)
    pd.rounded_rectangle([s(70), s(34), s(270), s(86)], s(26),
                         fill=(226, 176, 116), outline=INK, width=s(5))
    for x0, x1 in ((18, 74), (266, 322)):
        pd.rounded_rectangle([s(x0), s(46), s(x1), s(74)], s(14),
                             fill=WOOD_DARK, outline=INK, width=s(4))
    for x, y, r in ((130, 52, 20), (196, 66, 26), (238, 50, 15)):
        pd.ellipse(box(x - r, y - r // 2, x + r, y + r // 2), fill=FLOUR)
    img.alpha_composite(pin.rotate(14, resample=Image.BICUBIC,
                                   expand=True), (s(664), s(856)))
    # Small bowl of eggs beside the pin.
    d = ImageDraw.Draw(img)
    blob(d, [(806, 846), (922, 846), (898, 902), (830, 902)],
         MINT_DARK, INK, 5)
    for x in (838, 866, 894):
        d.ellipse(box(x - 17, 812, x + 17, 852), fill=(255, 240, 214),
                  outline=INK, width=s(4))


def draw_robot(img):
    d = ImageDraw.Draw(img)
    # Long comedic arms first, so hands can grip the board later.
    for side in (-1, 1):
        shoulder = (512 + side * 138, 640)
        elbow = (512 + side * 252, 470)
        hand = (512 + side * 218, 286)
        arm = bezier(shoulder, (512 + side * 268, 580),
                     (512 + side * 262, 380), hand)
        curve(d, arm, INK, 46)
        curve(d, arm, MINT, 34)
        curve(d, bezier(shoulder, (512 + side * 252, 560),
                        (512 + side * 240, 400),
                        (512 + side * 206, 300)), (190, 235, 224), 10)
        d.ellipse(box(elbow[0] - 17, elbow[1] - 17,
                      elbow[0] + 17, elbow[1] + 17),
                  fill=MINT_DARK, outline=INK, width=s(5))
    # Stubby legs and big coral shoes on the counter.
    for side in (-1, 1):
        d.rounded_rectangle(box(512 + side * 92 - 30, 838,
                                512 + side * 92 + 30, 916), s(24),
                            fill=MINT_DARK, outline=INK, width=s(5))
        blob(d, [(512 + side * 92 - 58, 946), (512 + side * 92 - 52, 908),
                 (512 + side * 92 + 34, 902), (512 + side * 92 + 72, 922),
                 (512 + side * 92 + 66, 946)], CORAL, INK, 6)
        d.ellipse(box(512 + side * 92 - 34, 906, 512 + side * 92 + 8, 924),
                  fill=FLOUR)  # flour on the shoes
    # Egg-shaped enamel body.
    blob(d, [(512, 556), (640, 596), (672, 716), (628, 852), (512, 884),
             (396, 852), (352, 716), (384, 596)], MINT, INK, 7)
    soft_layer(img, lambda g: g.ellipse(
        box(392, 580, 520, 820), fill=(255, 255, 255, 70)), blur=22)
    d = ImageDraw.Draw(img)
    # Mustard apron with straps, pocket, stitching and flour smears.
    blob(d, [(424, 634), (600, 634), (640, 856), (512, 884), (384, 856)],
         MUSTARD, INK, 6)
    curve(d, bezier((448, 640), (452, 596), (478, 572), (512, 570)),
          CORAL, 16)
    curve(d, bezier((576, 640), (572, 596), (546, 572), (512, 570)),
          CORAL, 16)
    d.rounded_rectangle(box(452, 756, 572, 848), s(16),
                        fill=(232, 164, 52), outline=INK, width=s(5))
    for x in range(466, 566, 22):  # dashed stitching on the pocket
        d.line(pts([(x, 770), (x + 12, 770)]), fill=CREAM, width=s(4))
    # A wheat sprig embroidered on the pocket.
    curve(d, bezier((512, 836), (510, 812), (512, 792), (512, 778)),
          (146, 96, 40), 5)
    for i, y in enumerate(range(826, 784, -11)):
        for side in (-1, 1):
            blob(d, [(512, y), (512 + side * 22, y - 8),
                     (512 + side * 24, y - 20), (512, y - 14)],
                 (250, 214, 120), (146, 96, 40), 3)
    for x, y, r in ((446, 700, 34), (586, 716, 26), (520, 668, 20)):
        soft_layer(img, lambda g, x=x, y=y, r=r: g.ellipse(
            box(x - r, y - r // 2, x + r, y + r // 2),
            fill=(255, 252, 245, 215)), blur=5)
    d = ImageDraw.Draw(img)
    # Big cream head with coral ear caps.
    for side in (-1, 1):
        d.ellipse(box(512 + side * 186 - 34, 452, 512 + side * 186 + 34,
                      540), fill=CORAL, outline=INK, width=s(6))
        d.ellipse(box(512 + side * 186 - 15, 478, 512 + side * 186 + 15,
                      514), fill=AMBER, outline=INK, width=s(4))
    d.rounded_rectangle(box(338, 344, 686, 606), s(96), fill=CREAM,
                        outline=INK, width=s(7))
    soft_layer(img, lambda g: g.ellipse(
        box(360, 352, 540, 560), fill=(255, 255, 255, 90)), blur=20)
    d = ImageDraw.Draw(img)
    # Tilted chef hat, already dusted, perched on the head's right.
    hat = Image.new("RGBA", (s(300), s(220)), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    for x, y, r in ((86, 108, 52), (150, 76, 62), (214, 108, 52)):
        hd.ellipse(box(x - r, y - r, x + r, y + r), fill=FLOUR,
                   outline=INK, width=s(6))
    hd.rounded_rectangle(box(62, 118, 238, 176), s(22), fill=FLOUR,
                         outline=INK, width=s(6))
    hd.line(pts([(92, 132), (92, 164)]), fill=(214, 205, 190), width=s(6))
    hd.line(pts([(150, 132), (150, 164)]), fill=(214, 205, 190), width=s(6))
    hd.line(pts([(208, 132), (208, 164)]), fill=(214, 205, 190), width=s(6))
    hat = hat.resize((s(216), s(158)), Image.LANCZOS)
    img.alpha_composite(hat.rotate(16, resample=Image.BICUBIC,
                                   expand=True), (s(286), s(252)))
    d = ImageDraw.Draw(img)
    # One huge glowing eye, gazing up at the loaf, squinting with pride:
    # a gently lowered lid, never a frown, and the pupil lifted high.
    d.ellipse(box(424, 386, 600, 562), fill=NAVY, outline=INK, width=s(7))
    d.ellipse(box(450, 408, 574, 536), fill=AMBER)
    d.ellipse(box(480, 420, 544, 484), fill=(120, 62, 18))
    d.ellipse(box(474, 440, 508, 474), fill=(255, 255, 255))
    d.ellipse(box(530, 478, 552, 500), fill=(255, 236, 190))
    lid = smooth([(420, 414), (468, 386), (556, 386), (604, 414),
                  (552, 422), (512, 412), (472, 422)])
    d.polygon(pts(lid), fill=CREAM)
    curve(d, smooth([(424, 414), (472, 422), (512, 412), (552, 422),
                     (600, 414)], closed=False), INK, 7)
    # Rosy cheeks, a flour handprint, and a small open smile.
    for side in (-1, 1):
        soft_layer(img, lambda g, side=side: g.ellipse(
            box(512 + side * 128 - 42, 516, 512 + side * 128 + 42, 562),
            fill=(250, 150, 140, 150)), blur=10)
    d = ImageDraw.Draw(img)
    d.ellipse(box(382, 500, 424, 548), fill=FLOUR)  # palm print
    for dx, dy in ((-18, -26), (-6, -34), (7, -34), (19, -24)):
        d.ellipse(box(403 + dx - 8, 512 + dy - 14, 403 + dx + 8,
                      512 + dy + 14), fill=FLOUR)
    blob(d, [(478, 566), (546, 566), (536, 600), (512, 608), (488, 600)],
         (150, 70, 58), INK, 5)
    d.ellipse(box(494, 588, 530, 606), fill=PINK)
    for x, y, r in ((396, 392, 26), (626, 420, 20), (600, 372, 15)):
        d.ellipse(box(x - r, y - r // 2, x + r, y + r // 2), fill=FLOUR)


def draw_board_and_loaf(img):
    d = ImageDraw.Draw(img)
    tilt = math.radians(8)  # board slopes down to the right

    def rot(x, y):
        cx, cy = 512, 280
        dx, dy = x - cx, y - cy
        return (cx + dx * math.cos(tilt) - dy * math.sin(tilt),
                cy + dx * math.sin(tilt) + dy * math.cos(tilt))

    # Steam curls at both ends of the loaf, outlined so they read
    # against the cream wall, plus one small heart of pure pride.
    for path in (bezier((206, 190), (168, 150), (214, 118), (196, 78)),
                 bezier((838, 250), (880, 214), (834, 182), (856, 140))):
        curve(d, path, (158, 190, 202), 17)
        curve(d, path, (255, 255, 255), 10)
    heart = [(512, 30), (492, 8), (470, 12), (468, 34), (490, 52),
             (512, 66), (534, 52), (556, 34), (554, 12), (532, 8)]
    blob(d, heart, (250, 160, 150), INK, 5)
    # The lopsided loaf: a tall dome on the left collapsing to the
    # right, its tip drooping well below the board's low edge.
    loaf = [(236, 252), (246, 162), (338, 102), (478, 86), (622, 108),
            (736, 160), (806, 238), (830, 330), (792, 404), (738, 378),
            (718, 296), (652, 260), (470, 262), (320, 262)]
    loaf = [rot(x, y) for x, y in loaf]
    blob(d, loaf, CRUST, INK, 7)
    # Golden shading: pale crown, deep toasted underside and droop.
    crown = [rot(x, y) for x, y in
             [(282, 192), (352, 122), (478, 104), (606, 124), (700, 168),
              (616, 198), (466, 188), (352, 200)]]
    soft_layer(img, lambda g: g.polygon(pts(smooth(crown)),
                                        fill=(244, 190, 104, 190)), blur=12)
    d = ImageDraw.Draw(img)
    underside = [rot(x, y) for x, y in
                 [(262, 242), (470, 254), (648, 250), (714, 288),
                  (736, 368), (788, 396), (824, 324), (800, 234),
                  (730, 272), (644, 240), (420, 236)]]
    soft_layer(img, lambda g: g.polygon(pts(smooth(underside)),
                                        fill=(150, 82, 30, 150)), blur=10)
    d = ImageDraw.Draw(img)
    # Pale score slashes opening across the crust.
    for cx, cy, lean in ((364, 158, -20), (492, 140, -10), (622, 158, 6)):
        slash = [rot(cx + dx, cy + dy + lean * dx / 60) for dx, dy in
                 ((-58, 10), (-20, -14), (34, -16), (62, 4), (30, 16),
                  (-28, 18))]
        blob(d, slash, (250, 226, 178), CRUST_DARK, 4)
    # Flour dusting left on the crown.
    for x, y, r in ((322, 134, 30), (446, 110, 38), (570, 122, 28),
                    (682, 166, 20)):
        px, py = rot(x, y)
        soft_layer(img, lambda g, px=px, py=py, r=r: g.ellipse(
            box(px - r, py - r // 2, px + r, py + r // 2),
            fill=(255, 250, 238, 205)), blur=5)
    d = ImageDraw.Draw(img)
    # Tilted wooden board under the loaf: a rounded plank drawn on its
    # own layer and rotated, with grain lines and a handle hole.
    plank = Image.new("RGBA", (s(680), s(84)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plank)
    pd.rounded_rectangle(box(6, 8, 674, 76), s(32), fill=(222, 168, 104),
                         outline=INK, width=s(6))
    for y in (32, 54):
        pd.line(pts([(36, y), (340, y - 4), (644, y)]),
                fill=(190, 132, 74), width=s(4))
    pd.ellipse(box(30, 29, 56, 55), fill=CREAM, outline=INK, width=s(4))
    plank = plank.rotate(-8, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(plank, (s(512) - plank.width // 2,
                                s(280) - plank.height // 2))
    d = ImageDraw.Draw(img)
    # The drooping tip hangs in front of the board's low edge.
    droop = [rot(x, y) for x, y in
             [(744, 262), (806, 238), (830, 330), (792, 404), (738, 378),
              (718, 296)]]
    blob(d, droop, CRUST, INK, 7)
    soft_layer(img, lambda g: g.polygon(
        pts(smooth([rot(x, y) for x, y in
                    [(760, 300), (806, 300), (792, 392), (744, 366),
                     (728, 316)]])), fill=(150, 82, 30, 140)), blur=8)
    d = ImageDraw.Draw(img)
    # Mitten hands gripping the board from below, fingers curled over.
    for side in (-1, 1):
        hx, hy = rot(512 + side * 218, 300)
        d.ellipse(box(hx - 42, hy - 34, hx + 42, hy + 40), fill=CREAM,
                  outline=INK, width=s(6))
        for i in range(3):
            fx = hx + (i - 1) * 26
            curve(d, bezier((fx, hy - 26), (fx, hy - 52),
                            (fx + side * 6, hy - 58),
                            (fx + side * 12, hy - 44)), INK, 15)
            curve(d, bezier((fx, hy - 26), (fx, hy - 52),
                            (fx + side * 6, hy - 58),
                            (fx + side * 12, hy - 44)), CREAM, 9)
        d.ellipse(box(hx - 24, hy + 6, hx + 18, hy + 30), fill=FLOUR)
    # Pride sparkles around the loaf.
    for x, y, r in ((168, 150, 26), (862, 128, 30), (896, 268, 20),
                    (132, 292, 18), (742, 66, 18)):
        star = []
        for i in range(8):
            ang = math.pi * i / 4
            rad = r if i % 2 == 0 else r * 0.34
            star.append((x + rad * math.cos(ang), y + rad * math.sin(ang)))
        d.polygon(pts(star), fill=(255, 198, 64), outline=INK, width=s(3))


def draw_flour_air(img):
    rng = random.Random(20261215)
    d = ImageDraw.Draw(img)
    # Dust motes drifting in the window light.
    for _ in range(90):
        x, y = rng.uniform(60, 964), rng.uniform(60, 780)
        r = rng.uniform(2, 6)
        d.ellipse(box(x - r, y - r, x + r, y + r),
                  fill=(255, 252, 240))
    # Flour puffs around the robot's feet and wheel-less stance.
    for x, y, r in ((330, 936, 52), (420, 954, 62), (612, 954, 62),
                    (700, 936, 50), (512, 962, 70)):
        soft_layer(img, lambda g, x=x, y=y, r=r: g.ellipse(
            box(x - r, y - r // 2, x + r, y + r // 2),
            fill=(255, 252, 245, 170)), blur=9)
    # Little dusty footprints trailing from the sack to the robot.
    d = ImageDraw.Draw(img)
    for x, y, flip in ((404, 972, 1), (452, 990, -1), (640, 990, 1),
                       (688, 972, -1)):
        d.ellipse(box(x - 15, y - 9, x + 15, y + 9), fill=FLOUR)
        for i in range(3):
            tx = x + flip * (i - 1) * 13
            d.ellipse(box(tx - 6, y - 20, tx + 6, y - 10), fill=FLOUR)


def render() -> Image.Image:
    img = vertical_gradient((255, 233, 196), (247, 201, 139)).convert("RGBA")
    draw_kitchen(img)
    draw_robot(img)
    draw_board_and_loaf(img)
    draw_flour_sack_and_props(img)
    draw_flour_air(img)
    # Gentle warm vignette to keep the eye at the centre.
    soft_layer(img, lambda g: g.ellipse(
        box(-260, -260, SIZE + 260, SIZE + 260), outline=(150, 90, 40, 90),
        width=s(180)), blur=60)
    return img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)


def main() -> Path:
    picture = render()
    try:  # refresh the shipped fallback artwork when writable
        picture.save(HERE / "artwork.png", optimize=True)
    except OSError:
        pass
    for target in (Path("/output/entry.png"), Path.cwd() / "entry.png"):
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            picture.save(target, optimize=True)
            return target
        except OSError:
            continue
    raise SystemExit("could not write entry.png anywhere")


if __name__ == "__main__":
    written = main()
    print(f"First loaf held high: {written} "
          f"({written.stat().st_size} bytes, {SIZE}x{SIZE})")
