"""LE CONDOGLIANZE - global production configuration."""
import os; os.environ.setdefault("OPENCV_IO_ENABLE_OPENEXR", "1")
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS, TEXTURES, SCENES = ROOT / "assets", ROOT / "textures", ROOT / "scenes"
FRAMES, AUDIO, PREVIEWS, FINAL = ROOT / "frames", ROOT / "audio", ROOT / "previews", ROOT / "final"
for _d in (ASSETS, TEXTURES, SCENES, FRAMES, AUDIO, PREVIEWS, FINAL):
    _d.mkdir(parents=True, exist_ok=True)

TITLE = "LE CONDOGLIANZE"
FPS = 24
DURATION = 120
TOTAL_FRAMES = FPS * DURATION          # 2880
MASTER_W, MASTER_H = 2048, 858         # 2.387:1
SHUTTER = 0.5                          # 180 degrees
SR = 48000

# third-party CC0 / open assets (see README for how to fetch them)
MH = Path(os.environ.get("LC_MAKEHUMAN", "/home/user/makehumancommunity/makehuman/makehuman/data"))
MPFB = Path(os.environ.get("LC_MPFB", "/home/user/makehumancommunity/mpfb2/src/mpfb/data"))
VOICES = Path(os.environ.get("LC_VOICES", "/opt/film/dl/voices"))
ASR = Path(os.environ.get("LC_ASR", "/opt/film/dl/asr/x/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8"))
SF2 = Path(os.environ.get("LC_SF2", "/usr/share/sounds/sf2/FluidR3_GM.sf2"))

def tc(seconds):
    return int(round(seconds * FPS))
