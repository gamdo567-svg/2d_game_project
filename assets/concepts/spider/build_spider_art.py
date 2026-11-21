"""균열 거미 그림 만들기 (2026-11-21, 컨셉 시트 fissure_spider_concept_v1.png 를 보고 직접 그린 픽셀 그림).

다리는 게임이 계산해 그리므로(A안) 여기서는 다리 없는 몸통만 그린다:
- body_{south,north,east}.png : 갈라진 석판 같은 어두운 회색 등껍질 + (정면·측면) 머리·호박색 눈·상아색 입.
  서쪽은 east 를 좌우로 뒤집어 쓴다. 감전용 실루엣 body_*_black / body_*_white, 맞을 때 깜빡임도 white.
- web_patch.png (4×4 칸 = 128×128) : 넓은 거미줄. web_line.png (가로 한 칸 32×32) : 일자 거미줄이 남은 줄.
- web_net.png : 던지는 작은 그물망 (일자·넓은 거미줄 둘 다).
- crumble.png : 죽은 몸이 부서지는 이펙트 (12장). 굴러 뒤집히는 그림은 build_spider_roll.py. snare.png : 주인공을 감은 거미줄.
- claw_slash_{r,l}.png : 앞발 내려꽂기 이펙트 (7장). web_spit.png : 거미줄을 뱉는 순간 (6장).
출력: assets/images/spider/
실행: python assets/concepts/spider/build_spider_art.py
"""
import math
import os
import random

from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'images', 'spider')

OUTLINE = (16, 14, 18, 255)
CRACK = (26, 24, 30, 255)
# 등껍질 돌판 (어두움 → 밝음). 컨셉: 어둡고 차가운 회색 석판, 판마다 밝기가 조금씩 다름
STONE = [(46, 45, 52, 255), (58, 57, 65, 255), (70, 69, 78, 255), (84, 83, 93, 255), (99, 98, 109, 255),
         (116, 115, 127, 255)]
BELLY = [(30, 27, 33, 255), (42, 36, 44, 255)]  # 등껍질 밑 그늘진 배
HEAD = [(26, 24, 30, 255), (38, 35, 43, 255), (52, 49, 59, 255), (66, 63, 74, 255)]
EYE = [(150, 84, 34, 255), (226, 150, 58, 255), (255, 214, 140, 255)]  # 어두움 · 호박색 · 반짝임
MOUTH = [(170, 140, 128, 255), (214, 184, 168, 255), (236, 214, 198, 255)]  # 상아색 입
PALP = [(40, 38, 46, 255), (70, 68, 78, 255)]  # 입 옆 더듬이다리
WEB = (236, 226, 204)
JOINT = [(70, 50, 58, 255), (98, 70, 78, 255)]  # 등껍질 가장자리 밑으로 보이는 자갈색 다리 뿌리


def ellipse(cx, cy, rx, ry):
    return {(x, y) for x in range(int(cx - rx) - 1, int(cx + rx) + 2) for y in range(int(cy - ry) - 1, int(cy + ry) + 2)
            if ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1.0}


def plate_seeds(cx, cy, rx, ry, seed, front=False):
    """컨셉처럼 큰 돌판 몇 장: 가운데 한 장 + 둘레 한 겹 + 가장자리 한 겹. 판마다 밝기 차이."""
    rng = random.Random(seed)
    seeds = [(cx + rng.uniform(-2, 2), cy - ry * 0.18, 0.35)]
    for k in range(5):
        a = k * 2 * math.pi / 5 + 0.3 + rng.uniform(-0.15, 0.15)
        seeds.append((cx + math.cos(a) * rx * 0.6, cy + math.sin(a) * ry * 0.62, rng.uniform(-0.45, 0.35)))
    for k in range(7):
        a = k * 2 * math.pi / 7 + rng.uniform(-0.1, 0.1)
        seeds.append((cx + math.cos(a) * rx * 1.08, cy + math.sin(a) * ry * 1.1, rng.uniform(-0.7, 0.0)))
    return seeds


