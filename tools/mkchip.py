from PIL import Image, ImageDraw, ImageFilter
import math

S = 4                      # supersample
W = H = 460 * S            # emblem canvas (final 460x460)
img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
cx = cy = W // 2

GOLD = (249, 197, 0)       # POCO gold
RED = (232, 17, 45)        # Snapdragon red
AMBER = (255, 140, 0)

def rr(draw, box, r, **kw):
    draw.rounded_rectangle(box, radius=r, **kw)

# ---- outer glow ----
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([cx-150*S, cy-150*S, cx+150*S, cy+150*S], fill=(249, 160, 20, 70))
glow = glow.filter(ImageFilter.GaussianBlur(40*S))
img = Image.alpha_composite(img, glow)
d = ImageDraw.Draw(img)

# ---- pins (contacts) on 4 sides ----
body = 150 * S             # half-size of chip body
pin_len = 26 * S
pin_w = 14 * S
gap = 30 * S
n_pins = 5
span = (n_pins - 1) * gap
for i in range(n_pins):
    off = -span//2 + i*gap
    # top
    rr(d, [cx+off-pin_w//2, cy-body-pin_len, cx+off+pin_w//2, cy-body+6*S], 5*S, fill=GOLD)
    # bottom
    rr(d, [cx+off-pin_w//2, cy+body-6*S, cx+off+pin_w//2, cy+body+pin_len], 5*S, fill=GOLD)
    # left
    rr(d, [cx-body-pin_len, cy+off-pin_w//2, cx-body+6*S, cy+off+pin_w//2], 5*S, fill=GOLD)
    # right
    rr(d, [cx+body-6*S, cy+off-pin_w//2, cx+body+pin_len, cy+off+pin_w//2], 5*S, fill=GOLD)

# ---- chip body with vertical gradient ----
grad = Image.new("RGBA", (2*body, 2*body), (0, 0, 0, 0))
gp = grad.load()
for y in range(2*body):
    t = y / (2*body)
    r = int(34 - 22*t); g = int(37 - 24*t); b = int(43 - 28*t)
    for x in range(2*body):
        gp[x, y] = (r, g, b, 255)
mask = Image.new("L", (2*body, 2*body), 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, 2*body-1, 2*body-1], radius=34*S, fill=255)
img.paste(grad, (cx-body, cy-body), mask)
d = ImageDraw.Draw(img)
# bevel border
rr(d, [cx-body, cy-body, cx+body, cy+body], 34*S, outline=GOLD, width=4*S)
rr(d, [cx-body+7*S, cy-body+7*S, cx+body-7*S, cy+body-7*S], 28*S,
   outline=(120, 95, 10, 160), width=2*S)

# ---- circuit traces from core toward pins ----
core = 72 * S
for off_mul in (-1, 0, 1):
    off = off_mul * gap
    col = (180, 140, 15, 150)
    d.line([cx+off, cy-core, cx+off, cy-body+8*S], fill=col, width=3*S)
    d.line([cx+off, cy+core, cx+off, cy+body-8*S], fill=col, width=3*S)
    d.line([cx-core, cy+off, cx-body+8*S, cy+off], fill=col, width=3*S)
    d.line([cx+core, cy+off, cx+body-8*S, cy+off], fill=col, width=3*S)

# ---- glowing aurora core ----
coreimg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(coreimg)
for rad, col in [(core+10*S, (232,17,45,255)), (core-6*S, (255,90,20,255)),
                 (core-26*S, (255,170,30,255)), (core-44*S, (255,240,210,255))]:
    cd.ellipse([cx-rad, cy-rad, cx+rad, cy+rad], fill=col)
coreimg = coreimg.filter(ImageFilter.GaussianBlur(6*S))
# clip core to rounded square
cmask = Image.new("L", (W, H), 0)
ImageDraw.Draw(cmask).rounded_rectangle([cx-core-4*S, cy-core-4*S, cx+core+4*S, cy+core+4*S],
                                        radius=22*S, fill=255)
img = Image.alpha_composite(img, Image.composite(coreimg, Image.new("RGBA",(W,H),(0,0,0,0)), cmask))
d = ImageDraw.Draw(img)

# ---- Snapdragon-ish spark 'S' swoosh in the core ----
sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
spd = ImageDraw.Draw(sp)
r0 = core - 18*S
# two opposing arcs to suggest the dragon spark
spd.arc([cx-r0, cy-r0, cx+r0, cy+r0], start=20, end=200, fill=(90,15,20,230), width=9*S)
spd.arc([cx-r0+10*S, cy-r0+10*S, cx+r0-10*S, cy+r0-10*S], start=200, end=380, fill=(120,20,25,230), width=9*S)
img = Image.alpha_composite(img, sp)

# ---- downscale ----
final = img.resize((460, 460), Image.LANCZOS)
final.save("/mnt/f4gt/k612-logo/extracted/chip_emblem.png")
print("saved chip_emblem.png", final.size)

# preview on black
bg = Image.new("RGBA", (520, 520), (0, 0, 0, 255))
bg.alpha_composite(final, (30, 30))
bg.convert("RGB").save("/mnt/f4gt/k612-logo/extracted/chip_preview.png")
print("saved chip_preview.png")
