"""무너진 방패병 이펙트 (2026-11-21 사용자: 찌르기·돌진·내려찍기에 임팩트가 없음).

- thrust_flash_{east,north,west,south}.png (48×48 × 6, 찌른 방향으로 돌린 판): 창끝에서 터지는 흰 섬광 → 앞으로 뻗는 빛줄기·불티가 흩어지며 식음.
- dust_puff.png (32×32 × 6): 돌진 발밑 먼지 뭉치 (일어났다 퍼지며 옅어짐).
픽셀풍이라 색은 몇 단계로만, 투명도도 단계로 끊는다.
실행: python assets/concepts/sentinel/build_sentinel_vfx.py
"""
import math
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'sentinel'))
WHITE = (255, 255, 255, 255)
HOT = (255, 236, 170, 255)
WARM = (255, 180, 90, 230)
DIM = (190, 120, 70, 160)
DUSTS = ((196, 182, 156), (160, 146, 122), (120, 108, 92))


def thrust_flash() -> Image.Image:
    n, size = 6, 48
    sheet = Image.new('RGBA', (size * n, size), (0, 0, 0, 0))
    rng = random.Random(3)
    sparks = [(rng.uniform(-0.6, 0.6), rng.uniform(5, 16)) for _ in range(9)]
    for f in range(n):
        im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = 14, 24  # 창끝 (프레임 왼쪽 가운데쯤, 오른쪽으로 뻗음)
        t = f / (n - 1)
        if f <= 1:  # 십자 섬광
            r = 6 + 4 * f
            d.line([(cx - r, cy), (cx + r + 6, cy)], fill=WHITE, width=3 - f)
            d.line([(cx, cy - r), (cx, cy + r)], fill=WHITE, width=1)
            d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=WHITE)
        if f <= 3:  # 앞으로 뻗는 빛줄기 (찌른 방향)
            length = 14 + 22 * t
            col = HOT if f < 2 else WARM
            d.line([(cx, cy), (cx + length, cy)], fill=col, width=2 if f < 2 else 1)
            d.line([(cx + 2, cy - 3), (cx + length * 0.6, cy - 5)], fill=col, width=1)
            d.line([(cx + 2, cy + 3), (cx + length * 0.6, cy + 5)], fill=col, width=1)
        for a, speed in sparks:  # 불티: 앞쪽 부채꼴로 흩어지며 식음
            dist = speed * (0.3 + t)
            x, y = cx + math.cos(a) * dist * 1.4, cy + math.sin(a) * dist
            col = HOT if t < 0.35 else WARM if t < 0.7 else DIM
            if t < 0.95:
                d.rectangle([x, y, x + (1 if t < 0.5 else 0), y], fill=col)
        sheet.paste(im, (size * f, 0))
    return sheet


def dust_puff() -> Image.Image:
    n, size = 6, 32
    sheet = Image.new('RGBA', (size * n, size), (0, 0, 0, 0))
    rng = random.Random(7)
    blobs = [(rng.uniform(-6, 6), rng.uniform(-2, 3), rng.uniform(2.5, 4.5)) for _ in range(6)]
    for f in range(n):
        im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        t = f / (n - 1)
        alpha = (220, 200, 170, 130, 90, 50)[f]
        for i, (bx, by, r) in enumerate(blobs):
            x = 16 + bx * (1 + t * 1.2)
            y = 24 - by - t * 8
            rr = r * (0.7 + t * 0.9)
            col = DUSTS[i % 3] + (alpha,)
            d.ellipse([x - rr, y - rr * 0.8, x + rr, y + rr * 0.8], fill=col)
        sheet.paste(im, (size * f, 0))
    return sheet


def main():
    os.makedirs(OUT, exist_ok=True)
    flash = thrust_flash()
    for view, angle in (('east', 0), ('north', 90), ('west', 180), ('south', 270)):  # 방향별로 돌린 판
        frames = [flash.crop((48 * i, 0, 48 * i + 48, 48)).rotate(angle) for i in range(6)]
        sheet = Image.new('RGBA', (48 * 6, 48), (0, 0, 0, 0))
        for i, fr in enumerate(frames):
            sheet.paste(fr, (48 * i, 0))
        sheet.save(os.path.join(OUT, f'thrust_flash_{view}.png'))
    dust_puff().save(os.path.join(OUT, 'dust_puff.png'))
    print('vfx ->', OUT)


if __name__ == '__main__':
    main()