def carapace(img, cx, cy, rx, ry, seed, light=(-0.55, -0.85)):
    """석판 등껍질: 큰 보로노이 판 + 판 사이 굵은 금(2 픽셀) + 판마다 위·왼쪽 밝은 턱, 아래·오른쪽 그늘 + 둥근 지붕 명암."""
    mask = ellipse(cx, cy, rx, ry)
    seeds = plate_seeds(cx, cy, rx, ry, seed)
    cell = {}
    for x, y in mask:
        cell[(x, y)] = min(range(len(seeds)), key=lambda k: (x - seeds[k][0]) ** 2 + ((y - seeds[k][1]) * 1.25) ** 2)
    px = img.load()
    for x, y in mask:
        k = cell[(x, y)]
        nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        dome = -(nx * light[0] + ny * light[1]) * 1.4 - (nx * nx + ny * ny) * 1.3 + 2.7 + seeds[k][2] * 1.6
        level = max(0, min(len(STONE) - 1, int(round(dome))))
        border = any(cell.get(q, k) != k for q in ((x + 1, y), (x, y + 1), (x + 1, y + 1)))
        if border:
            px[x, y] = CRACK
            continue
        up = cell.get((x, y - 1), k) != k or cell.get((x - 1, y), k) != k or cell.get((x, y - 2), k) != k
        down = cell.get((x, y + 2), k) != k or cell.get((x + 2, y), k) != k
        if up:
            level = min(len(STONE) - 1, level + 1)  # 판 위쪽 턱이 빛을 받음
        elif down:
            level = max(0, level - 1)  # 판 아래쪽은 그늘
        px[x, y] = STONE[level]
    rng = random.Random(seed + 1)
    for _ in range(5):  # 가는 잔금 (균열)
        x, y = rng.choice(sorted(mask))
        for _ in range(rng.randint(3, 6)):
            if (x, y) in mask:
                px[x, y] = CRACK
            x += rng.choice((-1, 0, 1))
            y += rng.choice((0, 1, 1))
    return mask


def belly(img, cx, cy, rx, ry):
    """등껍질 밑으로 보이는 어두운 배와 자갈색 다리 뿌리."""
    px = img.load()
    for x, y in ellipse(cx, cy, rx, ry):
        px[x, y] = BELLY[1] if y < cy else BELLY[0]


def joints(img, spots, r=3):
    px = img.load()
    for jx, jy in spots:
        for x, y in ellipse(jx, jy, r, r * 0.8):
            if 0 <= x < img.width and 0 <= y < img.height:
                px[x, y] = JOINT[1] if y < jy else JOINT[0]


def head(img, cx, cy, rx, ry, eyes, small_eyes, mouth, palps):
    """둥근 검은 머리 (왼쪽 위 빛), 큰 호박색 눈 (3×3, 반짝임), 작은 옆눈, 상아색 입, 입 옆 더듬이다리."""
    px = img.load()
    for x, y in ellipse(cx, cy, rx, ry):
        nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
        light = -(nx * -0.5 + ny * -0.85)
        level = 3 if light < -0.55 and nx * nx + ny * ny > 0.3 else 2 if light < -0.15 else 1 if nx * nx + ny * ny < 0.8 else 0
        px[x, y] = HEAD[level]
    for x0, y0, w, h in palps:
        for x in range(x0, x0 + w):
            for y in range(y0, y0 + h):
                px[x, y] = PALP[1] if x == x0 else PALP[0]
    for ex, ey in eyes:  # 큰 눈 3×3
        for dx in range(3):
            for dy in range(3):
                px[ex + dx, ey + dy] = EYE[1]
        px[ex + 2, ey + 2] = EYE[0]
        px[ex + 1, ey + 2] = EYE[0]
        px[ex, ey] = EYE[2]
    for ex, ey in small_eyes:
        px[ex, ey] = EYE[1]
        px[ex + 1, ey] = EYE[0]
    mx, my, mw, mh = mouth  # 상아색 입 (둥근 덩어리)
    for x, y in ellipse(mx, my, mw / 2, mh / 2):
        ny = (y + 0.5 - my) / (mh / 2)
        px[x, y] = MOUTH[2] if ny < -0.3 else MOUTH[1] if ny < 0.45 else MOUTH[0]


