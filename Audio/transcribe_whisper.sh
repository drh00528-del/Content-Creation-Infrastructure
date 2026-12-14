#!/usr/bin/env bash
# تحويل كلام الحلقة لعناوين بتوقيتات (srt) باستخدام Whisper
# الاستخدام: bash Audio/transcribe_whisper.sh /مسار/voice_clean.wav ar
# ملاحظة: لو Whisper مش متسطب، ثبته مرة واحدة بالأمر:  pip install -U openai-whisper
#        الأسرع والأخف:  pip install -U faster-whisper   (بعد كده استخدم whisper-ctranslate2 بنفس الفكرة)

set -u
IN="${1:-}"
LANG_CODE="${2:-ar}"

if [ -z "$IN" ] || [ ! -f "$IN" ]; then
  echo "استخدم الأمر كده: bash Audio/transcribe_whisper.sh /مسار/الصوت.wav ar"
  exit 1
fi

OUT_DIR="$(dirname "$IN")"
echo "بسمع الصوت وأطلع العناوين… (مرة واحدة على الحلقة كلها)"
whisper "$IN" \
  --language "$LANG_CODE" \
  --model medium \
  --task transcribe \
  --output_format srt \
  --output_dir "$OUT_DIR" \
  --verbose False

echo ""
echo "العناوين جاهزة في: $OUT_DIR"
echo "افتح ملف الـ srt في SubtitleEdit وظبط العربي واحفظ."
