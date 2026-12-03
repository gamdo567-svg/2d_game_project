"""다크플레임 그림 (2026-12-04 사용자 결정: 불 + 어둠 = 꺼지지 않는 검은 불).

불 그림(검 이펙트·점화·찌르기용, 타는 몸 불꽃)을 그대로 쓰고 색만 바꾼다: 불의 열 단계(흰 → 노랑 → 주황 → 다홍 → 검붉음)를
뒤집어 가장 뜨거운 가운데가 새까맣고, 바깥으로 갈수록 짙은 보라 → 보라 → 밝은 연보라 테두리로 빛나게 (검은 불).
투명도는 그대로. 불 그림을 바꾸면 이 스크립트를 다시 돌린다.
출력: assets/images/effects/sword_enchant/dark_flame*.png, assets/images/effects/burn/dark_flame_*.png
실행: python assets/concepts/pixellab/dark_flame/build_dark_flame.py
"""
from __future__ import annotations

import glob
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
SWORD = os.path.join(ROOT, "assets", "images", "effects", "sword_enchant")
BURN = os.path.join(ROOT, "assets", "images", "effects", "burn")
# 불의 열 단계 (뜨거운 것부터) → 다크플레임 색
FIRE_LEVELS = [(255, 246, 200), (255, 210, 80), (255, 145, 38), (235, 78, 29), (170, 37, 32)]
DARK_LEVELS = [(16, 6, 24), (40, 12, 58), (92, 28, 136), (158, 68, 220), (214, 152, 255)]


def recolor(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if not a:
                continue
            k = min(range(len(FIRE_LEVELS)), key=lambda i: sum((c - f) ** 2 for c, f in zip((r, g, b), FIRE_LEVELS[i])))
            if a < 120:  # 옅게 비치는 겉불은 한 단계 바깥 색 (테두리가 빛나 보이게)
                k = min(len(DARK_LEVELS) - 1, k + 1)
            px[x, y] = DARK_LEVELS[k] + (a,)
    return im


def main() -> None:
    jobs = [(p, os.path.join(SWORD, os.path.basename(p).replace("fire", "dark_flame", 1)))
            for p in glob.glob(os.path.join(SWORD, "fire*.png"))]
    jobs += [(p, os.path.join(BURN, "dark_" + os.path.basename(p)))
             for p in glob.glob(os.path.join(BURN, "flame_*.png"))]
    for src, dst in jobs:
        recolor(Image.open(src)).save(dst)
        print(os.path.relpath(dst, ROOT))


if __name__ == "__main__":
    main()
