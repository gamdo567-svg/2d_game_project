"""함정 그림 (2026-11-29).

- spike.png (32×48 × 4장, 아래 32×32 가 칸): PixelLab 철판(구멍 9개, pixellab/spike_base.png)을 칸 아래에 두고,
  구멍마다 쇠가시를 계산으로 세운다 (PixelLab 이 그린 '솟은 가시'는 판에 납작하게 붙어 솟는 느낌이 없어서).
  0 들어감 · 1 끝이 삐죽 (2픽셀) · 2 반쯤 (6픽셀) · 3 다 솟음 (12픽셀). 뒷줄 가시부터 그려 앞줄이 앞에 보이게.
- axe.png (64×113): 자루·축 고리·쇠테만. PixelLab 진자 도끼(pixellab/axe_34.png, 맨 위 천장 판 0~5줄과 옛 날은 지움 —
  게임이 자루를 늘이고 줄여 원근을 그림).
- axe_blade.png (44×48): 날. axe_3d.py 가 세운 양날 도끼 머리(위·아래가 초승달 날)를 입체로 계산해 세로축 40° 돌린 모습
  (2026-11-29 사용자: 날이 위아래로 날카롭게 / 2026-11-30: 입체감이 없음 — 2.5D, 각도·모양이 이상함 → 라브리스 모양·B 40°·기울기 없음).
  허브가 프레임 (22, 24).
  PixelLab 으로 5번 그려 봤으나 창끝·삽·닻 모양만 나와서 직접 계산함.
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
AXE_ROD_ROWS = 113  # axe.png 는 자루만 (config.TRAP_AXE_ROD_ROWS 와 같게)
AXE_FRAMES, AXE_MAX_TILT = 1, 0.0  # 흔들림 기울기 없음 (2026-11-30 사용자 결정: 비틀려 보여서), config 와 같게
AXE_YAW, AXE_CAMERA = 40, 0  # 세로축 돌림 (사용자 결정 B 40°), 내려다보는 각 (0: 똑바로 서 보이게)
AXE_FRAME, AXE_HUB = (44, 48), (22, 24)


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
    base = Image.open(os.path.join(SRC, 'axe_34.png')).convert('RGBA')
    rod = Image.new('RGBA', (base.width, AXE_ROD_ROWS), (0, 0, 0, 0))
    rod.alpha_composite(base.crop((0, 6, base.width, AXE_ROD_ROWS)), (0, 6))  # 천장 판(0~5줄)과 옛 날은 뺌
    rod.save(os.path.join(OUT, 'axe.png'))
    import sys
    sys.path.insert(0, HERE)
    import axe_3d
    fw, fh = AXE_FRAME
    blade = Image.new('RGBA', (fw * AXE_FRAMES, fh), (0, 0, 0, 0))
    for i in range(AXE_FRAMES):
        tilt = -AXE_MAX_TILT + 2 * AXE_MAX_TILT * i / max(1, AXE_FRAMES - 1)
        blade.alpha_composite(axe_3d.render(AXE_YAW, tilt, AXE_CAMERA, AXE_FRAME, AXE_HUB), (fw * i, 0))
    blade.save(os.path.join(OUT, 'axe_blade.png'))
    print('traps ->', OUT)


if __name__ == '__main__':
    main()
