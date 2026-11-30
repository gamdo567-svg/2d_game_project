"""함정 2차 그림 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

PixelLab map object (pixellab2/): slit.png 화살 구멍(벽), grate.png 불길 분출구 쇠창살(벽), plate.png 압력판(바닥),
tesla_coil2/c3.png 테슬라 코일 (2026-11-30: 레일 카트 위 똑바로 선 코일). 이 스크립트가 함정 그림 폴더로 옮기고, 만든다:
- arrow.png (28×8): 오른쪽을 향한 화살 (PixelLab bolt/c3.png, 게임이 방향마다 돌림)
- plate_down.png: 눌린 압력판 (1 픽셀 내려앉고 어둡게)
- flame_jet.png (134×56 × 8): 분출구에서 오른쪽으로 뿜는 불줄기 (PixelLab 이펙트 vfx/trap-flame-jet, 게임이 방향마다 돌림)
- tesla_front.png·tesla_side.png (32×38 × 8): 레일 카트에 얹은 테슬라 코일 (코일은 PixelLab, 카트·바퀴는 계산).
  front = 앞에서 본 카트(위아래로 굴러감, 바퀴 접지면 무늬가 흐름), side = 옆에서 본 카트(좌우로, 바퀴 살이 돎)
- rail_v.png·rail_h.png (32×32): 코일 레일 (계산)
- grate_side(_left).png·slit_side(_left).png (48×48): 옆벽에서 뻗어 나온 분출구·사격대 (PixelLab pixellab2/side/)
- grate_back.png·slit_back.png (32×32): 아래쪽 벽(위로 쏨) 윗면 그림 (계산, 지금 맵에는 없음)
바위는 build_boulder.py 가 3D 로 계산해 만든다 (2026-11-30, 예전 boulder.png·flame.png 는 안 씀).
실행: python assets/concepts/traps/build_traps2.py
"""
import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'pixellab2')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'traps'))
JET_W, JET_H, JET_FRAMES = 134, 56, 8