def outline(img):
    px = img.load()
    w, h = img.size
    solid = {(x, y) for x in range(w) for y in range(h) if px[x, y][3]}
    for x in range(w):
        for y in range(h):
            if (x, y) not in solid and any(q in solid for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))):
                px[x, y] = OUTLINE


def body_south():
    """정면 (보는 사람 쪽을 봄): 큰 돌판 지붕 + 그 아래 둥근 머리, 눈·입이 보임."""
    img = Image.new('RGBA', (84, 70), (0, 0, 0, 0))
    belly(img, 42, 40, 27, 11)
    joints(img, [(16, 38), (68, 38), (22, 44), (62, 44)])
    carapace(img, 42, 25, 33, 23, seed=3)
    head(img, 42, 50, 15, 12,
         eyes=[(34, 44), (47, 44)], small_eyes=[(29, 42), (54, 42)],
         mouth=(42.5, 56, 9, 7), palps=[(31, 53, 4, 6), (50, 53, 4, 6)])
    outline(img)
    return img


def body_north():
    """후면: 등껍질만 (머리는 가려짐), 아래로 어두운 배 테두리."""
    img = Image.new('RGBA', (84, 70), (0, 0, 0, 0))
    belly(img, 42, 46, 28, 10)
    joints(img, [(15, 40), (69, 40), (20, 47), (64, 47)])
    carapace(img, 42, 30, 34, 26, seed=7)
    outline(img)
    return img


def body_east():
    """측면 (오른쪽을 봄): 길쭉한 돌판 지붕, 오른쪽 아래로 머리·눈·입·더듬이다리."""
    img = Image.new('RGBA', (90, 64), (0, 0, 0, 0))
    belly(img, 40, 38, 28, 10)
    joints(img, [(22, 42), (36, 45), (52, 44)])
    carapace(img, 38, 25, 34, 21, seed=5)
    head(img, 70, 40, 13, 12,
         eyes=[(73, 34)], small_eyes=[(69, 33), (78, 36)],
         mouth=(80, 45, 6, 7), palps=[(74, 46, 4, 7)])
    outline(img)
    return img


def crumble(frames=12, size=112, seed=21):
    """죽은 거미가 부서지는 이펙트: 등껍질 돌판 조각이 튀어 오르며 흩어져 떨어지고, 먼지 구름이 피었다 가라앉음."""
    rng = random.Random(seed)
    sheet = Image.new('RGBA', (size * frames, size), (0, 0, 0, 0))
    chunks = [(rng.uniform(-1, 1) * 38, rng.uniform(14, 50), rng.uniform(3.5, 7.5), rng.choice(STONE[1:5]))
              for _ in range(16)]
    puffs = [(rng.uniform(-30, 30), rng.uniform(-8, 10), rng.uniform(6, 12)) for _ in range(9)]
    for f in range(frames):
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        px = img.load()
        t = f / (frames - 1)

        def put(x, y, c):
            x, y = int(round(x)), int(round(y))
            if 0 <= x < size and 0 <= y < size and px[x, y][3] <= c[3]:
                px[x, y] = c
        for ox, oy, r in puffs:  # 먼지 구름 (먼저, 조각 뒤)
            rr = r * (0.6 + 1.2 * t)
            alpha = int(200 * (1 - t) * min(1.0, t * 4 + 0.3))
            for x, y in ellipse(size / 2 + ox * (0.6 + t), size * 0.72 + oy - 10 * t, rr, rr * 0.7):
                put(x, y, (132, 124, 116, alpha))
        for vx, vy, r, col in chunks:  # 돌판 조각: 튀어 올랐다 떨어짐
            x = size / 2 + vx * (0.4 + t)
            y = size * 0.62 - vy * t + 70 * t * t
            a = int(255 * (1 - max(0.0, t - 0.6) / 0.4))
            for dx in range(int(r) + 1):
                for dy in range(int(r * 0.8) + 1):
                    put(x + dx, y + dy, (*col[:3], a))
            put(x, y, (*STONE[5][:3], a))
            put(x + r, y + r * 0.8, (*OUTLINE[:3], a))
        sheet.alpha_composite(img, (f * size, 0))
    return sheet


