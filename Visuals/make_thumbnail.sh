#!/usr/bin/env bash
# عمل صورة غلاف 1280x720 من فريم فيديو + لوجو
# الاستخدام: bash Visuals/make_thumbnail.sh /مسار/فيديو.mp4 /مسار/لوجو.png
# الناتج:    thumbnail.png في مجلد Visuals/out

set -u
VIDEO="${1:-}"
LOGO="${2:-}"
OUT_DIR="$(dirname "$0")/out"
mkdir -p "$OUT_DIR"

if [ -z "$VIDEO" ] || [ ! -f "$VIDEO" ]; then
  echo "الاستخدام: bash Visuals/make_thumbnail.sh فيديو.mp4 لوجو.png"
  exit 1
fi

FRAME="$OUT_DIR/frame.png"
THUMB="$OUT_DIR/thumbnail.png"

echo "1/3 باخد فريم من الفيديو…"
ffmpeg -y -hide_banner -loglevel error -ss 00:00:03 -i "$VIDEO" -frames:v 1 "$FRAME"

echo "2/3 بجهّز الغلاف 1280x720…"
if [ -n "$LOGO" ] && [ -f "$LOGO" ]; then
  ffmpeg -y -hide_banner -loglevel error -i "$FRAME" -i "$LOGO" \
    -filter_complex "[0:v]scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720[bg];[1:v]scale=200:-1[logo];[bg][logo]overlay=W-w-30:H-h-30" \
    -frames:v 1 "$THUMB"
else
  ffmpeg -y -hide_banner -loglevel error -i "$FRAME" \
    -vf "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720" \
    -frames:v 1 "$THUMB"
fi

echo "3/3 تم: $THUMB"
echo ""
echo "لو عايز تشيل خلفية العنصر: python -m rembg i الصورة.png الناتج.png"
