"""주인공 사망 소리 (2026-12-04 사용자 결정: 사망 소리). PixelLab create_sound_effect 원본(raw_death/)을 다듬어 씀.
- player_death: 무릎이 돌바닥에 닿고 망토·가죽이 스치며 털썩 쓰러지는 소리 + 짧은 마지막 숨 (쓰러지는 순간)
- you_died: 낮은 종 한 번 + 어두운 합창 패드가 부풀었다 사라짐 (YOU DIED 판이 뜰 때)
실행: python assets/sounds/build_death_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_death")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"player_death": ("player_death.wav", 1.5), "you_died": ("you_died.wav", 3.0)}


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:14s} {secs:.2f}s")


if __name__ == "__main__":
    main()
