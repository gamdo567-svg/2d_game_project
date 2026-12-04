"""회복 포션 그림 (2026-12-04 사용자 요청: 회복 포션 +10 즉시 / +50 천천히).

- 인벤토리 아이콘: PixelLab create_image_pixflux (같은 시드 777) 40×80 — potion_small (붉은 작은 병), potion_large (둥근 초록 재생 포션),
  potion_barrier (같은 날 사용자: 방벽 포션 — 옅은 하늘빛이 일렁이는 수정 병).
  그대로 assets/images/items/<포션>.png 로 (가방 1×2 칸에 그림).
- 마시는 동안 손에 든 병: 몸 그림(32×48)에 맞는 아주 작은 병이라 아이콘을 줄이면 뭉개져, 같은 색으로 도트를 직접 찍음
  (<포션>_hand.png, 목이 위, game/config.py POTION_HAND_SIZE).
실행: python assets/concepts/pixellab/potions/build_potions.py
"""
from __future__ import annotations

import os
import shutil

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "images", "items")
O = (22, 15, 20)
COLORS = {
    "c": (150, 104, 62), "C": (190, 140, 86),  # 코르크
    "g": (200, 220, 230), "G": (240, 248, 252),  # 유리
    "r": (150, 24, 40), "R": (214, 40, 56), "P": (255, 120, 130),  # 붉은 약
    "e": (30, 110, 50), "E": (60, 170, 80), "L": (150, 240, 150),  # 초록 약
    "b": (60, 150, 200), "B": (130, 220, 245), "W": (230, 252, 255), "s": (170, 180, 195),  # 방벽 약·은 마개
}
HAND = {
    "potion_small": [  # 5×9
        ".OOO.",
        ".OCO.",
        "..O..",
        ".OgO.",
        "OGRRO",
        "ORPRO",
        "ORRRO",
        "OrrrO",
        ".OOO.",
    ],
    "potion_barrier": [  # 5×10 (수정 병, 은 마개)
        ".OOO.",
        ".OsO.",
        "..O..",
        ".OgO.",
        "OBWBO",
        "OBBWO",
        "OBBBO",
        "ObBbO",
        ".ObO.",
        "..O..",
    ],
    "potion_large": [  # 7×10
        "..OOO..",
        "..OCO..",
        "...O...",
        "..OgO..",
        ".OEEEO.",
        "OELEEEO",
        "OEEEEEO",
        "OEEEEeO",
        ".OeeeO.",
        "..OOO..",
    ],
}


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for kind, rows in HAND.items():
        shutil.copy(os.path.join(HERE, f"{kind}.png"), os.path.join(OUT, f"{kind}.png"))
        im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch != ".":
                    im.putpixel((x, y), (O if ch == "O" else COLORS[ch]) + (255,))
        im.save(os.path.join(OUT, f"{kind}_hand.png"))
        print(kind, im.size)


if __name__ == "__main__":
    main()
