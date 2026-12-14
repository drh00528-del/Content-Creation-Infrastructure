#!/usr/bin/env bash
# حرق العناوين على الفيديو (نسخة منفصلة لو عايز تغيّر الشكل)
# الاستخدام: bash Video_Automation/burn_subtitles.sh فيديو.mp4 عناوين.srt الناتج.mp4
#
# ملاحظات عن العربي:
#  - السطر العربي لازم يبقى في ملف srt سليم (UTF-8) — SubtitleEdit بيحفظ كده.
#  - لو الحروف طلعت مقطوعة أو مقلوبة، غيّر الخط لخط عربي متسطب على الجهاز:
#    FontName=Arial  ->  FontName=Amiri  (أو أي خط عربي عندك)

set -u
IN="${1:-}"; SUBS="${2:-}"; OUT="${3:-}"
if [ -z "$IN" ] || [ -z "$SUBS" ] || [ -z "$OUT" ]; then
  echo "الاستخدام: bash Video_Automation/burn_subtitles.sh فيديو.mp4 عناوين.srt الناتج.mp4"
  exit 1
fi

ffmpeg -y -hide_banner -loglevel error -i "$IN" \
  -vf "subtitles='$SUBS':force_style='FontName=Arial,FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=45'" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy "$OUT"

echo "تم: $OUT"