def flame_jet() -> Image.Image:
    """PixelLab 이펙트(vfx/trap-flame-jet.png, 3열 격자 134×56 × 8)를 가로 한 줄 시트로 옮긴다.
    불은 오른쪽(+x)으로 뿜고, 분출구(뿜는 자리)는 프레임의 (9, 28)."""
    src = Image.open(os.path.join(HERE, 'vfx', 'trap-flame-jet.png')).convert('RGBA')
    sheet = Image.new('RGBA', (JET_W * JET_FRAMES, JET_H), (0, 0, 0, 0))
    for f in range(JET_FRAMES):
        x, y = (f % 3) * JET_W, (f // 3) * JET_H
        sheet.alpha_composite(src.crop((x, y, x + JET_W, y + JET_H)), (f * JET_W, 0))
    return sheet


CART_W, CART_FRAMES = 32, 8
CHASSIS_H, WHEEL_R = 7, 5
BALL_X = 5  # 앞모습 방전 구의 x (왼쪽), 오른쪽은 대칭


def _coil_image() -> Image.Image:
    """PixelLab 테슬라 코일 (똑바로 선 모습, tesla_coil2/c3.png 48×48) 에서 받침판을 빼고 코일만 (25×30) →
    가운데 감긴 코일 9줄을 빼 낮춤 (25×21: 고리 14줄 + 코일 3줄 + 다리 4줄, 같은 날 사용자: 코일이 높아 방전이 뚝 떨어져 보임)."""
    full = Image.open(os.path.join(SRC, 'tesla_coil2', 'c3.png')).convert('RGBA').crop((11, 2, 36, 32))
    short = Image.new('RGBA', (full.width, 21), (0, 0, 0, 0))
    short.paste(full.crop((0, 0, full.width, 14)), (0, 0))
    short.paste(full.crop((0, 23, full.width, 30)), (0, 14))
    return short


def _cart_frame(coil: Image.Image, side: bool, f: int) -> Image.Image:
    """코일을 얹은 광산 수레 한 장 (32 × H). side: 옆에서 본 수레 (좌우로 굴러감, 바퀴 살이 돎),
    아니면 앞에서 본 수레 (위아래로 굴러감, 바퀴 접지면 무늬가 흐름). f: 바퀴 도는 단계 (0~7).
    수레 통은 쇠테 두른 나무판, 바퀴는 통 아래에 반쯤 가려짐, 코일은 통 위 쇠 받침에 섬."""
    h = coil.height + 3 + CHASSIS_H + WHEEL_R + 2
    img = Image.new('RGBA', (CART_W, h), (0, 0, 0, 0))
    px = img.load()
    top = h - WHEEL_R - 2 - CHASSIS_H  # 수레 통 윗줄 (바퀴가 통 아래로 반 넘게 드러남)
    wood, wood_hi, wood_dk = (112, 78, 50, 255), (146, 104, 66, 255), (70, 48, 32, 255)
    band, band_hi, outline = (70, 68, 74, 255), (138, 134, 140, 255), (28, 24, 26, 255)
    rim, rim_hi, spoke, hub = (40, 38, 42, 255), (128, 124, 130, 255), (160, 156, 162, 255), (196, 180, 140, 255)
    cy = h - WHEEL_R - 1  # 바퀴 가운데 (통 아랫줄 높이)

    def wheel_side(cx: int) -> None:
        a0 = f * (math.pi / 2) / CART_FRAMES  # 살 둘(십자) → 90° 마다 같은 모양
        for y in range(cy - WHEEL_R, cy + WHEEL_R + 1):
            for x in range(cx - WHEEL_R, cx + WHEEL_R + 1):
                d = math.hypot(x - cx, y - cy)
                if d <= WHEEL_R + 0.4:
                    px[x, y] = (rim_hi if (y - cy) < -1 else rim) if d > WHEEL_R - 1.2 else (66, 64, 70, 255)
        for k in range(2):
            a = a0 + k * math.pi / 2
            for r in range(-WHEEL_R + 1, WHEEL_R):
                px[round(cx + math.cos(a) * r), round(cy + math.sin(a) * r)] = spoke
        px[cx, cy] = hub

    def wheel_front(wx: int) -> None:
        for y in range(cy - WHEEL_R, cy + WHEEL_R + 1):
            if y < cy - 2:
                continue  # 앞에서 보면 바퀴는 통 아래로 밑동만 보임
            for x in range(wx, wx + 5):
                notch = (y + f) % 4 == 0  # 접지면 무늬가 아래로 흐름 (굴러오는 느낌)
                edge = x in (wx, wx + 4)
                px[x, y] = outline if edge else (rim if notch else rim_hi if x == wx + 1 else spoke)

    if side:
        for cx in (8, 23):
            wheel_side(cx)
    else:
        for x in range(9, 23):  # 굴대
            px[x, cy - 1] = outline
            px[x, cy] = band
        for wx in (7, 20):  # 레일(가운데에서 ±6) 위
            wheel_front(wx)
    x0, x1 = 2, 29
    for y in range(top, top + CHASSIS_H):  # 수레 통: 나무판 + 위·아래 쇠테, 테두리
        for x in range(x0, x1 + 1):
            if x in (x0, x1) or y == top + CHASSIS_H - 1:
                c = outline
            elif y in (top, top + CHASSIS_H - 2):
                c = band_hi if y == top else band
            elif x in (x0 + 1, x1 - 1, 15, 16) and side or x in (x0 + 1, x1 - 1) and not side:
                c = band  # 세로 쇠테
            else:
                c = wood_hi if y == top + 1 else (wood_dk if (x + y * 3) % 7 == 0 else wood)
            px[x, y] = c
    for x in (x0 + 1, x1 - 1):  # 리벳
        px[x, top + 2] = hub
    for y in range(top - 3, top):  # 코일 쇠 받침
        for x in range(10, 22):
            px[x, y] = outline if x in (10, 21) or y == top - 3 else (band_hi if y == top - 2 else band)
    img.alpha_composite(coil, ((CART_W - coil.width) // 2, top - 3 - coil.height + 1))
    # 밑동 방전 구 (2026-11-30 사용자: 고리에서 떨어지는 방전이 어색 → 번개는 밑동에서 나감):
    # 앞모습은 받침을 가로지르는 놋쇠 막대 양 끝의 구, 옆모습은 받침 앞 가운데 구 하나
    brass, brass_hi, ball, ball_hi = (150, 112, 52, 255), (214, 170, 90, 255), (176, 214, 236, 255), (240, 250, 255, 255)
    yb = top - 2
    balls = (BALL_X, CART_W - 1 - BALL_X) if not side else (CART_W // 2,)
    if not side:
        for x in range(BALL_X + 1, CART_W - 1 - BALL_X):
            if not 10 <= x <= 21:  # 받침 밖으로 나온 막대만
                px[x, yb] = brass_hi
                px[x, yb + 1] = brass
    for bx in balls:
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                px[bx + dx, yb + dy] = outline if abs(dx) + abs(dy) == 2 else (ball_hi if (dx, dy) == (-1, -1) or (dx, dy) == (0, -1) else ball)
        px[bx, yb] = ball_hi
    return img


def cart_sheet(side: bool) -> Image.Image:
    coil = _coil_image()
    frames = [_cart_frame(coil, side, f) for f in range(CART_FRAMES)]
    sheet = Image.new('RGBA', (CART_W * CART_FRAMES, frames[0].height), (0, 0, 0, 0))
    for i, fr in enumerate(frames):
        sheet.alpha_composite(fr, (i * CART_W, 0))
    return sheet


def _box(px, x0, y0, x1, y1, color) -> None:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[x, y] = color


def grate_side() -> Image.Image:
    """불길 분출구를 옆벽 윗면에서 본 모습 (32×32, 오른쪽으로 뿜음; 왼쪽은 뒤집고 위로 뿜으면 돌림. 2026-11-30 사용자:
    정면 그림을 옆·뒤 벽에도 붙여 안 어울림). 벽 윗면(검정)에 박힌 쇠 받침판 + 벽 가장자리로 튀어나온 둥근 놋쇠 주둥이,
    주둥이 안은 불씨가 빨갛게 달아 있고 둘레는 그을음."""
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    px = img.load()
    edge, iron, iron_hi, iron_dk = (20, 16, 16, 255), (70, 64, 66, 255), (120, 112, 112, 255), (44, 40, 42, 255)
    brass, brass_hi, brass_dk = (150, 104, 48, 255), (206, 156, 80, 255), (96, 62, 30, 255)
    soot = (30, 22, 20, 255)
    ember, ember_hi, ember_dk = (226, 96, 36, 255), (255, 196, 96, 255), (120, 34, 20, 255)
    _box(px, 12, 7, 27, 24, edge)            # 받침판 (테두리)
    _box(px, 13, 8, 26, 23, iron)
    _box(px, 13, 8, 26, 9, iron_hi)          # 윗면 빛
    _box(px, 13, 22, 26, 23, iron_dk)
    for x, y in ((15, 11), (15, 20), (24, 11), (24, 20)):
        px[x, y] = iron_hi                    # 리벳
        px[x + 1, y + 1] = iron_dk
    _box(px, 22, 9, 31, 22, edge)            # 주둥이 (벽 가장자리 밖으로 조금 튀어나옴)
    _box(px, 23, 10, 31, 21, brass)
    _box(px, 23, 10, 31, 11, brass_hi)
    _box(px, 23, 20, 31, 21, brass_dk)
    _box(px, 27, 12, 31, 19, edge)           # 입 (안쪽 불씨)
    _box(px, 28, 13, 31, 18, ember_dk)
    _box(px, 29, 14, 31, 17, ember)
    _box(px, 30, 15, 31, 16, ember_hi)
    for x, y in ((18, 12), (19, 14), (20, 17), (18, 19)):
        px[x, y] = soot                       # 그을음
    return img


def slit_side() -> Image.Image:
    """화살 구멍을 옆벽 윗면에서 본 모습 (32×32, 오른쪽으로 쏨). 벽 윗면 가장자리에 박힌 돌 틀 + 쇠테,
    벽 가장자리 쪽으로 난 좁은 사격 구멍 (안에 화살촉이 살짝 빛남)."""
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    px = img.load()
    edge = (18, 14, 13, 255)
    stone, stone_hi, stone_dk = (92, 80, 70, 255), (132, 118, 102, 255), (60, 52, 46, 255)
    iron, iron_hi = (64, 60, 62, 255), (112, 108, 110, 255)
    hole, tip = (8, 6, 6, 255), (190, 196, 206, 255)
    _box(px, 16, 6, 31, 25, edge)            # 돌 틀
    _box(px, 17, 7, 31, 24, stone)
    _box(px, 17, 7, 31, 8, stone_hi)
    _box(px, 17, 23, 31, 24, stone_dk)
    for y in (12, 18):                        # 돌 이음매
        _box(px, 18, y, 24, y, stone_dk)
    _box(px, 25, 9, 31, 22, iron)            # 쇠테
    _box(px, 25, 9, 31, 10, iron_hi)
    _box(px, 27, 12, 31, 19, hole)           # 사격 구멍
    px[29, 15] = tip
    px[30, 15] = tip
    px[29, 16] = (130, 134, 144, 255)
    return img


def slit_front() -> Image.Image:
    """정면 벽돌 벽의 화살 구멍 (32×32, 2026-11-30 사용자: 예전 보라색 테두리 사각형이 안 어울림 → 성벽식 십자 사격 구멍):
    밝은 돌 틀(벽돌 앞면 위에 박힌 돌 세 덩이) 안에 좁은 세로 구멍 + 가로 구멍, 구멍 안쪽 위는 더 어둡고 화살촉이 살짝 빛남."""
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    px = img.load()
    edge = (24, 18, 16, 255)
    stone, stone_hi, stone_dk = (122, 104, 86, 255), (158, 138, 114, 255), (82, 68, 56, 255)
    hole, hole_dk, tip = (14, 10, 10, 255), (6, 4, 4, 255), (184, 190, 200, 255)
    _box(px, 11, 6, 20, 29, edge)            # 돌 틀
    _box(px, 12, 7, 19, 28, stone)
    _box(px, 12, 7, 19, 7, stone_hi)
    for x in range(12, 20):
        px[x, 15] = stone_dk                  # 돌 이음매
        px[x, 22] = stone_dk
    _box(px, 12, 28, 19, 28, stone_dk)
    _box(px, 14, 9, 17, 26, edge)            # 세로 구멍
    _box(px, 15, 10, 16, 25, hole)
    _box(px, 15, 10, 16, 13, hole_dk)
    _box(px, 12, 16, 19, 19, edge)           # 가로 구멍 (십자)
    _box(px, 13, 17, 18, 18, hole)
    px[15, 21] = tip
    px[16, 21] = tip
    px[15, 22] = (120, 124, 134, 255)
    return img


def rail() -> Image.Image:
    """테슬라 코일 레일 한 칸 (32×32, 세로): 바닥에 파인 어두운 홈, 나무 침목, 쇠 레일 두 줄 (위가 빛을 받음).
    가로 칸은 이 그림을 돌려 쓴다 (2026-11-30)."""
    img = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    px = img.load()
    rim, groove, deep = (92, 74, 58, 255), (48, 38, 32, 255), (34, 27, 24, 255)
    wood, wood_dark = (112, 80, 52, 255), (78, 54, 36, 255)
    iron, iron_hi, iron_dark = (96, 98, 104, 255), (170, 172, 176, 255), (54, 55, 60, 255)
    for y in range(32):
        for x in range(5, 27):
            px[x, y] = rim if x in (5, 26) else (deep if x in (6, 25) else groove)
    for y0 in (3, 11, 19, 27):  # 침목
        for y in (y0, y0 + 1, y0 + 2):
            for x in range(7, 25):
                px[x, y] = wood_dark if y == y0 + 2 or x in (7, 24) else wood
    for rx in (10, 21):  # 쇠 레일 (왼쪽 면 밝게)
        for y in range(32):
            px[rx, y] = iron_hi
            px[rx + 1, y] = iron
            px[rx + 2, y] = iron_dark
    return img


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    for name in ('grate', 'plate'):
        Image.open(os.path.join(SRC, name + '.png')).convert('RGBA').save(os.path.join(OUT, name + '.png'))
    # 화살 (2026-11-30 사용자: 직접 그린 큰 화살이 안 어울림 → PixelLab 후보 64개 중 고른 어두운 쇠뇌 화살, 28×8)
    Image.open(os.path.join(SRC, 'bolt', 'c3.png')).convert('RGBA').crop((2, 12, 30, 20)).save(os.path.join(OUT, 'arrow.png'))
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
    flame_jet().save(os.path.join(OUT, 'flame_jet.png'))
    cart_sheet(side=False).save(os.path.join(OUT, 'tesla_front.png'))
    cart_sheet(side=True).save(os.path.join(OUT, 'tesla_side.png'))
    slit_front().save(os.path.join(OUT, 'slit.png'))
    # 옆벽 함정 (같은 날 사용자: 직접 그린 옆벽 그림이 구리고 벽 위에 올려진 느낌 → PixelLab 1방향 오브젝트 후보 중 고름,
    # 벽에서 오른쪽으로 뻗어 나온 쇠 파이프 분출구·쇠띠 두른 돌 사격대 48×48. 게임은 튀어나온 부분만 잘라 그림, 왼쪽은 뒤집은 그림)
    for name, src in (('grate', 'flame_spout.png'), ('slit', 'arrow_block.png')):
        side = Image.open(os.path.join(SRC, 'side', src)).convert('RGBA')
        side.save(os.path.join(OUT, f'{name}_side.png'))
        side.transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(OUT, f'{name}_side_left.png'))
    for name, make in (('grate', grate_side), ('slit', slit_side)):  # 아래쪽 벽(위로 쏨) 그림 — 지금 맵에는 없음 (계산)
        make().rotate(90).save(os.path.join(OUT, f'{name}_back.png'))
    rail().save(os.path.join(OUT, 'rail_v.png'))
    rail().rotate(90).save(os.path.join(OUT, 'rail_h.png'))
    print('traps2 ->', OUT)


if __name__ == '__main__':
    main()
