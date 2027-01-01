#!/bin/bash
# Główny głos: VoxCPM2 (Apache-2.0). Pobiera model z Hugging Face (3,5 GB) i buduje silnik. Raz na sesję, ok. 5 minut. Najpierw uruchom setup.sh.
set -e
C="${STORY_CACHE:-$HOME/.cache/storyteller}/vox"; mkdir -p "$C"; cd "$C"
H=https://huggingface.co/DennisHuang648/VoxCPM2-GGUF/resolve/main
ok(){ [ "$(sha256sum "$1" 2>/dev/null | cut -d' ' -f1)" = "$2" ]; }
B=0113177abd11303503bf0b705e1613ec5f0a8508cc74a7dfd0f99312b962a962
A=5bde898488ad635ff55d24da53543768fa33d5e5cdc538ce190e5ef831038e85
ok base.gguf $B || curl -fsSL --retry 5 -o base.gguf $H/VoxCPM2-BaseLM-Q8_0.gguf
ok acoustic.gguf $A || curl -fsSL --retry 5 -o acoustic.gguf $H/VoxCPM2-Acoustic-F16.gguf
ok base.gguf $B; ok acoustic.gguf $A
if [ ! -x src/build/bin/voxcpm2-cli ]; then
  rm -rf src; mkdir src; cd src; git init -q; git fetch -q --depth 1 https://github.com/tc-mb/llama.cpp-omni.git 3bfa2df0a0eef03b051ac15ebe205e7edcbc4d28; git checkout -q FETCH_HEAD
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF >/dev/null; cmake --build build --target voxcpm2-cli -j"$(nproc)" >/dev/null; cd ..
fi
printf '#!/bin/bash\nexec "%s/src/build/bin/voxcpm2-cli" "$@"\n' "$C" > voxcpm2-cli; chmod +x voxcpm2-cli; echo "GOTOWE: $C"
