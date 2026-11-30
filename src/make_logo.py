"""Generate the '今日薪资' app icon: a gold coin with a clock face."""
from PIL import Image, ImageDraw, ImageFont
import math
import os

BASE = "C:/Users/Administrator/WorkBuddy/2026-11-30-16-18-31/output/logo"
S = 2048

def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))

# --- background: rounded square with subtle vertical gradient -----------------
bg = Image.new("RGBA", (S, S), (0, 0, 0, 0))
grad = Image.new("RGB", (S, S))
gd = ImageDraw.Draw(grad)
top, bottom = (18, 32, 58), (30, 62, 96)
for y in range(S):
    gd.line([(0, y), (S, y)], fill=lerp(top, bottom, y / S))
mask = Image.new("L", (S, S), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
bg.paste(grad, (0, 0), mask)
img = bg
d = ImageDraw.Draw(img)

cx, cy = S / 2, S / 2 - S * 0.025
R = S * 0.325

# --- coin thickness (side wall) -----------------------------------------------
side_drop = S * 0.038
d.ellipse([cx - R, cy - R + side_drop, cx + R, cy + R + side_drop],
          fill=(150, 101, 8, 255))
d.ellipse([cx - R, cy - R + side_drop * 0.55, cx + R, cy + R + side_drop * 0.55],
          fill=(196, 137, 20, 255))

# --- coin rim -----------------------------------------------------------------
d.ellipse([cx - R - S * 0.012, cy - R - S * 0.012, cx + R + S * 0.012, cy + R + S * 0.012],
          fill=(255, 233, 160, 255))

# coin face: concentric circles for a smooth radial gold gradient
outer, inner = (243, 186, 51), (255, 224, 122)
steps = 90
for i in range(steps, 0, -1):
    t = i / steps
    r = R * (0.55 + 0.45 * t)
    col = lerp(inner, outer, t * 0.85)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))

# inner dial
dial_r = R * 0.83
d.ellipse([cx - dial_r, cy - dial_r, cx + dial_r, cy + dial_r], fill=(255, 249, 222, 255))
d.ellipse([cx - dial_r, cy - dial_r, cx + dial_r, cy + dial_r],
          outline=(201, 148, 27, 255), width=int(S * 0.009))

# --- hour marks ---------------------------------------------------------------
mark_r = R * 0.70
for i in range(12):
    a = math.radians(90 - i * 30)
    mx, my = cx + mark_r * math.cos(a), cy - mark_r * math.sin(a)
    if i == 0:
        continue
    mr = S * (0.014 if i % 3 == 0 else 0.009)
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(138, 94, 8, 255))

# --- yuan sign at 12 o'clock --------------------------------------------------
font_path = None
for p in ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf",
          "C:/Windows/Fonts/msyh.ttc"]:
    if os.path.exists(p):
        font_path = p
        break
if font_path:
    f = ImageFont.truetype(font_path, int(S * 0.105))
    txt = "¥"
    box = d.textbbox((0, 0), txt, font=f)
    tw, th = box[2] - box[0], box[3] - box[1]
    ty = cy - mark_r - th / 2 - S * 0.012
    d.text((cx - tw / 2, ty), txt, font=f, fill=(138, 94, 8, 255))

# --- hands: 10:10 (classic watch pose) ----------------------------------------
def hand(angle_deg, length, width, color):
    a = math.radians(angle_deg)
    ex = cx + length * math.cos(a)
    ey = cy - length * math.sin(a)
    d.line([(cx, cy), (ex, ey)], fill=color, width=width)
    er = width / 2
    d.ellipse([ex - er, ey - er, ex + er, ey + er], fill=color)

hand(150, R * 0.40, int(S * 0.030), (82, 54, 3, 255))   # hour hand -> 10
hand(30, R * 0.60, int(S * 0.021), (82, 54, 3, 255))    # minute hand -> 2
hub_r = S * 0.030
d.ellipse([cx - hub_r, cy - hub_r, cx + hub_r, cy + hub_r], fill=(184, 131, 18, 255))
d.ellipse([cx - hub_r * 0.45, cy - hub_r * 0.45, cx + hub_r * 0.45, cy + hub_r * 0.45],
          fill=(255, 240, 190, 255))

# --- gloss --------------------------------------------------------------------
gloss = Image.new("RGBA", (S, S), (0, 0, 0, 0))
gld = ImageDraw.Draw(gloss)
gld.arc([cx - R * 0.92, cy - R * 0.92, cx + R * 0.92, cy + R * 0.92],
        start=195, end=265, fill=(255, 255, 255, 150), width=int(S * 0.022))
img = Image.alpha_composite(img, gloss)

# --- export -------------------------------------------------------------------
os.makedirs(BASE, exist_ok=True)
main = img.resize((512, 512), Image.LANCZOS)
main.save(os.path.join(BASE, "logo_512.png"))

for size in [192, 144, 96, 72, 48]:
    img.resize((size, size), Image.LANCZOS).save(
        os.path.join(BASE, "ic_launcher_%d.png" % size))

img.resize((256, 256), Image.LANCZOS).save(
    os.path.join(BASE, "app.ico"),
    sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])

print("logo exported to", BASE)
