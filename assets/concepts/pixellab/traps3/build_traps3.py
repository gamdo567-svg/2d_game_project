"""함정 3차 그림 (2026-12-04 사용자 결정: 내려찍는 천장 블록·돌아다니는 톱날·무너지는 바닥).

PixelLab create_image_pixflux (미궁 바닥·가시·도끼 그림에서 뽑은 팔레트 palette.png 를 색으로 강제, 톱날만 강제 없이 쇳빛):
- raw_crusher.png (48): 쇠띠를 두르고 밑에 짧은 쇠가시가 박힌 돌 블록, 사슬에 매달림 (3/4 시점) → crusher.png
- raw_saw2.png (32): 회색 강철 원형 톱날 (1차 raw_saw.png 는 붉은 바퀴처럼 보여 다시) → saw.png (게임이 돌림)
- raw_slab.png (32): 금이 간 판석 → crumble_slab.png, 같은 판석에 굵은 금을 더 그은 crumble_crack.png (금이 가는 중)
- raw_pit2.png (32): 베이지 돌 가장자리가 안으로 무너진 검은 구멍 (1차 raw_pit.png 는 테두리가 회색) → crumble_pit.png
출력: assets/images/traps/
실행: python assets/concepts/pixellab/traps3/build_traps3.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'images', 'traps'))
CRACKS = [((15, 2), (13, 9), (17, 15), (14, 22), (16, 30)), ((3, 12), (9, 14), (13, 13)), ((29, 19), (22, 18), (18, 21)),
          ((6, 27), (11, 24), (14, 25)), ((24, 4), (21, 9), (17, 11))]  # 판석 위 굵은 금 (원본 픽셀)


def main():
    os.makedirs(OUT, exist_ok=True)
    Image.open(os.path.join(HERE, 'raw_crusher.png')).convert('RGBA').save(os.path.join(OUT, 'crusher.png'))
    Image.open(os.path.join(HERE, 'raw_saw2.png')).convert('RGBA').save(os.path.join(OUT, 'saw.png'))
    slab = Image.open(os.path.join(HERE, 'raw_slab.png')).convert('RGBA')
    slab.save(os.path.join(OUT, 'crumble_slab.png'))
    crack = slab.copy()
    draw = ImageDraw.Draw(crack)
    for line in CRACKS:
        draw.line(line, fill=(46, 32, 26, 255), width=1)
        draw.line([(x + 1, y) for x, y in line], fill=(98, 72, 52, 255), width=1)  # 금 옆 그늘
    crack.save(os.path.join(OUT, 'crumble_crack.png'))
    Image.open(os.path.join(HERE, 'raw_pit2.png')).convert('RGBA').save(os.path.join(OUT, 'crumble_pit.png'))
    print('ok')


if __name__ == '__main__':
    main()
