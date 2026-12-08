"""Мобильные экраны (2x, 750×1624) в рамках телефонов на светлом фоне с мягкой тенью.

    python3 phones.py out.jpg screen1.png screen2.png screen3.png
"""
import sys
from PIL import Image, ImageDraw, ImageFilter
def screen(path):
    im = Image.open(path).convert("RGB")
    if im.width != 750: im = im.resize((750, round(im.height * 750 / im.width)), Image.LANCZOS)   # 1x, 3x → 2x
    if im.height < 1624: pad = Image.new("RGB", (750, 1624), im.getpixel((5, im.height - 5))); pad.paste(im); im = pad
    return im.crop((0, 0, 750, 1624))
SW, SH, BZ, R = 750, 1624, 26, 110
def phone(scr):
    W, H = SW + 2 * BZ, SH + 2 * BZ
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(body)
    d.rounded_rectangle((0, 0, W - 1, H - 1), R + BZ, fill=(28, 30, 34, 255))
    d.rounded_rectangle((3, 3, W - 4, H - 4), R + BZ - 3, outline=(70, 74, 80, 255), width=2)   # тонкий блик по кромке
    m = Image.new("L", (SW, SH), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, SW - 1, SH - 1), R, fill=255)
    body.paste(scr, (BZ, BZ), m)
    return body
def compose(names, out, bg=(244, 245, 247), gap=110, pad=120):
    ph = [phone(screen(n)) for n in names]
    W = sum(p.width for p in ph) + gap * (len(ph) - 1) + 2 * pad; H = ph[0].height + 2 * pad
    canvas = Image.new("RGB", (W, H), bg)
    sh = Image.new("L", (W, H), 0); ds = ImageDraw.Draw(sh); x = pad
    for p in ph:
        ds.rounded_rectangle((x + 10, pad + 40, x + p.width - 10, pad + p.height + 30), R + BZ, fill=70); x += p.width + gap
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    canvas.paste(Image.new("RGB", (W, H), (30, 36, 48)), (0, 0), sh)
    x = pad
    for p in ph: canvas.paste(p, (x, pad), p); x += p.width + gap
    canvas = canvas.resize((2000, round(H * 2000 / W)), Image.LANCZOS); canvas.save(out, quality=88); return canvas.size
if __name__ == "__main__":
    print(compose(sys.argv[2:], sys.argv[1]))
