"""상자 그림 (2026-12-04 사용자 요청: 상자 시스템).

PixelLab create_image_pixflux (32×32, 정면에서 조금 위, 시드 88): 나무 상자(기존 소품 나무 상자 더미의 색을 팔레트로)·철 상자.
열린 그림은 닫힌 그림의 위쪽(뚜껑, 32×17)만 inpaint_image 로 다시 그려 몸통이 똑같음 (닫힘 → 열림이 자연스럽게).
처음 만든 비스듬한 상자(첫 시도)는 기존 소품과 시점이 안 맞아 버림.
실행: python assets/concepts/pixellab/chests/build_chests.py   → assets/images/chests/<종류>_<closed|open>.png
"""
from __future__ import annotations

import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "images", "chests")


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for kind in ("wood", "iron"):
        for state in ("closed", "open"):
            shutil.copy(os.path.join(HERE, f"{kind}_{state}.png"), os.path.join(OUT, f"{kind}_{state}.png"))
            print(kind, state)


if __name__ == "__main__":
    main()
