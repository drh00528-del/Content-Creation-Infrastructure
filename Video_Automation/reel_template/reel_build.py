#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
reel_build.py — يبني ريل رأسي (9:16) من أي فيديو مصدر بنفس الستايل اللي اتقاس
من فيديو مرجعي: لقطات حوالي ثانية، كتّات سريعة كل واحدة فريم، فريم أبيض بعدهم،
جراد داكن مايل للأزرق، وطبقة REC./PULL/Day ثابتة في النص.

الاستخدام السريع:
    python3 reel_build.py --source /path/in.mp4 --out /path/out.mp4

كل حاجة ليها باراميتر. الأمثلة:
    # فيديو أفتح أو أغمق من المرجع
    python3 reel_build.py -s in.mp4 -o out.mp4 --grade soft
    # من غير موسيقى (صوت ساكت)
    python3 reel_build.py -s in.mp4 -o out.mp4 --no-audio
    # بموسيقى من عندك (اتأكد من الرخصة الأول)
    python3 reel_build.py -s in.mp4 -o out.mp4 --music track.mp3
    # ريل 15 ثانية (عدد بلوكات أقل)
    python3 reel_build.py -s in.mp4 -o out.mp4 --blocks 3

الأرقام المقيسة من المرجع (1276x718، 12.2 ثانية):
    متوسط الإضاءة (luma mean) 15 من 255، الوسيط 7، الأزرق أعلى من الأحمر بـ 50%
    ارتفاع الحرف الكبير في الـ HUD 6.25% من طول الصورة، REC يبدأ عند 16.1% من العرض،
    PULL ينتهي عند 83.2%، الاتنين على خط عند 52.5% من الطول.

