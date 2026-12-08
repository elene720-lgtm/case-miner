"""Набор для анимаций кейса из кадров макета (PIL + numpy).

Кадры 2x, шаг 20 мс, на выходе WebP 2000 px с кадрами по 40 мс.

    import sys; sys.path.insert(0, "<путь к навыку>/scripts")
    from anim_kit import *
    A, B = load("raw2x/a.png"), load("raw2x/b.png")
    s = Seq()
    s.hold(A, (900, 700), 600)
    s.move(A, (900, 700), BTN, 24)
    H = btint(A, BTN_BOX, 0.12); s.fade(A, H, BTN, 6); s.hold(H, BTN, 240)
    s.hold(btint(A, BTN_BOX, 0.2), BTN, 100)          # нажатие
    s.fade(H, B, BTN, 16)
    save_webp(s.f, s.d, "anim/flow.webp")
"""
import math
from PIL import Image, ImageDraw, ImageChops
import numpy as np

OUTW = 2000


# ---------- сглаживание ----------
def bezier(x1, y1, x2, y2):
    """cubic-bezier как в CSS"""
    def f(x):
        if x <= 0: return 0.0
        if x >= 1: return 1.0
        lo, hi = 0.0, 1.0
        for _ in range(40):
            m = (lo + hi) / 2; bx = 3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3
            lo, hi = (m, hi) if bx < x else (lo, m)
        m = (lo + hi) / 2; return 3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3
    return f

EASE_OUT = bezier(0.16, 1, 0.3, 1)     # появление
EASE_IO = bezier(0.65, 0, 0.35, 1)     # перемещение курсора, кроссфейд цикла
EASE_EXIT = bezier(0.7, 0, 0.84, 0)    # уход
lerp = lambda a, b, t: (round(a[0] + (b[0] - a[0]) * t), round(a[1] + (b[1] - a[1]) * t))
rbox = lambda a, b, t: tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(4))
blend = lambda a, b, k: Image.blend(a, b, k) if 0 < k < 1 else (b.copy() if k >= 1 else a.copy())
blink = lambda u, times=2: (1 - math.cos(2 * times * math.pi * u)) / 2 if times else 0   # u 0..1 → 0..1..0, плавно


def load(path):
    return Image.open(path).convert("RGB")


