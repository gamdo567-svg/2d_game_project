"""주인공이 맞을 때 소리 (2026-12-01 사용자: 신음이 캐릭터와 너무 안 어울리는 목소리이고 오래 신음함).

예전 player_hurt 는 높고 밝은 젊은 목소리 신음 (0.38초 내내 큼, 높은 소리가 많음). 후드를 깊이 쓴 과묵한 검사에 맞게
PixelLab 으로 세 개를 만들어 (raw_hurt/) 비교: a 이를 악문 숨소리(밝고 쉿 소리), b 망토·가죽에 맞는 둔탁한 타격 + 아주 짧게 참는 낮은 소리,
c 낮은 '흡' 소리(길게 끎). 목소리보다 맞는 소리가 앞서는 b 를 0.3초로 짧게 끊어 씀.

실행: python assets/sounds/build_hurt_sfx.py   → assets/sounds/sfx/player_hurt.wav
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_hurt")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"player_hurt": ("hurt_b.wav", 0.3)}  # 게임 소리 이름 → (원본, 최대 길이 초)


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:14s} {secs:.2f}s")


if __name__ == "__main__":
    main()