المطلوب: ffmpeg + ffprobe. numpy اختياري (لعمل الإيقاع الصوتي). Pillow للـ HUD (hud.py).
"""
import argparse, os, random, re, shutil, subprocess, sys

W, H = 1080, 1920
DEFAULT_FPS = 25

# ---------------- الدرجات اللونية ----------------
# base: تنزّل التشبع والإضاءة شوية (بتتحط على كل سيجمنت وقت التقطيع)
GRADE_BASE = ("eq=saturation=0.22:brightness=-0.03,"
              "colorbalance=bs=0.05:bm=0.04:rs=-0.02:rm=-0.02:gs=-0.02:gm=-0.01")
# crush: تكمّل النزول للمرجع (luma ~15، أزرق/أحمر ~1.5). متستخدمهاش على فيديو داكن أصلاً.
GRADE_CRUSH = ("curves=all='0/0 0.25/0.10 0.5/0.28 0.75/0.55 1/0.80',"
               "colorbalance=bs=0.055:bm=0.045:bh=0.03:rs=-0.035:rm=-0.025,"
               "eq=saturation=1.08")
# soft: للفيديو اللي داكن من أصله — نفس الميل الأزرق من غير ما يبقى أسود
GRADE_SOFT = ("colorbalance=bs=0.05:bm=0.04:rs=-0.03:rm=-0.02,"
              "eq=saturation=1.12:gamma=0.96")
GRADES = {"crush": GRADE_CRUSH, "soft": GRADE_SOFT, "none": None}


def run(cmd, quiet=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write((p.stderr or "")[-1500:])
        raise SystemExit(f"ffmpeg فشل: {' '.join(cmd[:6])} ...")
    return p.stdout + p.stderr


def probe(path):
    out = run(["ffprobe", "-v", "error", "-select_streams", "v:0",
               "-show_entries", "stream=width,height,r_frame_rate,duration",
               "-of", "json", path])
    import json
    s = json.loads(out)["streams"][0]
    num, den = (s.get("r_frame_rate") or "25/1").split("/")
    return dict(w=int(s["width"]), h=int(s["height"]),
                fps=float(num) / float(den or 1), dur=float(s.get("duration") or 0))


def detect_cuts(path, threshold=0.40, min_len=0.35):
    """يرجع لستة (بداية، طول) لكل لقطة في المصدر عن طريق درجة تغيّر المشهد."""
    txt = run(["ffmpeg", "-hide_banner", "-i", path, "-vf",
               f"select='gt(scene,{threshold})',showinfo", "-f", "null", "-"])
    times = [float(m) for m in re.findall(r"pts_time:([0-9.]+)", txt)]
    dur = probe(path)["dur"] or (times[-1] + 2 if times else 2)
    marks = [0.0] + sorted(set(t for t in times if 0.05 < t < dur - 0.05)) + [dur]
    shots = []
    for a, b in zip(marks, marks[1:]):
        if b - a >= min_len:
            shots.append((round(a, 2), round(b - a, 2)))
    return shots


def pick_shots(shots, need, min_len=1.10, seed=7):
    """يختار لقطات متوزعة على المصدر كله، مش كلها من أول 10 ثواني."""
    good = [s for s in shots if s[1] >= min_len]
    if len(good) < need:
        good = sorted(shots, key=lambda s: -s[1])[:max(need, len(shots))]
    if len(good) < need:
        raise SystemExit(f"المصدر فيه {len(good)} لقطة كفاية، والمطلوب {need}. قلّل --blocks")
    step = len(good) / need
    return [good[min(len(good) - 1, int(i * step))] for i in range(need)]


def crop_filter(sw, sh, zoom, cx, cy):
    """نافذة 9:16 حقيقية جوه الصورة. دي أهم نقطة: crop مش scale مطوّل."""
    ch = int(sh / zoom) // 2 * 2
    cw = int(round(ch * 9 / 16)) // 2 * 2
    cw = min(cw, sw - sw % 2)
    x = int((sw - cw) * max(0.0, min(1.0, cx)))
    y = int((sh - ch) * max(0.0, min(1.0, cy)))
    return f"crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos", cw, ch


def render(src, out, start, frames, sw, sh, zoom, cx, cy, fps, flash=False, crf=16):
    cf, cw, ch = crop_filter(sw, sh, zoom, cx, cy)
    chain = f"{cf},{GRADE_BASE}"
    if flash:
        chain += (",curves=all='0/0.30 0.35/0.85 0.7/0.98 1/1',"
                  "eq=brightness=0.16:saturation=0.5")
    else:
        chain += ",unsharp=5:5:0.7:5:5:0.0"
    chain += ",format=yuv420p"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", src,
         "-frames:v", str(frames), "-an", "-vf", chain, "-r", str(fps),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
         "-pix_fmt", "yuv420p", out])
    return dict(out=out, crop=f"{cw}x{ch}", zoom=round(zoom, 2))


def hud_enable(start, end, fps, blinks):
    """HUD بيبدأ مقفول، بينوّر ويطفي فريم ورا فريم، وبعدها يثبت."""
    step = 1.0 / fps
    parts = []
    for i in range(blinks):
        a = start + i * 2 * step
        parts.append(f"between(t,{a:.4f},{a + step:.4f})")
    parts.append(f"gte(t,{start + blinks * 2 * step:.4f})*lt(t,{end:.4f})")
    return "gt(" + "+".join(parts) + ",0)"


def synth_bed(path, seconds, bpm=100.0, sr=44100):
    """إيقاع بسيط من الصفر: كيك + ساب + هات. مش موسيقى حد، فمفيش رخصة عليه."""
    import numpy as np, wave
    n = int(sr * seconds); t = np.arange(n) / sr
    out = np.zeros((n, 2), np.float32)
    beat = 60.0 / bpm

    def add(sig, at, gain=1.0):
        i = int(at * sr)
        if i >= n: return
        m = min(len(sig), n - i)
        out[i:i + m, 0] += sig[:m] * gain
        out[i:i + m, 1] += sig[:m] * gain

    L = int(0.28 * sr); tt = np.arange(L) / sr
    f = np.linspace(120, 44, L)
    kick = (np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 18) * 0.9).astype(np.float32)
    b = 0.0
    while b < seconds - 0.3:
        add(kick, b); b += beat
    out[:, 0] += (np.sin(2 * np.pi * 41 * t) * 0.05).astype(np.float32)
    out[:, 1] += (np.sin(2 * np.pi * 41.3 * t) * 0.05).astype(np.float32)
    rng = np.random.default_rng(7)
    L = int(0.05 * sr); tt = np.arange(L) / sr
    hat = (np.diff(np.concatenate([[0], rng.normal(0, 1, L)])).astype(np.float32)
           * np.exp(-tt * 90) * 0.16)
    b = beat / 2
    while b < seconds - 0.3:
        add(hat, b); b += beat
    fade = int(0.4 * sr)
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    out = np.clip(out, -1, 1)
    out *= 0.85 / max(1e-6, float(np.abs(out).max()))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((out * 32767).astype("<i2").tobytes())
    return path


def main():
    ap = argparse.ArgumentParser(description="ريل رأسي بنفس ستايل المرجع")
    ap.add_argument("-s", "--source", required=True)
    ap.add_argument("-o", "--out", required=True)
    ap.add_argument("--fps", type=int, default=DEFAULT_FPS)
    ap.add_argument("--blocks", type=int, default=7, help="كل بلوك = 3 لقطات + كتّة")
    ap.add_argument("--shot-frames", type=int, default=28, help="طول اللقطة بالفريم (28 = 1.12s)")
    ap.add_argument("--burst-slices", type=int, default=5, help="كام فريم سريع في الكتّة")
    ap.add_argument("--burst-step", type=float, default=0.14, help="المسافة بالثواني بين فريمات الكتّة")
    ap.add_argument("--opener-frames", type=int, default=30)
    ap.add_argument("--fade-frames", type=int, default=6)
    ap.add_argument("--grade", choices=list(GRADES), default="crush")
    ap.add_argument("--hud", dest="hud", action="store_true", default=True)
    ap.add_argument("--no-hud", dest="hud", action="store_false")
    ap.add_argument("--hud-start", type=float, default=1.20)
    ap.add_argument("--hud-blinks", type=int, default=4)
    ap.add_argument("--music", help="ملف موسيقى (اتأكد من رخصته)")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--work", default=None, help="مجلد الشغل المؤقت")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()

    src = os.path.abspath(a.source)
    out = os.path.abspath(a.out)
    work = a.work or (os.path.splitext(out)[0] + "_work")
    seg = os.path.join(work, "seg")
    os.makedirs(seg, exist_ok=True)
    rnd = random.Random(a.seed)

    info = probe(src)
    sw, sh = info["w"], info["h"]
    print(f"المصدر: {sw}x{sh} · {info['dur']:.2f}s · {info['fps']:.2f}fps")

    cuts = detect_cuts(src)
    n_shots = a.blocks * 3 + 4
    shots = pick_shots(cuts, n_shots, seed=a.seed)
    print(f"لقيت {len(cuts)} لقطة · هختار منهم {len(shots)}")

    # خطة التقطيع
    seq = [("opener", None, a.opener_frames)]
    si = 0
    for b in range(a.blocks):
        for _ in range(3):
            seq.append(("shot", shots[si], a.shot_frames)); si += 1
        seq.append(("burst", shots[si % len(shots)], None))
    for _ in range(3):
        seq.append(("shot", shots[si % len(shots)], a.shot_frames)); si += 1

    files, used = [], []
    for n, (kind, shot, frames) in enumerate(seq, 1):
        if kind == "burst":
            st, d = shot
            base = st + min(0.20, max(0.0, d - 1.20))
            for j in range(a.burst_slices):
                f = os.path.join(seg, f"b{n:03d}_{j}.mp4")
                used.append(render(src, f, base + j * a.burst_step, 1, sw, sh,
                                   2.0 + 0.06 * j, rnd.uniform(0.42, 0.58), 0.48, a.fps))
                files.append(f)
            f = os.path.join(seg, f"b{n:03d}_flash.mp4")
            used.append(render(src, f, base + a.burst_step * a.burst_slices + 0.20, 1,
                               sw, sh, 2.30, rnd.uniform(0.45, 0.55), 0.48, a.fps, flash=True))
            files.append(f)
            continue
        st, d = shot if shot else shots[0]
        start = st + min(0.10, max(0.0, d - 1.20))
        zoom = rnd.choice([1.00, 1.05, 1.10, 1.14, 1.18, 1.22])
        cx = rnd.uniform(0.40, 0.60)
        f = os.path.join(seg, f"s{n:03d}.mp4")
        used.append(render(src, f, start, frames, sw, sh, zoom, cx, 0.45, a.fps))
        files.append(f)

    total = sum(a.opener_frames if k == "opener" else (frames or 0) for k, _, frames in seq)
    total += a.burst_slices * a.blocks + a.blocks + a.fade_frames
    seconds = total / a.fps

    black = os.path.join(seg, "fade.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
         f"color=c=black:s={W}x{H}:r={a.fps}", "-frames:v", str(a.fade_frames),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", black])
    files.append(black)

    lst = os.path.join(seg, "list.txt")
    with open(lst, "w") as fh:
        for f in files:
            fh.write(f"file '{f}'\n")
    concat = os.path.join(work, "concat.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", lst, "-c", "copy", concat])

    # ---------------- التصدير النهائي ----------------
    chain = []
    g = GRADES[a.grade]
    if g:
        chain.append(g)
    chain.append("format=yuv420p")
    vfilter = ",".join(chain)

    hud_png = None
    if a.hud:
        hud_png = os.path.join(work, "hud.png")
        if not os.path.exists(hud_png):
            here = os.path.dirname(os.path.abspath(__file__))
            run([sys.executable, os.path.join(here, "hud.py"), "--out", hud_png])

    # صوت
    audio = None
    if not a.no_audio:
        if a.music:
            audio = a.music
        else:
            try:
                import numpy  # noqa
                audio = os.path.join(work, "bed.wav")
                synth_bed(audio, seconds)
            except ImportError:
                print("numpy مش موجود — الصوت هيطلع ساكت. نزّل numpy أو استخدم --music")

    cmd = ["ffmpeg", "-v", "error", "-y", "-i", concat]
    if hud_png:
        cmd += ["-i", hud_png]
    if audio:
        cmd += ["-i", audio]
    fc = f"[0:v]{vfilter}[g]"
    if hud_png:
        en = hud_enable(a.hud_start, seconds - a.fade_frames / a.fps, a.fps, a.hud_blinks)
        fc += f";[g][1:v]overlay=0:0:enable='{en}',format=yuv420p[v]"
    else:
        fc += ";[g]null[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]"]
    if audio:
        cmd += ["-map", f"{2 if hud_png else 1}:a", "-c:a", "aac", "-b:a", "128k"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22",
            "-pix_fmt", "yuv420p", "-t", f"{seconds:.3f}",
            "-movflags", "+faststart", out]
    run(cmd)

    print(f"\nخلص: {out}")
    print(f"  {seconds:.2f}s · {W}x{H} · {a.fps}fps · {total} فريم · درجه {a.grade}")
    if hud_png:
        print(f"  HUD: {hud_png}")
    if audio:
        print(f"  صوت: {audio}")
    print("\nشوف الملف بعينك قبل ما تبعت: افتح فريم من النص وشوف الـ HUD،"
          " وفريم من أول ثانية (المفروض من غير HUD)، وفريم من آخر الكتّة (الأبيض).")


if __name__ == "__main__":
    main()
