#!/bin/bash
# Prepara una macchina Linux x86_64 (testato su Ubuntu 24.04) per il render di «Il duello del vento» (VFX).
# Scarica: Blender 5.3 come modulo Python (bpy, da PyPI), MPFB2 (github.com/makehumancommunity/mpfb2,
# commit fissato), le librerie della post-produzione. Idempotente: si può rilanciare.
set -euo pipefail
cd "$(dirname "$0")"
HERE=$PWD
REPO=$(cd .. && pwd)
LSV=$REPO/la_soglia_del_vento               # libreria attori/toon/pose condivisa con il corto precedente
MPFB_COMMIT=3dd4b202ab5c2f1ac47e391d89302e0258ca3803
BPY_VERSION=5.3.0

say() { printf '\n== %s\n' "$*"; }

say "1/5 pacchetti di sistema (ffmpeg, git, Mesa EGL per il render senza schermo)"
if command -v apt-get >/dev/null 2>&1; then
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO="sudo"
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq ffmpeg git curl libegl1 libegl-mesa0 libgl1 libgl1-mesa-dri libgbm1 \
    libxkbcommon0 libsm6 libxrender1 libxi6 libxxf86vm1 libxfixes3 libx11-6 fonts-dejavu-core >/dev/null
else
  echo "apt-get non trovato: installa a mano ffmpeg (con libx264 e aac), git e le librerie Mesa EGL/GL."
fi
command -v ffmpeg >/dev/null || { echo "ERRORE: ffmpeg mancante"; exit 1; }
ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || { echo "ERRORE: ffmpeg senza libx264"; exit 1; }

say "2/5 uv (gestore Python) e Python 3.13"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

say "3/5 Blender $BPY_VERSION come modulo bpy -> $LSV/.venv"
if ! "$LSV/.venv/bin/python" -c "import bpy, sys; sys.exit(bpy.app.version_string != '$BPY_VERSION')" 2>/dev/null; then
  uv venv --python 3.13 "$LSV/.venv"
  uv pip install --python "$LSV/.venv/bin/python" "bpy==$BPY_VERSION"
fi

say "4/5 MPFB2 (corpo umano, target, rig) -> $LSV/assets/mpfb2"
mkdir -p "$LSV/assets"
if [ ! -d "$LSV/assets/mpfb2/.git" ]; then
  git clone --quiet https://github.com/makehumancommunity/mpfb2.git "$LSV/assets/mpfb2"
fi
git -C "$LSV/assets/mpfb2" fetch --quiet origin || true
git -C "$LSV/assets/mpfb2" checkout --quiet "$MPFB_COMMIT"

say "5/5 post-produzione e audio -> $HERE/.venv"
[ -x "$HERE/.venv/bin/python" ] || uv venv --python 3.13 "$HERE/.venv"
uv pip install --python "$HERE/.venv/bin/python" -r "$HERE/requirements.txt"

say "verifica: bpy, add-on MPFB, materiali toon"
EGL_PLATFORM=${EGL_PLATFORM:-surfaceless} "$LSV/.venv/bin/python" - <<'PY'
import sys, os
sys.path.insert(0, os.getcwd())
import bpy
import cast
cast.C.enable_addons()
import addon_utils
ok = any(m.__name__.endswith("mpfb") for m in addon_utils.modules() if addon_utils.check(m.__name__)[1])
print("Blender", bpy.app.version_string, "| MPFB attivo:", ok)
sys.exit(0 if ok else 1)
PY
"$HERE/.venv/bin/python" -c "import cv2, numpy, PIL, scipy, pedalboard, pyloudnorm; print('post/audio: ok')"
say "PRONTO. Ora: bash run_all.sh"
