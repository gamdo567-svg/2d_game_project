"""상자 소리 (2026-12-04 사용자 요청: 상자를 열면 회복템·룬이 튀어나와 가방에). PixelLab 원본(raw_chest/)을 다듬어 씀.
- chest_open: 자물쇠가 풀리며 무거운 뚜껑이 삐걱 열리고 보물이 반짝
- loot_pickup: 아이템이 가방에 쏙 들어가는 짧은 소리
실행: python assets/sounds/build_chest_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_chest")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"chest_open": ("chest_open.wav", 1.0), "loot_pickup": ("loot_pickup.wav", 0.45)}


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:12s} {secs:.2f}s")


if __name__ == "__main__":
    main()