def silhouette(img, colour):
    out = img.copy()
    px = out.load()
    for x in range(out.width):
        for y in range(out.height):
            if px[x, y][3]:
                px[x, y] = colour
    return out


def web_patch(size=128, seed=11):
    """넓은 거미줄: 가운데에서 뻗는 살 + 여러 겹 고리, 군데군데 끊김. 반쯤 비치는 상아색."""
    rng = random.Random(seed)
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    px = img.load()
    c = size / 2

    def dot(x, y, a):
        x, y = int(x), int(y)
        if 0 <= x < size and 0 <= y < size and px[x, y][3] < a:
            px[x, y] = (*WEB, a)

    spokes = [k * 2 * math.pi / 12 + rng.uniform(-0.12, 0.12) for k in range(12)]
    for a in spokes:
        for r in range(2, int(c) - 1):
            dot(c + math.cos(a) * r, c + math.sin(a) * r, 200)
    for ring in range(1, 8):
        r0 = ring * c / 8.2
        for k in range(12):
            a0, a1 = spokes[k], spokes[(k + 1) % 12] + (2 * math.pi if k == 11 else 0)
            if rng.random() < 0.12:
                continue  # 끊긴 줄
            p0 = (c + math.cos(a0) * r0, c + math.sin(a0) * r0)
            p1 = (c + math.cos(a1) * r0 * 0.97, c + math.sin(a1) * r0 * 0.97)
            n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1]))) + 1
            sag = rng.uniform(1.0, 2.5)
            for i in range(n + 1):
                t = i / n
                x = p0[0] + (p1[0] - p0[0]) * t
                y = p0[1] + (p1[1] - p0[1]) * t
                inward = math.sin(math.pi * t) * sag
                dx, dy = c - x, c - y
                d = math.hypot(dx, dy) or 1
                dot(x + dx / d * inward, y + dy / d * inward, 160)
    return img


def web_line():
    """일자 거미줄이 남은 자리 (가로 한 칸, 2026-11-21 사용자: 크리스마스 트리 같음 → 실처럼).
    팽팽한 가는 실 두 가닥 (한 가닥은 살짝 처짐), 반쯤 비침. 칸끼리 이어 붙어 한 줄로 보인다."""
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    px = img.load()
    for x in range(32):
        px[x, 16] = (*WEB, 190)  # 팽팽한 실
        sag = int(round(1.0 + math.sin(x / 32 * math.pi) * 1.2))
        if x % 9 != 4:  # 군데군데 끊겨 보이는 둘째 가닥
            px[x, 16 + sag] = (*WEB, 105)
    for x, y in ((10, 15), (11, 17), (24, 15), (23, 17)):  # 실이 엉긴 작은 매듭
        px[x, y] = (*WEB, 120)
    return img


