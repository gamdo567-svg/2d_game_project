"""인벤토리 글자 그림과 가방 칸 판 (2026-12-04 사용자 요청: 타르코프처럼 칸이 붙게, 쓸데없는 글자는 빼고,
글자도 게임 컨셉에 맞게 그림으로).

- 글자: 맑은 고딕 굵게를 안티앨리어싱 없이(1 비트) 작게 찍은 뒤 가장 가까운 픽셀로 키워 도트 글자처럼 만들고,
  어두운 외곽선·그림자를 두름. 제목·칸 번호는 위가 밝은 금빛 그러데이션(HUD 청동 틀과 같은 계열),
  아이템 이름은 속성 색(검은 금빛), 설명은 양피지 색.
- 칸 판(bag_grid.png): 칸 사이 틈 없이 붙은 격자. 칸 안은 어두운 돌색, 1 픽셀 칸 줄, 둘레는 청동 테.
  칸 하나 = INVENTORY_LAYOUT 의 slot_pitch (줄 1 + 안 slot_size).
글자를 바꾸면(config 의 RUNE_DESCRIPTIONS·SWORD_TYPES) 이 스크립트를 다시 돌린다 (tests/test_inventory.py 가 파일이 있는지 봄).
출력: assets/images/inventory/text/*.png, assets/images/inventory/bag_grid.png
실행: python assets/concepts/pixellab/inventory/build_inventory_text.py
"""
from __future__ import annotations

import os
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
from game import config  # noqa: E402

OUT = os.path.join(ROOT, "assets", "images", "inventory")
TEXT_OUT = os.path.join(OUT, "text")
FONT = r"C:\Windows\Fonts\malgunbd.ttf"
OUTLINE = (24, 16, 14, 255)
SHADOW = (0, 0, 0, 150)
GOLD = ((255, 232, 160), (214, 160, 84), (150, 98, 48))  # 위 → 가운데 → 아래
PARCHMENT = (222, 210, 186)
SWORD_NAME = (236, 206, 150)
POTION_NAME = {"potion_small": (255, 120, 120), "potion_large": (130, 230, 140), "potion_barrier": (150, 225, 255)}


def _mask(text: str, size: int) -> Image.Image:
    """안티앨리어싱 없는 글자 모양 (L, 0/255)."""
    font = ImageFont.truetype(FONT, size)
    left, top, right, bottom = font.getbbox(text)
    im = Image.new("L", (right - left + 2, bottom - top + 2), 0)
    draw = ImageDraw.Draw(im)
    draw.fontmode = "1"
    draw.text((1 - left, 1 - top), text, font=font, fill=255)
    return im


def text_image(text: str, size: int, scale: int, fill) -> Image.Image:
    """fill: 색 하나, 또는 위·가운데·아래 세 색(그러데이션). 외곽선 1·그림자 1 (키운 픽셀 기준)."""
    mask = _mask(text, size)
    mask = mask.resize((mask.width * scale, mask.height * scale), Image.NEAREST)
    pad = scale + 2
    w, h = mask.width + pad * 2, mask.height + pad * 2 + scale
    glyph = Image.new("L", (w, h), 0)
    glyph.paste(mask, (pad, pad))
    color = Image.new("RGBA", (w, h))
    px = color.load()
    for y in range(h):
        if isinstance(fill[0], tuple):
            t = min(1.0, max(0.0, (y - pad) / max(1, mask.height - 1)))
            a, b = (fill[0], fill[1]) if t < 0.5 else (fill[1], fill[2])
            k = t * 2 if t < 0.5 else t * 2 - 1
            c = tuple(round(a[i] + (b[i] - a[i]) * k) for i in range(3))
        else:
            c = fill
        for x in range(w):
            px[x, y] = c + (255,)
    outline = glyph.filter(ImageFilter.MaxFilter(scale * 2 + 1))  # 키운 픽셀 한 칸 두께 외곽선
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (w, h), SHADOW), (0, scale), outline)  # 아래로 한 칸 그림자
    out.paste(Image.new("RGBA", (w, h), OUTLINE), (0, 0), outline)
    out.paste(color, (0, 0), glyph)
    return out.crop(out.getbbox())


