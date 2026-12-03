"""검은 번개 감전 그림 (2026-12-04 사용자 결정: 전기 + 어둠 = 체력을 흡수하는 검은 번개).

전기 감전의 파란 그림(몸을 감싼 전기 테두리 *_rim.png, 방전 직전 달아오른 몸 *_charge.png)의 색만 보라로 바꿔
*_rim_dark.png / *_charge_dark.png 를 만든다 (밝기 단계는 그대로: 밝은 곳 연보라, 어두운 곳 검보라).
플라즈마 (같은 날, 불 + 전기): 같은 방법으로 분홍 *_rim_plasma.png / *_charge_plasma.png (큰 번개에 맞아 굳을 때).
출력: assets/images/{dummy,golem,spider}/ 의 *_dark.png
실행: python assets/concepts/pixellab/dark_lightning/build_dark_shock.py
"""
from __future__ import annotations

import glob
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
IMAGES = os.path.join(ROOT, "assets", "images")
RAMPS = {
    "_dark": [(0.0, (14, 4, 24)), (0.35, (70, 22, 118)), (0.65, (160, 80, 245)), (1.0, (236, 210, 255))],  # 밝기 → 색
    "_plasma": [(0.0, (60, 10, 40)), (0.35, (200, 40, 140)), (0.65, (255, 110, 200)), (1.0, (255, 246, 250))],
}


def ramp(v: float, table: list) -> tuple[int, int, int]:
    for (a, ca), (b, cb) in zip(table, table[1:]):
        if v <= b:
            t = (v - a) / (b - a)
            return tuple(round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3))
    return table[-1][1]


def recolor(im: Image.Image, table: list) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = ramp((0.3 * r + 0.59 * g + 0.11 * b) / 255, table) + (a,)
    return im


def main() -> None:
    for folder in ("dummy", "golem", "spider"):
        for kind in ("rim", "charge"):
            for src in glob.glob(os.path.join(IMAGES, folder, f"*_{kind}.png")):
                for suffix, table in RAMPS.items():
                    dst = src[:-4] + suffix + ".png"
                    recolor(Image.open(src), table).save(dst)
                    print(os.path.relpath(dst, ROOT))


if __name__ == "__main__":
    main()
