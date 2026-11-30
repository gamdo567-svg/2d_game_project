"""녹슨 곡괭이꾼 가로 휘두르기 궤적 이펙트 (2026-11-30 사용자: 휘두르기에 임팩트가 없음, 대충 휙 휘두르는 느낌).

곡괭이가 허리 높이로 몸 앞(공격 칸 쪽)을 가로지르는 넓은 반달 궤적. 앞머리가 2장 만에 끝까지 그어지고(빠름),
꼬리부터 녹슨 빛으로 식으며 사라짐. 끝자락에서 불티가 튐. 프레임 가운데 = 곡괭이꾼 몸 가운데(허리).
- south: 몸 아래쪽(보는 사람 쪽) 반 타원, 화면 왼쪽 → 오른쪽 (정면 그림의 휘두르는 방향)
- north: 몸 위쪽(먼 쪽) 반 타원, 화면 오른쪽 → 왼쪽 (몸 뒤에 그림)
- east: 몸 앞 칸 줄을 위에서 아래로 훑는 세로 반달 (공격 칸 앞 1칸 × 세로 3칸과 맞춤)
출력: assets/images/miner/sweep_arc_<south|east|north|west>.png (west = east 를 뒤집음) (SIZE × SIZE × FRAMES, 가로 한 줄)
실행: python assets/concepts/miner/build_miner_vfx.py
"""
import math
import os
import random

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'miner'))
SIZE, FRAMES = 160, 8
CORE = (255, 255, 255)
HOT = (255, 236, 196)
RUST = (226, 140, 72)
DARK = (58, 32, 24)  # 바깥 테두리: 따뜻한 돌바닥 위에서도 궤적이 또렷하게
# 방향마다: 타원 가운데(이미지 안, y 아래로), 반지름 a(가로)·b(세로), 앞머리가 지나가는 각(도, 수학 각: 0 = 오른쪽, 90 = 위)
ARCS = {
    'south': {'c': (80, 84), 'a': 58, 'b': 26, 'from': 200, 'to': 340},
    'north': {'c': (80, 76), 'a': 58, 'b': 24, 'from': -20, 'to': -160},  # 위쪽 반: 오른쪽 → 왼쪽 (y 를 뒤집어 그림)
    # 측면 (같은 날 사용자: 측면 베기 이펙트와 공격 경로가 다름): 공격 칸은 몸 앞 1칸 × 위·가운데·아래 3칸이라
    # 앞 칸 줄을 위(먼 쪽)에서 아래(가까운 쪽)로 훑는 세로 반달 (프레임 1px = 칸 1/32, 앞 칸 가운데 = +48px)
    'east': {'c': (104, 82), 'a': 26, 'b': 46, 'from': 110, 'to': -100},
}


def lerp(c1, c2, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def arc_frame(spec: dict, f: int, view: str, rng: random.Random) -> Image.Image:
    img = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
    px = img.load()
    cx, cy = spec['c']
    a, b = spec['a'], spec['b']
    a0, a1 = math.radians(spec['from']), math.radians(spec['to'])
    head = min(1.0, (f + 1) / 2.0)  # 앞머리: 2장 만에 끝까지
    tail = max(0.0, (f - 1) / (FRAMES - 3))  # 꼬리: 그 뒤 따라와 사라짐
    fade = 1.0 if f < 3 else max(0.0, 1.0 - (f - 2) / (FRAMES - 2))
    flip_y = -1 if view == 'north' else 1
    steps = 240
    for i in range(steps + 1):
        u = i / steps  # 0 시작 → 1 끝 (궤적 위 자리)
        if not tail <= u <= head:
            continue
        k = (u - tail) / max(1e-6, head - tail)  # 0 꼬리 → 1 앞머리
        ang = a0 + (a1 - a0) * u
        thick = (3 + 15 * k ** 1.2) * (0.55 + 0.45 * fade)
        for s in range(-int(thick), int(thick) + 1):
            r = s / max(1.0, thick)  # -1 바깥 ~ 1 안쪽
            rx, ry = a + s * 0.8, b + s * 0.55
            x = cx + rx * math.cos(ang)
            y = cy - flip_y * ry * math.sin(ang)
            xi, yi = round(x), round(y)
            if not (0 <= xi < SIZE and 0 <= yi < SIZE):
                continue
            edge = abs(r)
            if edge > 0.82:
                col = DARK
            elif edge < 0.35 and k > 0.35:
                col = lerp(HOT, CORE, k)
            else:
                col = lerp(RUST, HOT, k)
            alpha = (0.45 + 0.55 * k) * fade * (0.75 if edge > 0.82 else 1.0)
            old = px[xi, yi]
            if alpha * 255 > old[3]:
                px[xi, yi] = col + (round(255 * alpha),)
    # 끝자락 불티 (곡괭이 끝이 공격 칸을 지나간 자리)
    if 1 <= f <= 5:
        end = a0 + (a1 - a0) * head
        ex, ey = cx + a * math.cos(end), cy - flip_y * b * math.sin(end)
        for _ in range(10 - f):
            d = rng.uniform(4, 10 + 6 * f)
            t = rng.uniform(0, 2 * math.pi)
            x, y = round(ex + math.cos(t) * d), round(ey + math.sin(t) * d * 0.6)
            if 0 <= x < SIZE - 1 and 0 <= y < SIZE - 1:
                col = HOT if rng.random() < 0.5 else RUST
                px[x, y] = col + (round(255 * fade),)
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for view, spec in ARCS.items():
        rng = random.Random(7)
        sheet = Image.new('RGBA', (SIZE * FRAMES, SIZE), (0, 0, 0, 0))
        for f in range(FRAMES):
            sheet.alpha_composite(arc_frame(spec, f, view, rng), (SIZE * f, 0))
        sheet.save(os.path.join(OUT, f'sweep_arc_{view}.png'))
        if view == 'east':  # 왼쪽은 장마다 좌우로 뒤집음
            west = Image.new('RGBA', sheet.size, (0, 0, 0, 0))
            for f in range(FRAMES):
                west.alpha_composite(sheet.crop((SIZE * f, 0, SIZE * (f + 1), SIZE)).transpose(Image.FLIP_LEFT_RIGHT),
                                     (SIZE * f, 0))
            west.save(os.path.join(OUT, 'sweep_arc_west.png'))
        print('sweep arc', view)


if __name__ == '__main__':
    main()
