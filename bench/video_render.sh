cd /home/claude/tx2; i=$1; A=$((i*29400)); B=$((A+29400)); [ $B -gt 117550 ] && B=117550
U0=$(awk '/^UPD0 /{print $2}' tracker.sym|tr -d '#'); U1=$(awk '/^UPD1 /{print $2}' tracker.sym|tr -d '#')
set -o pipefail
VF=$A VT=$B ./vid tracker.xpr $U0 $U1 $B /tmp/v/r$i.raw /tmp/v/c$i 0 irq 2>/dev/null | ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 768x216 -r 15625/312 -i - -vf "scale=2304:1296:flags=neighbor:out_color_matrix=bt709:out_range=tv,format=yuv420p,pad=2560:1440:-1:-1:color=0x000022" -c:v libx264 -preset veryfast -crf 14 -tune animation -video_track_timescale 15625 -colorspace bt709 -color_primaries bt709 -color_trc bt709 /tmp/v/tmp$i.mp4 && mv /tmp/v/tmp$i.mp4 /tmp/v/s$i.mp4
ls -la /tmp/v/s$i.mp4; ffprobe -v error -select_streams v -show_entries stream=nb_frames,duration -of csv /tmp/v/s$i.mp4
