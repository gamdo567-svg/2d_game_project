"""인벤토리 그림 (2026-12-03 사용자 요청: 기존 HP 디자인처럼 이 게임 디자인에 맞게).

PixelLab 으로 만든 원본 (이 폴더):
- window.png: create_ui_asset 큰 창 (낡은 쇠 틀·청동 모서리 판·어두운 돌 안쪽, 400×298)
- slots.png: create_ui_asset 조각 — 네모 가방 칸, 둥근 룬 홈(청동 테), 세로로 긴 무기 칸
- rune_fire.png / rune_lightning.png: create_image_pixflux 룬 돌판 (같은 시드)
- rune_dark.png: 전기 룬 돌판의 문양 자리만 inpaint 로 검은 소용돌이로 다시 그림 (새로 그리면 돌판 모양이 달라져서).
  테두리에 남은 푸른 빛은 여기서 회색으로 바꿈 (어둠은 검정·회색, 2026-11-20 사용자 결정).
- rune_vitality.png / rune_might.png / rune_guard.png (2026-12-04 능력 룬): create_image_pixflux 같은 시드(4242)로 리벳 박힌
  쇠판에 새긴 하트·칼·방패 (마법 룬의 빛나는 돌판과 달리 빛이 없는 쇠판). 칼은 창끝처럼 보여 문양 자리만 inpaint
  (원본 rune_might_raw.png).

창은 1.8 배(가장 가까운 픽셀)로 키운 뒤 9 조각(모서리 그대로, 변·가운데는 이어 붙임)으로 INVENTORY_WINDOW_SIZE 에 맞추고
(2026-12-03 가방 10×6 으로 창이 넓어짐), 칸 조각은 LANCZOS 로 맞춰 assets/images/inventory/ 에 둔다.
룬은 가방용(2×2 칸, 72)과 룬 칸용(_small, 44) 두 크기. drop_ok / drop_bad 는 끄는 동안 놓을 자리 표시용 1 픽셀.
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
WINDOW_SIZE = (760, 500)  # game/config.py INVENTORY_WINDOW_SIZE
WINDOW_BORDER = 132  # 9 조각 모서리 크기 (키운 그림 기준, 청동 모서리 판이 다 들어가게)
TILE_SPAN = 90  # 변을 이어 붙일 원본 가운데 띠 너비
# 조각: (자리 x, y, w, h), 만들 크기
PIECES = {"slot": ((8, 8, 68, 68), (44, 44)), "socket": ((7, 142, 76, 76), (61, 61)),
          "weapon_panel": ((145, 7, 85, 235), (68, 188))}
RUNE_SIZES = {"": 72, "_small": 44}  # 가방 2×2 칸 / 룬 칸 (원본 48)
DROP_COLORS = {"drop_ok": (90, 220, 110, 255), "drop_bad": (230, 70, 60, 255)}


def _tile(src: Image.Image, size: tuple[int, int]) -> Image.Image:
    """src 를 이어 붙여 size 를 채운다 (늘리면 돌 무늬가 뭉개져서)."""
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    for y in range(0, size[1], src.height):
        for x in range(0, size[0], src.width):
            out.paste(src, (x, y))
    return out


def nine_slice(im: Image.Image, size: tuple[int, int], b: int) -> Image.Image:
    w, h = im.size
    tw, th = size
    out = Image.new("RGBA", size, (0, 0, 0, 0))
    mid_w, mid_h = tw - 2 * b, th - 2 * b
    # 변·가운데는 원본 가운데의 깨끗한 띠(TILE_SPAN)만 이어 붙인다 (모서리 판 끝이 섞이면 장식이 엉뚱한 데 생김)
    xs = [(0, b, 0, b), (w // 2 - TILE_SPAN // 2, w // 2 + TILE_SPAN // 2, b, mid_w), (w - b, w, tw - b, b)]
    ys = [(0, b, 0, b), (h // 2 - TILE_SPAN // 2, h // 2 + TILE_SPAN // 2, b, mid_h), (h - b, h, th - b, b)]
    for sx0, sx1, dx, dw in xs:
        for sy0, sy1, dy, dh in ys:
            out.paste(_tile(im.crop((sx0, sy0, sx1, sy1)), (dw, dh)), (dx, dy))
    return out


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
    nine_slice(window, WINDOW_SIZE, WINDOW_BORDER).save(os.path.join(OUT, "window.png"))
    slots = Image.open(os.path.join(HERE, "slots.png")).convert("RGBA")
    for name, ((x, y, w, h), size) in PIECES.items():
        slots.crop((x, y, x + w, y + h)).resize(size, Image.LANCZOS).save(os.path.join(OUT, f"{name}.png"))
    for element in ("fire", "lightning", "dark", "vitality", "might", "guard"):
        rune = Image.open(os.path.join(HERE, f"rune_{element}.png")).convert("RGBA")
        if element == "dark":
            rune = _grey_out_blue(rune)
        for suffix, size in RUNE_SIZES.items():
            rune.resize((size, size), Image.LANCZOS).save(os.path.join(OUT, f"rune_{element}{suffix}.png"))
    for name, color in DROP_COLORS.items():
        Image.new("RGBA", (1, 1), color).save(os.path.join(OUT, f"{name}.png"))
    for name in sorted(n for n in os.listdir(OUT) if n.endswith(".png")):
        print(name, Image.open(os.path.join(OUT, name)).size)


if __name__ == "__main__":
    main()
