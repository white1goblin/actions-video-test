#!/bin/bash
# prep_ref.sh SRC_DIR OUT_WAV [DENOISE=light|none]
# Every audio file in SRC_DIR (sorted) -> 24 kHz mono, highpass, edge-silence trim, optional light denoise,
# loudness-normalised, joined with 0.25 s gaps, capped at 12 s.
set -e
SRC=$1; OUT=$2; DN=${3:-light}
T=$(mktemp -d); i=0; list=$T/list.txt; : > $list
ffmpeg -v error -f lavfi -i anullsrc=r=24000:cl=mono -t 0.25 -c:a pcm_s16le $T/gap.wav
DNF=""; [ "$DN" = light ] && DNF="afftdn=nr=6:nf=-45,"
for f in $(ls "$SRC" | sort); do
  case "$f" in *.ogg|*.oga|*.opus|*.wav|*.mp3|*.m4a|*.flac|*.aac|*.webm) ;; *) continue;; esac
  i=$((i+1))
  ffmpeg -v error -y -i "$SRC/$f" -ac 1 -ar 24000 -af "highpass=f=70,${DNF}silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.08,areverse,loudnorm=I=-20:TP=-2:LRA=11" -ar 24000 -c:a pcm_s16le $T/c$i.wav
  [ $i -gt 1 ] && echo "file '$T/gap.wav'" >> $list
  echo "file '$T/c$i.wav'" >> $list
done
ffmpeg -v error -y -f concat -safe 0 -i $list -t 12 -ar 24000 -ac 1 -c:a pcm_s16le $T/ref.wav
cp $T/ref.wav "$OUT"; rm -rf $T
ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT"
