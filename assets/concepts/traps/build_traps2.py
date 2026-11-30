"""함정 2차 그림 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

PixelLab map object (pixellab2/): slit.png 화살 구멍(벽), grate.png 불길 분출구 쇠창살(벽), boulder.png 바위(96, 3칸),
plate.png 압력판(바닥), tesla.png 전기 기둥(32×64). 이 스크립트가 함정 그림 폴더로 옮기고, 계산으로 만든다:
- arrow.png (24×7): 오른쪽을 향한 화살 (게임이 방향마다 돌림)
- plate_down.png: 눌린 압력판 (1 픽셀 내려앉고 어둡게)
- flame.png (32×48 × 8): 칸 하나를 덮는 불기둥 (바닥에서 솟아 일렁임, 반복 재생)
실행: python assets/concepts/traps/build_traps2.py
"""
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'pixellab2')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'traps'))
FLAME_W, FLAME_H, FLAME_FRAMES = 32, 48, 8
FLAME_COLORS = [(255, 250, 220), (255, 226, 120), (255, 170, 60), (232, 104, 36), (168, 52, 28), (96, 30, 24)]


def arrow() -> Image.Image:
    img = Image.new('RGBA', (24, 7), (0, 0, 0, 0))
    px = img.load()
    shaft, dark, tip, feather = (150, 108, 70, 255), (60, 40, 30, 255), (200, 200, 210, 255), (220, 210, 190, 255)
    for x in range(3, 19):
        px[x, 3] = shaft
        px[x, 4] = dark
    for k in range(4):  # 화살촉
        for y in range(3 - k + 0, 4 + k - 0):
            if 0 <= y < 7:
                px[22 - k, y] = tip if k < 3 else dark
    px[23, 3] = tip
    for x in range(0, 5):  # 깃
        px[x, 1 + (x % 2)] = feather
        px[x, 5 - (x % 2)] = feather
    return img


def flame_frame(f: int) -> Image.Image:
    """칸 하나 (32 폭) 위로 솟는 불기둥. 아래가 밝고 위로 갈수록 붉고 어두워지며 끝이 들쭉날쭉 일렁임."""
    rng = random.Random(100 + f)
    img = Image.new('RGBA', (FLAME_W, FLAME_H), (0, 0, 0, 0))
    px = img.load()
    t = f / FLAME_FRAMES * 2 * math.pi
    for y in range(FLAME_H):
        h = (FLAME_H - 1 - y) / (FLAME_H - 1)  # 0 바닥 → 1 꼭대기
        half = 13 * (1 - h) ** 0.6 + 1.5 * math.sin(t * 2 + y * 0.4)
        sway = 2.5 * math.sin(t + y * 0.18) * h
        for x in range(FLAME_W):
            dx = abs(x - 15.5 - sway)
            edge = half - dx
            if edge < 0:
                continue
            core = edge / max(1.0, half)  # 0 가장자리 → 1 가운데
            heat = (1 - h) * 0.65 + core * 0.45 + rng.uniform(-0.05, 0.05)
            idx = max(0, min(len(FLAME_COLORS) - 1, int((1 - heat) * len(FLAME_COLORS))))
            alpha = 255 if h < 0.75 else round(255 * max(0.0, (1 - h) / 0.25))
            if h > 0.55 and rng.random() < (h - 0.55) * 1.6:
                continue  # 끝은 떨어져 흩어짐
            px[x, y] = FLAME_COLORS[idx] + (alpha,)
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for name in ('slit', 'grate', 'boulder', 'plate', 'tesla'):
        Image.open(os.path.join(SRC, name + '.png')).convert('RGBA').save(os.path.join(OUT, name + '.png'))
    arrow().save(os.path.join(OUT, 'arrow.png'))
    plate = Image.open(os.path.join(SRC, 'plate.png')).convert('RGBA')
    down = Image.new('RGBA', plate.size, (0, 0, 0, 0))
    down.paste(plate, (0, 1), plate)
    px = down.load()
    for y in range(down.height):
        for x in range(down.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (r * 3 // 4, g * 3 // 4, b * 3 // 4, a)
    down.save(os.path.join(OUT, 'plate_down.png'))
    sheet = Image.new('RGBA', (FLAME_W * FLAME_FRAMES, FLAME_H), (0, 0, 0, 0))
    for f in range(FLAME_FRAMES):
        sheet.alpha_composite(flame_frame(f), (FLAME_W * f, 0))
    sheet.save(os.path.join(OUT, 'flame.png'))
    print('traps2 ->', OUT)


if __name__ == '__main__':
    main()
