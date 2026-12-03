"""인벤토리 그림 (2026-12-03 사용자 요청: 기존 HP 디자인처럼 이 게임 디자인에 맞게).

PixelLab 으로 만든 원본 (이 폴더):
- window.png: create_ui_asset 큰 창 (낡은 쇠 틀·청동 모서리 판·어두운 돌 안쪽, 400×298)
- slots.png: create_ui_asset 조각 — 네모 가방 칸, 둥근 룬 홈(청동 테), 세로로 긴 무기 칸
- rune_fire.png / rune_lightning.png: create_image_pixflux 룬 돌판 (같은 시드)
- rune_dark.png: 전기 룬 돌판의 문양 자리만 inpaint 로 검은 소용돌이로 다시 그림 (새로 그리면 돌판 모양이 달라져서).
  테두리에 남은 푸른 빛은 여기서 회색으로 바꿈 (어둠은 검정·회색, 2026-11-20 사용자 결정).

창은 1.8 배(가장 가까운 픽셀), 칸 조각은 0.8 배(LANCZOS)로 맞춰 assets/images/inventory/ 에 둔다.
실행: python assets/concepts/pixellab/inventory/build_inventory.py
"""
from __future__ import annotations

import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "images", "inventory")
WINDOW_CROP = (22, 18, 378, 280)  # 창 틀이 있는 자리 (나머지는 투명)
WINDOW_SCALE = 1.8
PIECES = {"slot": (8, 8, 68, 68), "socket": (7, 142, 76, 76), "weapon_panel": (145, 7, 85, 235)}
PIECE_SCALE = 0.8
RUNE_SIZE = 40  # 칸 안에 그릴 룬 크기 (원본 48)


def _grey_out_blue(im: Image.Image) -> Image.Image:
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a and b > r + 25:
                v = (r + g + b) // 3
                px[x, y] = (v, v, v + 4, a)
    return im


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    window = Image.open(os.path.join(HERE, "window.png")).convert("RGBA").crop(WINDOW_CROP)
    window = window.resize((round(window.width * WINDOW_SCALE), round(window.height * WINDOW_SCALE)), Image.NEAREST)
    window.save(os.path.join(OUT, "window.png"))
    slots = Image.open(os.path.join(HERE, "slots.png")).convert("RGBA")
    for name, (x, y, w, h) in PIECES.items():
        piece = slots.crop((x, y, x + w, y + h))
        piece = piece.resize((round(w * PIECE_SCALE), round(h * PIECE_SCALE)), Image.LANCZOS)
        piece.save(os.path.join(OUT, f"{name}.png"))
    for element in ("fire", "lightning", "dark"):
        rune = Image.open(os.path.join(HERE, f"rune_{element}.png")).convert("RGBA")
        if element == "dark":
            rune = _grey_out_blue(rune)
        rune.resize((RUNE_SIZE, RUNE_SIZE), Image.LANCZOS).save(os.path.join(OUT, f"rune_{element}.png"))
    for name in sorted(os.listdir(OUT)):
        print(name, Image.open(os.path.join(OUT, name)).size)


if __name__ == "__main__":
    main()
