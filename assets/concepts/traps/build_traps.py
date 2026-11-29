"""함정 그림 (2026-11-29).

- spike.png (32×48 × 4장, 아래 32×32 가 칸): PixelLab 철판(구멍 9개, pixellab/spike_base.png)을 칸 아래에 두고,
  구멍마다 쇠가시를 계산으로 세운다 (PixelLab 이 그린 '솟은 가시'는 판에 납작하게 붙어 솟는 느낌이 없어서).
  0 들어감 · 1 끝이 삐죽 (2픽셀) · 2 반쯤 (6픽셀) · 3 다 솟음 (12픽셀). 뒷줄 가시부터 그려 앞줄이 앞에 보이게.
- axe.png (64×160): PixelLab 진자 도끼에서 날을 앞뒤로 향하게 약 60° 돌린 상태 (pixellab/axe_34.png, 2026-11-29 사용자:
  위아래로 움직이는 칼날이 아님). 맨 위 천장 판(0~5줄)은 지움 — 게임이 자루를 늘이고 줄여 원근을 그림. 위 가운데가 축 고리.
실행: python assets/concepts/traps/build_traps.py
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'pixellab')
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'traps'))
W, H = 32, 48
TOP = H - 32  # 칸(철판)이 시작하는 줄
HOLES_X = (10, 15, 20)  # 구멍 가운데 (판 그림 기준 왼쪽 열)
HOLES_Y = (10, 15, 20)
HEIGHTS = (0, 2, 6, 12)
OUTLINE = (22, 20, 26, 255)
DARK = (66, 68, 80, 255)
MID = (112, 114, 128, 255)
LIGHT = (176, 180, 194, 255)
TIP = (236, 238, 246, 255)


def spike(px, x, base_y, h):
    """구멍 (x, x+1) 에서 위로 h 픽셀 쇠가시 (아래 3픽셀 너비 → 끝 1픽셀). 왼쪽은 밝고 오른쪽은 어둡게, 끝은 반짝."""
    for k in range(h + 1):
        y = base_y - k
        width = 3 if k < h * 0.4 else 2 if k < h * 0.8 else 1
        left = x - (width - 1) // 2 if width > 1 else x
        for i in range(width):
            col = LIGHT if i == 0 else MID if i == 1 else DARK
            if k >= h - 1:
                col = TIP
            px[left + i, y] = col
        px[left - 1, y] = OUTLINE
        px[left + width, y] = OUTLINE
    px[x, base_y - h - 1] = OUTLINE


def main():
    os.makedirs(OUT, exist_ok=True)
    plate = Image.open(os.path.join(SRC, 'spike_base.png')).convert('RGBA')
    sheet = Image.new('RGBA', (W * len(HEIGHTS), H), (0, 0, 0, 0))
    for f, h in enumerate(HEIGHTS):
        frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        frame.alpha_composite(plate, (0, TOP))
        px = frame.load()
        if h:
            for hy in HOLES_Y:  # 뒷줄(위)부터
                for hx in HOLES_X:
                    spike(px, hx, TOP + hy, h)
        sheet.alpha_composite(frame, (W * f, 0))
    sheet.save(os.path.join(OUT, 'spike.png'))
    axe = Image.open(os.path.join(SRC, 'axe_34.png')).convert('RGBA')
    axe.paste((0, 0, 0, 0), (0, 0, axe.width, 6))  # 천장 판
    axe.save(os.path.join(OUT, 'axe.png'))
    print('traps ->', OUT)


if __name__ == '__main__':
    main()
