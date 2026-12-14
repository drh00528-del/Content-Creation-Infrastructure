#!/usr/bin/env bash
# تجميع حلقة كاملة: مشاهد + صوت + عناوين -> نسخة يوتيوب + نسخة شورتس
# الاستخدام: bash Video_Automation/build_episode.sh /مسار/مجلد_الحلقة
#
# شكل المجلد المطلوب:
#   episode_12/scenes/scene_01.mp4, scene_02.mp4, ...
#   episode_12/voice_clean.wav
#   episode_12/subtitles.srt        (اختياري)
#   episode_12/music.mp3            (اختياري)

set -u
EP="${1:-}"
if [ -z "$EP" ] || [ ! -d "$EP" ]; then
  echo "الاستخدام: bash Video_Automation/build_episode.sh /مسار/مجلد_الحلقة"
  exit 1
fi

SCENES="$EP/scenes"
VOICE="$EP/voice_clean.wav"
SUBS="$EP/subtitles.srt"
MUSIC="$EP/music.mp3"

if [ ! -d "$SCENES" ]; then
  echo "مفيش مجلد scenes جوه $EP"
  exit 1
fi

# 1) قائمة المشاهد بالترتيب (مرة واحدة، من غير إعادة)
LIST="$EP/scenes.txt"
: > "$LIST"
for f in "$SCENES"/*.mp4; do
  [ -e "$f" ] || continue
  echo "file '$f'" >> "$LIST"
done
echo "1/4 عدد المشاهد: $(grep -c . "$LIST" || true)"

# 2) وصل المشاهد (بدون إعادة ترميز = سريع)
CONCAT="$EP/_scenes.mp4"
ffmpeg -y -hide_banner -loglevel error -f concat -safe 0 -i "$LIST" -c copy "$CONCAT"
echo "2/4 اتوصلوا في: $CONCAT"

# 3) حط الصوت
SILENT="$EP/_silent.mp4"
if [ -f "$VOICE" ]; then
  ffmpeg -y -hide_banner -loglevel error -i "$CONCAT" -i "$VOICE" \
    -map 0:v:0 -map 1:a:0 -c:v copy -c:a aac -b:a 192k -shortest "$SILENT"
  echo "3/4 الصوت اتحط"
else
  cp "$CONCAT" "$SILENT"
  echo "3/4 مفيش ملف صوت — كملت من غيره"
fi

# 4) العناوين + التصدير
YT="$EP/final_youtube_1080p.mp4"
SHORTS="$EP/final_shorts_9x16.mp4"

if [ -f "$SUBS" ]; then
  echo "4/4 بحرق العناوين وأصدّر…"
  ffmpeg -y -hide_banner -loglevel error -i "$SILENT" \
    -vf "subtitles='$SUBS':force_style='FontName=Arial,FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2,Shadow=0,Alignment=2,MarginV=40'" \
    -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy "$YT"
else
  echo "4/4 مفيش عناوين — بصدّر من غير حرق…"
  ffmpeg -y -hide_banner -loglevel error -i "$SILENT" \
    -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a copy "$YT"
fi

# نسخة الشورتس: قص من النص لـ9:16
ffmpeg -y -hide_banner -loglevel error -i "$YT" \
  -vf "crop=ih*9/16:ih,scale=1080:1920" \
  -c:v libx264 -preset medium -crf 21 -pix_fmt yuv420p -c:a copy "$SHORTS"

rm -f "$CONCAT" "$SILENT"
echo ""
echo "خلصت:"
echo "  يوتيوب: $YT"
echo "  شورتس:  $SHORTS"
echo "اتفرج على الاتنين كاملين قبل الرفع."
