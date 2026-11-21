"""무너진 방패병 내려찍기 충격파 고리 그림 (2026-11-21).

바닥을 따라 퍼지는 원형 고리. 반지름 0.5칸부터 0.25칸마다 한 장 (config.SENTINEL_RING), 원본 픽셀(칸 32).
- 고리 앞머리: 1픽셀 흰 줄 + 바깥으로 2픽셀 하늘색 (판정 줄 = 점프할 때가 읽히게 또렷하게)
- 안쪽: 지나온 자리에 옅은 하늘색 번짐이 안으로 갈수록 사라짐, 바닥 먼지 알갱이가 고리를 따라 튐
- 픽셀풍이라 투명도는 몇 단계로만 끊음
출력: assets/images/sentinel/ring/ring_00.png ~ ring_22.png
실행: python assets/concepts/sentinel/build_shockwave.py
"""
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'sentinel', 'ring'))
TILE = 32
R0, STEP, FRAMES = 0.5, 0.25, 23
WHITE = (236, 250, 255)
CYAN = (120, 215, 255)
DEEP = (60, 140, 200)
DUST = (190, 176, 150)


def frame(k: int) -> Image.Image:
    r = (R0 + k * STEP) * TILE
    size = int(math.ceil(r)) * 2 + 12
    c = size / 2
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    px = im.load()
    rng = random.Random(k)
    for y in range(size):
        for x in range(size):
            d = math.hypot(x + 0.5 - c, y + 0.5 - c)
            off = d - r  # 0 = 고리 줄, 음수 = 안쪽(지나온 자리)
            if -0.5 <= off < 0.7:
                px[x, y] = WHITE + (255,)
            elif 0.7 <= off < 2.4:
                px[x, y] = CYAN + (230,)
            elif 2.4 <= off < 3.2:
                px[x, y] = DEEP + (150,)
            elif -4.0 <= off < -0.5:
                px[x, y] = CYAN + (110,)
            elif -9.0 <= off < -4.0:
                px[x, y] = CYAN + (55,)
    # 먼지 알갱이: 고리 바로 바깥·안쪽에 튐
    n = int(2 * math.pi * r / 5)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        d = r + rng.uniform(-6, 4)
        x, y = int(c + math.cos(a) * d), int(c + math.sin(a) * d)
        if 0 <= x < size - 1 and 0 <= y < size - 1:
            for dx, dy in ((0, 0), (1, 0)) if rng.random() < 0.4 else ((0, 0),):
                px[x + dx, y + dy] = DUST + (220,)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    for k in range(FRAMES):
        frame(k).save(os.path.join(OUT, f'ring_{k:02d}.png'))
    print('rings ->', OUT)


if __name__ == '__main__':
    main()
