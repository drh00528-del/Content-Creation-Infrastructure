#!/usr/bin/env bash
# تنظيف صوت الحلقة: شيل ضوضاء + ضبط مستوى + قص السكوت + WAV نضيف
# الاستخدام:  bash Audio/clean_voice.sh /مسار/المجلد_اللي_فيه_الصوت
# الناتج:     ملف voice_clean.wav جنب الملف الأصلي

set -u
IN_DIR="${1:-}"
if [ -z "$IN_DIR" ] || [ ! -d "$IN_DIR" ]; then
  echo "استخدم الأمر كده: bash Audio/clean_voice.sh /مسار/المجلد"
  exit 1
fi

found=0
for f in "$IN_DIR"/*.wav "$IN_DIR"/*.m4a "$IN_DIR"/*.mp3; do
  [ -e "$f" ] || continue
  found=1
  out="$IN_DIR/voice_clean.wav"
  echo "بظبط: $f"
  ffmpeg -y -hide_banner -loglevel error -i "$f" \
    -af "highpass=f=80,afftdn=nf=-25,silenceremove=start_periods=1:start_duration=0.15:start_threshold=-45dB:stop_periods=-1:stop_duration=0.35:stop_threshold=-45dB,loudnorm=I=-16:TP=-1.5:LRA=11" \
    -ar 48000 -ac 1 -c:a pcm_s16le "$out"
  echo "تم: $out"
done

if [ "$found" -eq 0 ]; then
  echo "مفيش ملفات صوت في المجلد ده."
  exit 1
fi

echo ""
echo "خلاص. راجع الملف في أي مشغل صوت قبل ما تكمل."
