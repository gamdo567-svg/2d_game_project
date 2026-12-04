"""함정 3차 그림 (2026-12-04 사용자 결정: 내려찍는 천장 블록·돌아다니는 톱날·무너지는 바닥).

PixelLab create_image_pixflux (미궁 바닥·가시·도끼 그림에서 뽑은 팔레트 palette.png 를 색으로 강제, 톱날만 강제 없이 쇳빛):
- raw_crusher.png (48): 쇠띠를 두르고 밑에 짧은 쇠가시가 박힌 돌 블록, 사슬에 매달림 (3/4 시점) → crusher.png
- raw_saw2.png (32): 회색 강철 원형 톱날 (1차 raw_saw.png 는 붉은 바퀴처럼 보여 다시) → saw.png (게임이 돌림)
- ~~raw_slab.png (32): 금이 간 판석 → crumble_slab.png~~ (같은 날 사용자: 바닥과 이질적) → 바닥 위에 겹치는 투명한 금 두 장
- raw_pit2.png (32): 베이지 돌 가장자리가 안으로 무너진 검은 구멍 (1차 raw_pit.png 는 테두리가 회색) → 밝은 바닥은 비운 crumble_pit.png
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
    # 무너지는 바닥 (같은 날 사용자: 판석 텍스처가 일반 바닥과 너무 이질적) → 판석 그림 대신 바닥 위에 겹치는 투명한 그림만:
    # 가는 금(crumble_crack: 평소, 무너질 곳이라는 힌트) · 굵은 금(crumble_crack2: 밟아 금이 가는 중) · 구멍(crumble_pit: PixelLab 구멍에서
    # 밝은 베이지 가장자리를 빼고 어두운 구멍·깨진 테두리만 남김).
    thin = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(thin)
    for line in CRACKS[:3]:
        draw.line(line, fill=(70, 50, 38, 150), width=1)
    thin.save(os.path.join(OUT, 'crumble_crack.png'))
    thick = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(thick)
    for line in CRACKS:
        draw.line(line, fill=(40, 28, 22, 235), width=1)
        draw.line([(x + 1, y) for x, y in line], fill=(96, 70, 50, 170), width=1)  # 금 옆 그늘
    for x, y in ((8, 8), (22, 25), (25, 10), (6, 20)):  # 떨어져 나간 부스러기 자국
        draw.rectangle((x, y, x + 1, y + 1), fill=(52, 36, 28, 200))
    thick.save(os.path.join(OUT, 'crumble_crack2.png'))
    pit = Image.open(os.path.join(HERE, 'raw_pit2.png')).convert('RGBA')
    px = pit.load()
    for y in range(pit.height):
        for x in range(pit.width):
            r, g, b, a = px[x, y]
            lum = 0.3 * r + 0.59 * g + 0.11 * b
            if lum > 150:
                px[x, y] = (0, 0, 0, 0)  # 밝은 바닥 부분은 비움 (게임 바닥이 보임)
            elif lum > 105:
                px[x, y] = (r, g, b, 150)  # 깨진 테두리는 반쯤
    pit.save(os.path.join(OUT, 'crumble_pit.png'))
    for old in ('crumble_slab.png',):
        if os.path.exists(os.path.join(OUT, old)):
            os.remove(os.path.join(OUT, old))
    print('ok')


if __name__ == '__main__':
    main()
