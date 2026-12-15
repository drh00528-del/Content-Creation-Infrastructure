#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
طبقة الرسومات (HUD) بتاعة الريل: REC. + نقطة حمراء + PULL بحروف متباعدة + "Day" بخط يد.

المقاسات كلها مأخوذة بالقياس من فيديو مرجعي 1276x718، ومتحوّلة لنسبة من الطول/العرض
عشان تشتغل على 1080x1920 من غير ما تتغير مكانها:

    REC  يبدأ عند 16.1% من العرض
    PULL ينتهي عند 83.2% من العرض
    الاتنين على نفس الخط (baseline) عند 52.5% من الطول
    "Day" بحروف حمراء متراكبة على PULL

الاستخدام:
    python3 hud.py                 # يطلع hud.png جانب الملف ده
    python3 hud.py --out /tmp/hud.png --width 1080 --height 1920

المطلوب: Pillow (pip install pillow)
الخطوط: موجودة في مجلد fonts/ جنب الملف (Anton + Dancing Script، رخصة OFL).
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- الأرقام المقيسة (نسبة من العرض/الطول) ----
REC_X      = 0.161     # بداية REC
PULL_RIGHT = 0.832     # نهاية PULL
BASELINE   = 0.525     # خط الكتابة
CAP_RATIO  = 0.0625    # ارتفاع الحرف الكبير = 6.25% من الطول (45px في 718)
RED        = (214, 28, 40)
DAY_RED    = (196, 26, 38)


def load(path, size):
    f = ImageFont.truetype(path, size)
    return f


def cap_size(font_path, target_cap_px, probe="H"):
    """نكبر حجم الخط لحد ما ارتفاع الحرف الكبير يساوي target_cap_px."""
    lo, hi, best = 8, 600, 8
    for _ in range(24):
        mid = (lo + hi) // 2
        f = load(font_path, mid)
        box = f.getbbox(probe)
        h = box[3] - box[1]
        if h <= target_cap_px:
            best, lo = mid, mid + 1
        else:
            hi = mid - 1
    return best


def draw_tracked(d, text, font, x, baseline, gap, fill):
    """يرسم الكلمة حرف حرف بمسافة ثابتة، ويرجع (آخر x، أول x)."""
    x0 = x
    for ch in text:
        d.text((x, baseline), ch, font=font, fill=fill, anchor="ls")
        x += d.textlength(ch, font=font) + gap
    return x - gap, x0


def build(out, W=1080, H=1920, rec="REC", pull="PULL", day="Day"):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    anton = os.path.join(HERE, "fonts", "Anton-Regular.ttf")
    script = os.path.join(HERE, "fonts", "DancingScript-Medium.ttf")
    if not (os.path.exists(anton) and os.path.exists(script)):
        raise SystemExit("مش لاقي الخطوط في fonts/ — نزّل Anton-Regular.ttf و DancingScript-Medium.ttf")

    cap = int(round(H * CAP_RATIO))
    size = cap_size(anton, cap)
    f_main = load(anton, size)
    baseline = int(round(H * BASELINE))

    # REC
    x = int(round(W * REC_X))
    rec_end, _ = draw_tracked(d, rec, f_main, x, baseline, max(2, int(W * 0.004)), (255, 255, 255, 255))
    # النقطة الحمراء بعد REC
    dot = int(round(W * 0.030))
    dx = rec_end + int(W * 0.012)
    d.ellipse([dx, baseline - dot, dx + dot, baseline], fill=RED + (255,))

    # PULL — بنرسمه من اليمين للشمال عشان نهايته تثبت على PULL_RIGHT
    gap_pull = int(round(W * 0.040))
    widths = [d.textlength(c, font=f_main) for c in pull]
    total = sum(widths) + gap_pull * (len(pull) - 1)
    right = int(round(W * PULL_RIGHT))
    px = right - total
    pull_left = px
    for ch, w in zip(pull, widths):
        d.text((px, baseline), ch, font=f_main, fill=(255, 255, 255, 255), anchor="ls")
        px += w + gap_pull

    # Day — خط يد أحمر، متراكب على PULL
    f_day = load(script, int(round(H * 0.078)))
    d.text((pull_left + int(W * 0.012), baseline + int(H * 0.021)), day,
           font=f_day, fill=DAY_RED + (255,), anchor="ls")

    img.save(out)
    print(f"hud.png → {out}  ({W}x{H})")
    print(f"  cap height {cap}px · REC start x={int(round(W*REC_X))} · PULL right x={right} · baseline y={baseline}")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(HERE, "hud.png"))
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    a = ap.parse_args()
    build(a.out, a.width, a.height)
