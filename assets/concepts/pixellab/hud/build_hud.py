"""HUD 그림 (2026-12-01 사용자: HP 바 UI 를 우리 게임 스타일에 맞게).

PixelLab create_ui_asset 으로 만든 틀(hud_frame_full.png, 528×224: 낡은 쇠·어두운 돌, 리벳, 바랜 청동 테두리 —
둥근 초상 자리 하나와 가로 칸 두 개)을 조각으로 잘라 화면에 맞게 0.6 배로 줄인다 (LANCZOS: 리벳·청동 테가 남음,
3 분의 1 로 픽셀 맞춰 줄이면 뭉개져서 뺌). 초상 자리에는 주인공 정면 서기 그림 머리·어깨를 2 배로 키워 둥글게 오려 넣는다.

방 이름 판(stage_banner)은 PixelLab 판 시트(../stage_banner/banner_sheet.png)에서 잘라 0.8 배.
출력: assets/images/hud/{portrait,hp,gauge,stage_banner}.png + hud.json (조각마다 크기와 안쪽 칸 — 막대를 채울 자리, 화면 픽셀, 왼쪽 위 기준)
실행: python assets/concepts/pixellab/hud/build_hud.py
"""
from __future__ import annotations

import json
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "images", "hud")
SCALE = 0.6
# 조각: 틀에서 자를 자리 (x, y, w, h) 와 안쪽 칸 (조각 안에서 왼쪽, 위, 오른쪽, 아래 — 끝 포함), 원본 픽셀
PIECES = {
    "portrait": ((10, 33, 150, 157), (33, 32, 126, 127)),
    "hp": ((162, 69, 347, 52), (16, 12, 330, 37)),
    "gauge": ((162, 127, 306, 29), (12, 12, 294, 19)),
}
# 방 이름 판 (2026-12-01 사용자: 스테이지 알리는 UI 도 게임에 맞게): PixelLab 판 여러 개 중 청동 뾰족 끝이 달린 큰 판
BANNER_SHEET = os.path.join(HERE, "..", "stage_banner", "banner_sheet.png")
BANNER_BOX = (171, 30, 331, 82)  # (x, y, w, h)
BANNER_INNER = (27, 13, 302, 67)
BANNER_SCALE = 0.8
FACE_CROP = (0, 0, 32, 34)  # 정면 서기 첫 장(32×48)에서 머리·어깨·가슴
FACE_ZOOM = 2


def _portrait(piece: Image.Image, inner) -> Image.Image:
    """초상 자리 안쪽 원에 주인공 머리를 넣는다 (가장 가까운 픽셀로 키움)."""
    l, t, r, b = (round(v * SCALE) for v in inner)
    size = (r - l + 1, b - t + 1)
    idle = Image.open(os.path.join(ROOT, "assets", "images", "player", "idle", "front.png")).convert("RGBA")
    face = idle.crop(FACE_CROP)
    face = face.resize((face.width * FACE_ZOOM, face.height * FACE_ZOOM), Image.NEAREST)
    disc = Image.new("RGBA", size, (0, 0, 0, 0))
    disc.paste(face, ((size[0] - face.width) // 2, size[1] - face.height + 10), face)
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).ellipse((1, 1, size[0] - 2, size[1] - 2), fill=255)
    clipped = Image.new("RGBA", size, (0, 0, 0, 0))
    clipped.paste(disc, (0, 0), Image.composite(disc.split()[3], mask, mask))
    piece.alpha_composite(clipped, (l, t))
    return piece


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    frame = Image.open(os.path.join(HERE, "hud_frame_full.png")).convert("RGBA")
    meta = {}
    for name, ((x, y, w, h), inner) in PIECES.items():
        piece = frame.crop((x, y, x + w, y + h)).resize((round(w * SCALE), round(h * SCALE)), Image.LANCZOS)
        if name == "portrait":
            piece = _portrait(piece, inner)
        piece.save(os.path.join(OUT, f"{name}.png"))
        l, t, r, b = inner
        meta[name] = {"size": list(piece.size),
                      "inner": [round(l * SCALE) + 1, round(t * SCALE) + 1, round(r * SCALE) - 1, round(b * SCALE) - 1]}
    x, y, w, h = BANNER_BOX
    banner = Image.open(BANNER_SHEET).convert("RGBA").crop((x, y, x + w, y + h))
    banner = banner.resize((round(w * BANNER_SCALE), round(h * BANNER_SCALE)), Image.LANCZOS)
    banner.save(os.path.join(OUT, "stage_banner.png"))
    meta["stage_banner"] = {"size": list(banner.size), "inner": [round(v * BANNER_SCALE) for v in BANNER_INNER]}
    with open(os.path.join(OUT, "hud.json"), "w", encoding="utf-8") as fp:
        json.dump(meta, fp, indent=2)
    print(meta)


if __name__ == "__main__":
    main()
