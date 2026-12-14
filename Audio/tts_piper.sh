#!/usr/bin/env bash
# توليد صوت من نص باستخدام Piper (صوت محلي، بدون إنترنت وبدون فلوس)
# الاستخدام: bash Audio/tts_piper.sh /مسار/النص.txt /مسار/صوت_عربي.onnx /مسار/الناتج.wav
#
# مهم: المتاح عربي صوت واحد أردني: ar_JO-kareem. مفيش صوت مصري.
# نزّل الموديل من صفحة piper-voices على HuggingFace (rhasspy/piper-voices) وحطه في مجلد.
# ثبّت Piper مرة واحدة:  pip install piper-tts

set -u
TEXT_FILE="${1:-}"
MODEL="${2:-}"
OUT="${3:-}"

if [ -z "$TEXT_FILE" ] || [ -z "$MODEL" ] || [ -z "$OUT" ]; then
  echo "الاستخدام: bash Audio/tts_piper.sh النص.txt الموديل.onnx الناتج.wav"
  exit 1
fi

echo "بطلع الصوت من النص…"
piper --model "$MODEL" --output_file "$OUT" < "$TEXT_FILE"

echo "تم: $OUT"
echo "نصيحة: اطلب كل سطور شخصية واحدة في طلب واحد، مش سطر سطر."
