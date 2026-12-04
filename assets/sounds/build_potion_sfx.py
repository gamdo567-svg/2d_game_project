"""포션 소리 (2026-12-04 사용자 요청: 회복 포션). PixelLab create_sound_effect 원본(raw_potion/)을 다듬어 씀.
- potion_drink: 코르크 '퐁' + 꿀꺽꿀꺽 (마시기 시작할 때)
- potion_heal: 따뜻하게 반짝이는 회복 소리 (다 마셔 효과가 들어갈 때)
실행: python assets/sounds/build_potion_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_potion")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"potion_drink": ("potion_drink.wav", 0.8), "potion_heal": ("potion_heal.wav", 0.9)}


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:14s} {secs:.2f}s")


if __name__ == "__main__":
    main()