def web_net(size=36):
    """던지는 작은 그물망 (2026-11-21 사용자: 그물망처럼 작게 발사): 살 8개 + 고리 3겹, 가장자리에 실 뭉치 추 4개."""
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    px = img.load()
    c = (size - 1) / 2

    def put(x, y, a):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < size and 0 <= y < size and px[x, y][3] < a:
            px[x, y] = (*WEB, a)
    spokes = [k * math.pi / 4 + 0.2 for k in range(8)]
    for a in spokes:
        for r in range(1, int(c)):
            put(c + math.cos(a) * r, c + math.sin(a) * r, 230)
    for ring, alpha in ((4.5, 240), (9.0, 220), (14.0, 200)):
        for k in range(8):
            a0, a1 = spokes[k], spokes[(k + 1) % 8] + (2 * math.pi if k == 7 else 0)
            for i in range(13):
                t = i / 12
                a = a0 + (a1 - a0) * t
                r = ring - math.sin(math.pi * t) * ring * 0.12  # 살 사이로 살짝 처짐
                put(c + math.cos(a) * r, c + math.sin(a) * r, alpha)
    for k in (0, 2, 4, 6):  # 가장자리 추 (실 뭉치)
        x, y = c + math.cos(spokes[k]) * (c - 1), c + math.sin(spokes[k]) * (c - 1)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                put(x + dx, y + dy, 255)
    for x, y in ellipse(c + 0.5, c + 0.5, 2, 2):
        px[x, y] = (255, 250, 240, 255)
    return img


def claw_slash(frames=7, size=80, seed=9):
    """앞발 내려꽂기 이펙트 (가로로 이어 붙인 시트): 위 오른쪽에서 아래 왼쪽으로 긋는 할퀸 자국 세 줄이
    번쩍 그어졌다(흰 심 + 상아색 테두리) 회색으로 식으며 가늘어지고, 내려꽂힌 자리에서 돌 부스러기·먼지가 튄다."""
    rng = random.Random(seed)
    sheet = Image.new('RGBA', (size * frames, size), (0, 0, 0, 0))
    chips = [(rng.uniform(-1, 1) * 30, rng.uniform(25, 60), rng.uniform(1, 2.5)) for _ in range(9)]
    puffs = [(rng.uniform(-18, 18), rng.uniform(-2, 6), rng.uniform(3, 6)) for _ in range(5)]
    for f in range(frames):
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        px = img.load()

        def put(x, y, c):
            x, y = int(round(x)), int(round(y))
            if 0 <= x < size and 0 <= y < size and px[x, y][3] <= c[3]:
                px[x, y] = c
        sweep = min(1.0, (f + 1) / 2)  # 0~1 장: 긋는 중
        fade = max(0.0, (f - 1) / (frames - 2))
        for k in range(3):  # 할퀸 자국 세 줄 (곡선)
            off = (k - 1) * 9
            n = 40
            for i in range(int(n * sweep) + 1):
                t = i / n
                x = 62 - 44 * t + off * 0.7
                y = 12 + 46 * t + math.sin(t * math.pi) * -8 + off * 0.4
                width = (0.35 + (1.0 - abs(t - 0.5) * 2)) * 2.6 * (1 - fade * 0.6)
                core = (255, 255, 250, int(255 * (1 - fade)))
                edge = (220, 208, 190, int(230 * (1 - fade))) if fade < 0.4 else (150, 146, 152, int(220 * (1 - fade)))
                w2 = max(0.6, width * 0.7)
                for dx in range(-3, 4):
                    for dy in range(-3, 4):
                        d = math.hypot(dx, dy)
                        if d <= w2:
                            put(x + dx, y + dy, core if d <= w2 * 0.5 and fade < 0.5 else edge)
        if f >= 1:  # 돌 부스러기: 내려꽂힌 자리(아래 가운데)에서 튐
            t = (f - 1) / (frames - 1)
            for vx, vy, r in chips:
                x = 40 + vx * t * 1.6
                y = 64 - vy * t + 70 * t * t
                for dx in range(int(r) + 1):
                    for dy in range(int(r) + 1):
                        put(x + dx, y + dy, (58, 56, 64, int(255 * (1 - t * 0.6))))
                put(x, y, (110, 108, 118, int(255 * (1 - t * 0.6))))
            for ox, oy, r in puffs:  # 먼지
                rr = r + 6 * t
                for x2, y2 in ellipse(40 + ox * (1 + t), 66 + oy - 6 * t, rr, rr * 0.7):
                    put(x2, y2, (150, 140, 128, int(120 * (1 - t))))
        sheet.alpha_composite(img, (f * size, 0))
    return sheet


