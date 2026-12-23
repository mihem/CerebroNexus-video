#!/usr/bin/env bash
# One entry point for the CerebroNexus videos; <video> is long, short, or catchy.
#   ./make.sh video <video>            everything: picture, music, sound, finished files -> out/<video>/
#   ./make.sh sound <video>            the same, but with the picture that is already there
#   ./make.sh still <video> <s ...>    single pictures at these seconds -> out/stills/
#   ./make.sh speak [line ...]         speak voice/script.json again, all lines or only these (VOICE=af_heart SPEED=0.95)
#   ./make.sh samples                  download and prepare the recorded instruments -> music/samples/
set -euo pipefail
R=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd); cd "$R"
export VOICE=${VOICE:-af_heart} PYTHONDONTWRITEBYTECODE=1
if [ $# -eq 0 ]; then sed -n '2,/^set /{/^set /d;s/^# \{0,1\}//;p}' "$0"; exit 1; fi
cmd=$1; shift

# run in the environment with the fixed tool versions
case $cmd in video|sound|still|samples)
  if [ -z "${VIDEO_ENV:-}" ]; then export VIDEO_ENV=1; exec nix-shell "$R/env.nix" --run "$(printf '%q ' "$R/make.sh" "$cmd" "$@")"; fi ;;
esac
case $cmd in video|sound|still)
  VERSION=${1:?long, short, or catchy}; shift; export VERSION; out=out/$VERSION
  case $VERSION in long|short) script=compose/render.py ;; catchy) script=compose/catchy.py ;; *) echo "unknown video: $VERSION"; exit 1 ;; esac ;;
esac

loudness() { ffmpeg -hide_banner -i "$1" -af ebur128 -f null - 2>&1 | grep 'I:' | tail -1 | awk '{print $2}'; }

music() { # <script> <loudness in LUFS> <limiter>
  python "$1" "$out/raw.wav"
  ffmpeg -v error -y -i "$out/raw.wav" -af "volume=$(echo "$2 - ($(loudness "$out/raw.wav"))" | bc)dB,aresample=192000,alimiter=$3:level=false,aresample=48000" -c:a pcm_s16le "$out/music.wav"
  rm "$out/raw.wav"
}

mux() { # <sound> <bitrate> <finished file> [more ffmpeg options]
  ffmpeg -v error -y -i "$out/picture.mp4" -i "$1" -map 0:v -map 1:a -c:v copy -c:a aac -b:a "$2" "${@:4}" -movflags +faststart "$out/$3"
}

under_30MB() { # two passes with a fixed bitrate; if the video gets longer, choose a lower BITRATE
  local f=$out/CerebroNexus_long_without_music_under_30MB.mp4
  local v=(-c:v libx264 -preset slow -b:v "${BITRATE:-2300k}" -maxrate 9000k -bufsize 12000k -passlogfile "$out/pass" -pix_fmt yuv420p)
  ffmpeg -v error -y -i "$out/picture.mp4" -an "${v[@]}" -pass 1 -f null /dev/null
  ffmpeg -v error -y -i "$out/picture.mp4" -i "$out/voice.wav" -map 0:v -map 1:a "${v[@]}" -pass 2 \
    -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 128k -movflags +faststart "$f"
  rm -f "$out"/pass-0.log*
  [ "$(stat -c %s "$f")" -lt 30000000 ] || echo "WARNING: $f is over 30 MB, choose a lower BITRATE"
}

sound() {
  if [ "$VERSION" = catchy ]; then # -14 LUFS, the usual level of social media
    music music/catchy.py -13.6 limit=0.80:attack=3:release=90
    mux "$out/music.wav" 224k CerebroNexus_catchy.mp4 -shortest
  else
    music music/marimba.py -16 limit=0.82:attack=4:release=120
    python compose/render.py cues "$out/cues.json" >/dev/null
    python compose/sound.py "$out/cues.json" "voice/clips/$VOICE" "$out/music.wav" "$out"
    mux "$out/voice_music.wav" 224k "CerebroNexus_$VERSION.mp4"
    if [ "$VERSION" = long ]; then mux "$out/voice.wav" 192k CerebroNexus_long_without_music.mp4; under_30MB; fi
  fi
  ls -lh "$out"/CerebroNexus_*.mp4
}

case $cmd in
video) mkdir -p "$out"; python $script video "$out/picture.mp4"; sound ;;
sound) sound ;;
still) python $script still "$@" ;;
speak) cd voice; HF_HUB_OFFLINE=1 nix-shell env.nix --run "python speak.py $(printf '%q ' "$VOICE" "${SPEED:-0.95}" "$@")" ;;
samples) d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; python music/samples.py "$d" ;;
*) echo "unknown command: $cmd"; exit 1 ;;
esac