def bag_grid() -> Image.Image:
    lay = config.INVENTORY_LAYOUT
    pitch, border = lay["slot_pitch"], lay["grid_border"]
    cols, rows = config.INVENTORY_BAG_COLS, config.INVENTORY_BAG_ROWS
    w, h = cols * pitch + 1 + border * 2, rows * pitch + 1 + border * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()
    bronze = [(30, 20, 14), (190, 138, 72), (128, 86, 44)]  # 바깥 → 안 (청동 테)
    for y in range(h):
        for x in range(w):
            edge = min(x, y, w - 1 - x, h - 1 - y)
            if edge < border:
                px[x, y] = bronze[min(edge, len(bronze) - 1)] + (255,)
                continue
            gx, gy = x - border, y - border
            if gx % pitch == 0 or gy % pitch == 0:
                px[x, y] = (78, 64, 50, 255)  # 칸 줄
                continue
            ix, iy = gx % pitch, gy % pitch  # 칸 안 (1 ~ pitch-1)
            if ix == 1 or iy == 1:
                px[x, y] = (18, 16, 20, 255)  # 안쪽 그늘 (위·왼쪽)
            elif ix == pitch - 1 or iy == pitch - 1:
                px[x, y] = (40, 37, 42, 255)  # 안쪽 빛 (아래·오른쪽)
            else:
                n = (x * 7 + y * 13 + (x * y) % 5) % 9  # 돌 얼룩 조금
                v = 28 + (1 if n < 2 else 0)
                px[x, y] = (v, v - 2, v + 2, 255)
    return im


def main() -> None:
    os.makedirs(TEXT_OUT, exist_ok=True)
    images = {"title": text_image("인벤토리", 13, 2, GOLD)}
    for magic, name in config.SWORD_ELEMENT_NAMES.items():  # 룬 칸 아래 E 로 입힐 마법 (2026-12-04)
        images[f"magic_{magic}"] = text_image(name, 11, 2, config.SWORD_ELEMENT_COLORS[magic])
    items = [(f"rune_{e}", f"{config.SWORD_ELEMENT_NAMES[e]}의 룬", config.SWORD_ELEMENT_COLORS[e],
              config.RUNE_DESCRIPTIONS[e]) for e in config.SWORD_ELEMENTS]
    items += [(f"rune_{k}", v["name"], config.STAT_RUNE_COLOR, config.RUNE_DESCRIPTIONS[k])  # 능력 룬 (2026-12-04)
              for k, v in config.STAT_RUNES.items()]
    items += [(f"sword_{k}", v["name"], SWORD_NAME, v["desc"]) for k, v in config.SWORD_TYPES.items()]
    items += [(k, v["name"], POTION_NAME[k], v["desc"]) for k, v in config.POTIONS.items()]  # 포션 (2026-12-04)
    # 상자 (2026-12-04): 열 수 있을 때 위에 뜨는 키, 아이템 이름 옆 개수, 가방이 가득 참
    images["key_g"] = text_image("G", 9, 2, GOLD)
    images["bag_full"] = text_image("가방이 가득 찼다", 11, 2, ((255, 200, 190), (240, 130, 120), (190, 80, 70)))
    for n in range(2, config.POTION_STACK + 1):
        images[f"loot_x{n}"] = text_image(f"x{n}", 9, 2, GOLD)
    for n in range(2, config.POTION_STACK + 1):  # 쌓인 포션 수
        images[f"count_{n}"] = text_image(str(n), 9, 2, ((255, 255, 255), (236, 230, 214), (190, 178, 160)))
    for key, name, color, lines in items:
        images[f"name_{key}"] = text_image(name, 11, 2, color)
        for k, line in enumerate(lines):
            images[f"desc_{key}_{k}"] = text_image(line, 12, 1, PARCHMENT)
    for name, im in images.items():
        im.save(os.path.join(TEXT_OUT, f"{name}.png"))
    bag_grid().save(os.path.join(OUT, "bag_grid.png"))
    print(len(images), "text images, bag_grid", bag_grid().size)


if __name__ == "__main__":
    main()
