"""함정 2차 그림 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

PixelLab map object (pixellab2/): slit.png 화살 구멍(벽), grate.png 불길 분출구 쇠창살(벽), plate.png 압력판(바닥),
tesla_coil/c0.png 테슬라 코일 (2026-11-30: 레일 위를 오가는 코일). 이 스크립트가 함정 그림 폴더로 옮기고, 만든다:
- arrow.png (24×7): 오른쪽을 향한 화살 (게임이 방향마다 돌림)
- plate_down.png: 눌린 압력판 (1 픽셀 내려앉고 어둡게)
- flame_jet.png (134×56 × 8): 분출구에서 오른쪽으로 뿜는 불줄기 (PixelLab 이펙트 vfx/trap-flame-jet, 게임이 방향마다 돌림)
- tesla.png (48×61): 테슬라 코일 / rail_v.png·rail_h.png (32×32): 코일 레일 (계산)
바위는 build_boulder.py 가 3D 로 계산해 만든다 (2026-11-30, 예전 boulder.png·flame.png 는 안 씀).
실행: python assets/concepts/traps/build_traps2.py
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'pixellab2')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'traps'))
JET_W, JET_H, JET_FRAMES = 134, 56, 8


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


def flame_jet() -> Image.Image:
    """PixelLab 이펙트(vfx/trap-flame-jet.png, 3열 격자 134×56 × 8)를 가로 한 줄 시트로 옮긴다.
    불은 오른쪽(+x)으로 뿜고, 분출구(뿜는 자리)는 프레임의 (9, 28)."""
    src = Image.open(os.path.join(HERE, 'vfx', 'trap-flame-jet.png')).convert('RGBA')
    sheet = Image.new('RGBA', (JET_W * JET_FRAMES, JET_H), (0, 0, 0, 0))
    for f in range(JET_FRAMES):
        x, y = (f % 3) * JET_W, (f // 3) * JET_H
        sheet.alpha_composite(src.crop((x, y, x + JET_W, y + JET_H)), (f * JET_W, 0))
    return sheet


def tesla() -> Image.Image:
    """PixelLab 테슬라 코일 (tesla_coil/c0.png 64×64 에서 48×61): 바퀴 달린 수레 위 구리 코일과 꼭대기 고리,
    왼쪽 아래로 놋쇠 방전봉 (2026-11-30 사용자: 움직이는 테슬라 코일로)."""
    return Image.open(os.path.join(SRC, 'tesla_coil', 'c0.png')).convert('RGBA').crop((9, 1, 57, 62))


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
    tesla().save(os.path.join(OUT, 'tesla.png'))
    rail().save(os.path.join(OUT, 'rail_v.png'))
    rail().rotate(90).save(os.path.join(OUT, 'rail_h.png'))
    print('traps2 ->', OUT)


if __name__ == '__main__':
    main()
