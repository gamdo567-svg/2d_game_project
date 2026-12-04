"""분신 텔포 소리 (2026-12-04 사용자 결정: 텔포 소리). PixelLab create_sound_effect 원본(raw_shadow/)을 다듬어 씀.
- shadow_teleport: 어둠 속으로 휙 빨려 들었다가 낮게 '퐁' 하고 나타나는 소리 (분신 자리로 순간이동할 때)
실행: python assets/sounds/build_shadow_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_shadow")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"shadow_teleport": ("shadow_teleport.wav", 0.8)}


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:16s} {secs:.2f}s")


if __name__ == "__main__":
    main()
