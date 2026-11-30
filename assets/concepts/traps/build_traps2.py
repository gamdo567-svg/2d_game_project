"""함정 2차 그림 (2026-11-30): 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥.

PixelLab map object (pixellab2/): slit.png 화살 구멍(벽), grate.png 불길 분출구 쇠창살(벽), plate.png 압력판(바닥),
tesla_v2/c3.png 전기 기둥 (2026-11-30 다시: 아래쪽 전극 구). 이 스크립트가 함정 그림 폴더로 옮기고, 만든다:
- arrow.png (24×7): 오른쪽을 향한 화살 (게임이 방향마다 돌림)
- plate_down.png: 눌린 압력판 (1 픽셀 내려앉고 어둡게)
- flame_jet.png (134×56 × 8): 분출구에서 오른쪽으로 뿜는 불줄기 (PixelLab 이펙트 vfx/trap-flame-jet, 게임이 방향마다 돌림)
- tesla.png (38×62): 전기 기둥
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
    """PixelLab 전기 기둥 (tesla_v2/c3.png 64×64 에서 기둥만 38×62): 장식 받침, 구리 코일, 오른쪽 아래 전극 구."""
    return Image.open(os.path.join(SRC, 'tesla_v2', 'c3.png')).convert('RGBA').crop((13, 1, 51, 63))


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
    print('traps2 ->', OUT)


if __name__ == '__main__':
    main()
