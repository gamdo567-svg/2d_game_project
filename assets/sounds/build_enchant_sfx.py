"""검 속성이 입혀지는 순간 소리 (2026-12-01 사용자: E 로 속성을 바를 때 소리가 없음).

E 를 누르면 원래 있던 enchant_<속성> (차오르는 소리)이 울리고, 다 차올라 속성이 터지는 순간
enchant_burst_<속성> 이 울린다. 터지는 소리는 PixelLab 으로 만든 원본(raw_enchant/)을 다듬어 씀.

실행: python assets/sounds/build_enchant_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_enchant")
OUT = os.path.join(HERE, "sfx")
# 게임 소리 이름 → (원본, 앞에서 버릴 초, 최대 길이 초). 불·어둠은 원본이 천천히 커져 터지는 순간에 맞게 앞을 버림
RECIPES = {
    "enchant_burst_fire": ("burst_fire.wav", 0.15, 1.1),
    "enchant_burst_lightning": ("burst_lightning.wav", 0.0, 1.0),
    "enchant_burst_dark": ("burst_dark.wav", 0.2, 1.1),
}


def main() -> None:
    for name, (src, skip, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), skip=skip,
                                   max_secs=max_secs)
        print(f"{name:24s} {secs:.2f}s")


if __name__ == "__main__":
    main()