def web_spit(frames=6, size=40, seed=5):
    """거미줄을 뱉는 순간 입에서 튀는 것: 흰 번쩍임 → 상아색 실 방울이 사방으로 튀며 옅어짐."""
    rng = random.Random(seed)
    sheet = Image.new('RGBA', (size * frames, size), (0, 0, 0, 0))
    drops = [(rng.uniform(0, 2 * math.pi), rng.uniform(8, 17)) for _ in range(10)]
    for f in range(frames):
        img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
        px = img.load()
        t = f / (frames - 1)
        if f <= 1:
            for x, y in ellipse(20, 20, 6 - 3 * f, 6 - 3 * f):
                px[x, y] = (255, 252, 244, 230)
        for a, v in drops:
            r = v * (0.3 + t)
            x, y = int(20 + math.cos(a) * r), int(20 + math.sin(a) * r)
            for dx in (0, 1):
                for dy in (0, 1):
                    if 0 <= x + dx < size and 0 <= y + dy < size:
                        px[x + dx, y + dy] = (*WEB, int(250 * (1 - t * 0.8)))
            x2, y2 = int(20 + math.cos(a) * r * 0.6), int(20 + math.sin(a) * r * 0.6)
            if 0 <= x2 < size and 0 <= y2 < size:
                px[x2, y2] = (*WEB, int(120 * (1 - t)))
        sheet.alpha_composite(img, (f * size, 0))
    return sheet


def snare():
    """주인공(32×48)을 감은 거미줄: 몸통·다리를 비스듬히 감은 가닥."""
    img = Image.new('RGBA', (32, 40), (0, 0, 0, 0))
    px = img.load()
    for k in range(5):
        y0 = 6 + k * 6
        for x in range(6, 26):
            y = int(y0 + (x - 6) * 0.35 + math.sin(x * 0.7 + k) * 0.8)
            if 0 <= y < 40:
                px[x, y] = (*WEB, 220 if k % 2 == 0 else 170)
    for x, y in ((8, 4), (24, 12), (9, 22), (23, 28)):
        for dx in (0, 1):
            for dy in (0, 1):
                px[x + dx, y + dy] = (*WEB, 230)
    return img


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, fn in (('south', body_south), ('north', body_north), ('east', body_east)):
        img = fn()
        img.save(os.path.join(OUT, f'body_{name}.png'))
        silhouette(img, (255, 255, 255, 255)).save(os.path.join(OUT, f'body_{name}_white.png'))
        silhouette(img, (10, 8, 14, 255)).save(os.path.join(OUT, f'body_{name}_black.png'))
    web_patch().save(os.path.join(OUT, 'web_patch.png'))
    web_line().save(os.path.join(OUT, 'web_line.png'))
    web_line().rotate(90, expand=True).save(os.path.join(OUT, 'web_line_v.png'))
    web_net().save(os.path.join(OUT, 'web_net.png'))
    crumble().save(os.path.join(OUT, 'crumble.png'))
    slash = claw_slash()
    slash.save(os.path.join(OUT, 'claw_slash_r.png'))
    left = Image.new('RGBA', slash.size, (0, 0, 0, 0))  # 왼발: 장마다 좌우를 뒤집음
    for f in range(slash.width // 80):
        left.alpha_composite(slash.crop((f * 80, 0, f * 80 + 80, 80)).transpose(Image.FLIP_LEFT_RIGHT), (f * 80, 0))
    left.save(os.path.join(OUT, 'claw_slash_l.png'))
    web_spit().save(os.path.join(OUT, 'web_spit.png'))
    snare().save(os.path.join(OUT, 'snare.png'))
    print('spider art ->', OUT)


if __name__ == '__main__':
    main()
