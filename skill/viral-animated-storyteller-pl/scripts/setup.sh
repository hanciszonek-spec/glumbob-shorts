#!/bin/bash
# Pobiera darmowy głos (Supertonic 3) i Whisper z rejestru npm do katalogu cache. Uruchom raz na sesję.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"; C="${STORY_CACHE:-$HOME/.cache/storyteller}"
mkdir -p "$C/dl" "$C/tts" "$C/asr"; cd "$C/dl"
pip install --break-system-packages -q sherpa-onnx==2.0.4 faster-whisper scipy numpy playwright 2>&1 | grep -v WARN || true
get(){ [ -d "$2" ] || { f=$(npm pack "$1" --ignore-scripts 2>/dev/null | tail -1); mkdir -p "$2"; tar xzf "$f" -C "$2"; rm "$f"; }; }
if ! (cd "$C/tts" && sha256sum --status -c "$HERE/voice.sha256" 2>/dev/null); then
  for s in "" -2 -3; do get "@3sln/donki-lle-voice-multi$s@0.1.1" "donki-lle-voice-multi$s"; done
  python3 -I "$HERE/build_voice.py" "$C/dl" "$C/tts"
  (cd "$C/tts" && sha256sum --quiet -c "$HERE/voice.sha256")
fi
W=ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73
if [ "$(sha256sum "$C/asr/model.bin" 2>/dev/null | cut -d' ' -f1)" != $W ]; then
  for i in 0 1 2 3; do get "@tabatajahoda/clapia-whisper-small-p$i@1.0.0" "w$i"; done
  cat w{0,1,2,3}/package/model.bin.part* > "$C/asr/model.bin"; cp w0/package/*.json "$C/asr/"
  [ "$(sha256sum "$C/asr/model.bin" | cut -d' ' -f1)" = $W ]
fi
rm -rf "$C/dl"; echo "GOTOWE: $C"
