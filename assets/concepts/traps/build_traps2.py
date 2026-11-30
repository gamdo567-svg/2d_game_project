"""함정 2차 그림 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

PixelLab map object (pixellab2/): slit.png 화살 구멍(벽), grate.png 불길 분출구 쇠창살(벽), plate.png 압력판(바닥),
tesla_coil2/c3.png 테슬라 코일 (2026-11-30: 레일 카트 위 똑바로 선 코일). 이 스크립트가 함정 그림 폴더로 옮기고, 만든다:
- arrow.png (32×11): 오른쪽을 향한 화살 (게임이 방향마다 돌림, 2026-11-30 크게 다시)
- plate_down.png: 눌린 압력판 (1 픽셀 내려앉고 어둡게)
- flame_jet.png (134×56 × 8): 분출구에서 오른쪽으로 뿜는 불줄기 (PixelLab 이펙트 vfx/trap-flame-jet, 게임이 방향마다 돌림)
- tesla_front.png·tesla_side.png (32×38 × 8): 레일 카트에 얹은 테슬라 코일 (코일은 PixelLab, 카트·바퀴는 계산).
  front = 앞에서 본 카트(위아래로 굴러감, 바퀴 접지면 무늬가 흐름), side = 옆에서 본 카트(좌우로, 바퀴 살이 돎)
- rail_v.png·rail_h.png (32×32): 코일 레일 (계산)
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


def arrow() -> Image.Image:
    """오른쪽을 향한 화살 (32×11, 2026-11-30 사용자: 화살이 안 보임 → 크게): 굵은 나무 살(위 밝게·아래 어둡게·검은 테두리),
    넓은 쇠 화살촉(빛 받는 윗면), 붉은 깃 셋. 게임이 방향마다 돌린다."""
    w, h = 32, 11
    img = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = img.load()
    edge = (34, 24, 20, 255)
    wood_hi, wood, wood_dk = (196, 150, 96, 255), (150, 106, 64, 255), (96, 64, 38, 255)
    steel_hi, steel, steel_dk = (236, 240, 246, 255), (172, 178, 190, 255), (96, 100, 112, 255)
    red_hi, red, red_dk = (236, 88, 72, 255), (184, 44, 40, 255), (110, 24, 26, 255)
    cy = 5
    for x in range(6, 24):  # 살 (3 줄 + 테두리)
        px[x, cy - 2] = edge
        px[x, cy - 1] = wood_hi
        px[x, cy] = wood
        px[x, cy + 1] = wood_dk
        px[x, cy + 2] = edge
    head = {31: 0, 30: 1, 29: 1, 28: 2, 27: 2, 26: 3, 25: 3, 24: 4, 23: 2}  # x → 반폭 (뾰족한 촉 + 미늘 + 꽂는 통)
    for x, half in head.items():
        for y in range(cy - half - 1, cy + half + 2):
            if 0 <= y < h:
                px[x, y] = edge
    for x, half in head.items():
        for y in range(cy - half, cy + half + 1):
            px[x, y] = steel_hi if y < cy else (steel if y == cy else steel_dk)
    px[31, cy] = steel_hi
    for x in range(0, 9):  # 깃: 살 위·아래로 비스듬히 벌어진 붉은 깃 (앞쪽이 좁음)
        spread = 1 + (9 - x) // 2
        for side in (-1, 1):
            for k in range(1, spread + 1):
                y = cy + side * k
                if 0 <= y < h:
                    px[x, y] = edge if k == spread else (red_hi if side < 0 and k == 1 else (red if side < 0 else red_dk))
        px[x, cy] = wood_dk
    return img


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
    for name in ('slit', 'grate', 'plate'):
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
    flame_jet().save(os.path.join(OUT, 'flame_jet.png'))
    cart_sheet(side=False).save(os.path.join(OUT, 'tesla_front.png'))
    cart_sheet(side=True).save(os.path.join(OUT, 'tesla_side.png'))
    rail().save(os.path.join(OUT, 'rail_v.png'))
    rail().rotate(90).save(os.path.join(OUT, 'rail_h.png'))
    print('traps2 ->', OUT)


if __name__ == '__main__':
    main()