# ---------- курсор ----------
def arrow(S=2):
    """стрелка курсора со сглаживанием; возвращает (картинка RGBA, горячая точка)"""
    k = 4 * S; pts = [(0, 0), (0, 17), (4, 13.5), (7, 20), (9.5, 19), (6.6, 12.4), (12, 12.4)]
    im = Image.new("RGBA", (16 * k, 24 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = [((x + 1.5) * k, (y + 1.5) * k) for x, y in pts]
    d.polygon(P, fill=(255, 255, 255, 255)); d.line(P + [P[0]], fill=(255, 255, 255, 255), width=int(2.4 * k), joint="curve")
    d.polygon(P, fill=(20, 20, 22, 255))
    return im.resize((16 * S, 24 * S), Image.LANCZOS), (round(1.5 * S), round(1.5 * S))

ARR, HOT = arrow(2)

def cur(im, p, sprite=None, hot=None):
    """кадр с курсором в точке p (другой курсор: sprite RGBA + hot)"""
    sprite, hot = sprite or ARR, hot or HOT
    im = im.copy(); im.paste(sprite, (p[0] - hot[0], p[1] - hot[1]), sprite); return im


class Seq:
    """копит кадры и длительности"""
    def __init__(s, c=cur): s.f, s.d, s.c = [], [], c
    def add(s, im, ms): s.f.append(im); s.d.append(ms)
    def hold(s, im, p, ms): s.add(s.c(im, p), ms)
    def move(s, im, a, b, n=22):
        for i in range(1, n + 1): s.add(s.c(im, lerp(a, b, EASE_IO(i / n))), 20)
    def fade(s, a, b, p, n, ease=EASE_OUT):
        for i in range(1, n + 1): s.add(s.c(blend(a, b, ease(i / n)), p), 20)
    def ms(s): return sum(s.d)


# ---------- измерение по макету ----------
def find_box(im, approx, pred, pad=0):
    """точные границы элемента внутри грубой рамки approx: pred(a) → маска по массиву HxWx3"""
    a = np.array(im.crop(approx)).astype(int); ys, xs = np.where(pred(a))
    if not len(xs): raise ValueError("в рамке нет пикселей элемента")
    return tuple(int(v) for v in (approx[0] + xs.min() - pad, approx[1] + ys.min() - pad, approx[0] + xs.max() + 1 + pad, approx[1] + ys.max() + 1 + pad))

saturated = lambda a, t=40: (a.max(2) - a.min(2)) > t          # цветная заливка (кнопка, плашка)
differs = lambda bg, t=12: (lambda a: np.abs(a - np.array(bg)).max(2) > t)


# ---------- состояния ----------
def tint(im, box, k):
    """наведение/нажатие на светлом элементе: всё в рамке темнеет на k"""
    im = im.copy(); c = im.crop(box)
    im.paste(ImageChops.multiply(c, Image.new("RGB", c.size, tuple(round(255 - 255 * k) for _ in range(3)))), box[:2]); return im

def btint(im, box, k):
    """наведение на цветную кнопку: темнеет только заливка, белый текст остаётся белым"""
    im = im.copy(); a = np.array(im.crop(box)).astype(float)
    w = np.clip((a.max(2) - a.min(2)) / 255.0 * 3, 0, 1)[..., None]
    im.paste(Image.fromarray((a * (1 - k * w)).astype("uint8")), box[:2]); return im

def ring(im, c, r=30, k=0.09):
    """наведение на иконку-кнопку: круглая серая подложка"""
    im = im.copy(); box = (c[0] - r, c[1] - r, c[0] + r, c[1] + r); cr = im.crop(box)
    m = Image.new("L", cr.size, 0); ImageDraw.Draw(m).ellipse((0, 0, 2 * r - 1, 2 * r - 1), fill=255)
    im.paste(ImageChops.multiply(cr, Image.new("RGB", cr.size, tuple(round(255 - 255 * k) for _ in range(3)))), box[:2], m); return im

def cellbg(im, box, col, bg=(239, 241, 245), ink=(33, 36, 42)):
    """фон ячейки меняет цвет на col, тёмная цифра и её сглаживание сохраняются; пиксели светлее фона не трогаются"""
    im = im.copy(); a = np.array(im.crop(box)).astype(float)
    bg, ink = np.array(bg, float), np.array(ink, float)
    L = a.mean(2, keepdims=True); al = np.clip((L - ink.mean()) / (bg.mean() - ink.mean()), 0, 1)
    out = np.where(L > bg.mean() + 2, a, ink * (1 - al) + np.array(col, float) * al)
    im.paste(Image.fromarray(np.clip(out, 0, 255).astype("uint8")), box[:2]); return im

def darken_color(im, box, pred=saturated, k=0.14):
    """наведение на цветную плашку: только её цвет чуть темнее"""
    im = im.copy(); a = np.array(im.crop(box)).astype(float); m = pred(a.astype(int))[..., None]
    im.paste(Image.fromarray(np.where(m, a * (1 - k), a).astype("uint8")), box[:2]); return im

def inv(im, box, k=1.0, pred=saturated, radius=4, clip_x=None):
    """выбранное состояние плотного элемента: цветная плашка становится белой с цветной обводкой и цветным текстом.
    Линейная инверсия между цветом и белым сохраняет сглаживание текста. clip_x: не красить правее этой x."""
    if k <= 0: return im
    im = im.copy(); c = im.crop(box); a = np.array(c).astype(float)
    m0 = pred(a.astype(int)); ys, xs = np.where(m0); x0, y0, x1, y1 = xs.min(), ys.min(), xs.max(), ys.max()
    G = np.median(a[m0], axis=0)
    o = Image.fromarray(np.clip(G + 255 - a, 0, 255).astype("uint8"))
    ImageDraw.Draw(o).rounded_rectangle((x0, y0, x1, y1), radius, outline=tuple(int(v) for v in G), width=2)
    m = Image.new("L", c.size, 0); ImageDraw.Draw(m).rounded_rectangle((x0, y0, x1, y1), radius, fill=255)
    if clip_x: m.paste(0, (clip_x - box[0], 0, c.width, c.height))
    im.paste(Image.blend(c, Image.composite(o, c, m), k), box[:2]); return im

def recolor(im, box, col, pred=saturated):
    """перекраска плашки (например «моя бронь» синим, «заблокировано» красным)"""
    im = im.copy(); a = np.array(im.crop(box)).astype(int); a[pred(a)] = col
    im.paste(Image.fromarray(a.astype("uint8")), box[:2]); return im


# ---------- переезд текста и иконок (общий элемент) ----------
def glyph(src, box, bg):
    """вырезка текста/иконки с маской по отличию от подложки bg"""
    c = src.crop(box); a = np.abs(np.array(c).astype(int) - np.array(bg)).max(2)
    return c, Image.fromarray(np.clip(a * 5, 0, 255).astype("uint8"))

def put(im, g, box, k=1.0):
    """кладёт вырезку в рамку box с масштабом, прозрачность k"""
    c, m = g; w, h = box[2] - box[0], box[3] - box[1]
    if (w, h) != c.size: c, m = c.resize((w, h), Image.LANCZOS), m.resize((w, h), Image.LANCZOS)
    if k < 1: m = m.point(lambda v: round(v * k))
    im.paste(c, box[:2], m)
# Схема FLIP: рамка карточки rbox(from, to, EASE_OUT(t)) рисуется поверх кадра-назначения с очищенной областью,
# текст и иконки переезжают через put(glyph из исходного кадра, rbox(...)) и в конце подменяются чёткой вырезкой
# из кадра-назначения; остальные элементы списка гаснут за первые ~30% времени, новые подписи проявляются с подъёмом на 10 px.


# ---------- вывод ----------
def save_webp(frames, dur, path, outw=OUTW, quality=85, minimize=True):
    """2x-кадры → WebP шириной outw; соседние кадры по 20 мс склеиваются в 40 мс. Возвращает число кадров."""
    def shrink(im): return im.resize((outw, round(im.height * outw / im.width)), Image.LANCZOS)
    of, od, i = [], [], 0
    while i < len(frames):
        if dur[i] <= 25 and i + 1 < len(frames) and dur[i + 1] <= 25:
            of.append(shrink(frames[i + 1])); od.append(dur[i] + dur[i + 1]); i += 2
        else:
            of.append(shrink(frames[i])); od.append(dur[i]); i += 1
    of[0].save(path, save_all=True, append_images=of[1:], duration=od, loop=0, quality=quality,
               **({"method": 6, "minimize_size": True} if minimize else {"method": 4}))
    return len(of)

def save_static(frame, path, outw=OUTW, quality=88):
    """статичный кадр для prefers-reduced-motion"""
    frame.convert("RGB").resize((outw, round(frame.height * outw / frame.width)), Image.LANCZOS).save(path, quality=quality)

def contact(frames, path, idx, w=700):
    """лист проверки: выбранные кадры рядом, чтобы посмотреть середины переходов"""
    ims = [frames[i].resize((w, round(frames[i].height * w / frames[i].width))) for i in idx]
    sheet = Image.new("RGB", (w * len(ims), ims[0].height), "white")
    for n, im in enumerate(ims): sheet.paste(im, (n * w, 0))
    sheet.save(path, quality=85)
