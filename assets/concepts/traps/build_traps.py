"""함정 그림 (2026-11-29).

- spike.png (32×48 × 4장, 아래 32×32 가 칸): PixelLab 철판(구멍 9개, pixellab/spike_base.png)을 칸 아래에 두고,
  구멍마다 쇠가시를 계산으로 세운다 (PixelLab 이 그린 '솟은 가시'는 판에 납작하게 붙어 솟는 느낌이 없어서).
  0 들어감 · 1 끝이 삐죽 (2픽셀) · 2 반쯤 (6픽셀) · 3 다 솟음 (12픽셀). 뒷줄 가시부터 그려 앞줄이 앞에 보이게.
- axe.png (64×160): 자루·축 고리·쇠테는 PixelLab 진자 도끼(pixellab/axe_34.png, 맨 위 천장 판 0~5줄은 지움 — 게임이 자루를
  늘이고 줄여 원근을 그림). 날은 같은 색으로 계산해 그린 **세운 양날 도끼 머리**: 날이 위·아래를 향한 넓은 호(양 끝 뿔),
  가운데는 잘록한 목과 둥근 쇠 허브 (2026-11-29 사용자: 날이 양옆이 아니라 위아래로 날카롭게 — 위아래로 흔들리므로).
  PixelLab 으로 5번 그려 봤으나 창끝·삽·닻 모양만 나와서 직접 그림.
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
# 도끼 날 (PixelLab 도끼 날의 색)
B_OUT, B_DK, B_MD, B_M2 = (44, 33, 54), (53, 48, 82), (75, 76, 103), (99, 91, 123)
B_LT, B_L2, B_ED, B_GL = (121, 115, 141), (142, 137, 165), (183, 177, 213), (218, 216, 222)
ROD = ((13, 6, 9), (66, 36, 65), (100, 50, 74), (130, 96, 87))
AXE_HALF_W, AXE_HALF_H, AXE_NECK = 18, 15, 4.0
AXE_BLADE_TOP = 113  # config.TRAP_AXE_BLADE_TOP 과 같게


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


def axe_head() -> Image.Image:
    """세운 양날 도끼 머리: 위·아래 날은 볼록한 호(양 끝 뿔), 가운데는 잘록한 목 + 자루 끝 + 둥근 허브."""
    w, hh = AXE_HALF_W, AXE_HALF_H
    cx, cy = w + 1, hh + 1
    img = Image.new('RGBA', (2 * w + 3, 2 * hh + 3), (0, 0, 0, 0))
    px = img.load()

    def edge(x):  # 날 끝까지의 세로 거리
        return hh - 7.5 * (x / w) ** 2

    def width(ay):  # 그 높이의 반폭
        return AXE_NECK + (w - AXE_NECK) * min(1.0, ay / (hh - 7.0)) ** 2.0

    def inside(x, y):
        return abs(y) <= edge(x) + 0.01 and abs(x) <= width(abs(y)) + 0.4

    for y in range(-hh, hh + 1):
        for x in range(-w, w + 1):
            if not inside(x, y):
                continue
            up = y < 0
            d = edge(x) - abs(y)
            if d < 0.8:
                c = B_OUT
            elif d < 1.8:
                c = B_GL if up else B_ED
            elif d < 3.0:
                c = B_ED if up else B_L2
            elif d < 4.2:
                c = B_L2 if up else B_LT
            else:
                c = (B_LT if x < 0 else B_M2) if up else (B_M2 if x < 0 else B_MD)
            if d >= 0.8 and not (inside(x - 1, y) and inside(x + 1, y)):
                c = B_OUT  # 옆 테두리
            if d >= 4.2 and abs(y) <= 1:
                c = B_DK  # 등줄
            px[x + cx, y + cy] = c + (255,)
    for x in range(-w, w + 1):
        for s in (-1, 1):
            y = round(s * edge(x))
            if inside(x, y):
                px[x + cx, y + cy] = B_OUT + (255,)
    for x in range(-13, -4):  # 위 날 반짝임
        px[x + cx, round(-edge(x)) + 1 + cy] = (240, 238, 246, 255)
    for y in range(0, cy + 1):  # 자루 끝
        for i, dx in enumerate((-2, -1, 0, 1)):
            px[cx + dx, y] = (ROD[0], ROD[3], ROD[2], ROD[1])[i] + (255,)
    for y in range(-4, 5):  # 둥근 허브
        for x in range(-4, 5):
            r = (x * x + y * y) ** 0.5
            if r <= 4.3:
                c = ROD[0] if r > 3.4 else ROD[3] if x + y < -1 else ROD[2] if r < 2 else ROD[1]
                px[cx + x, cy + y] = c + (255,)
    px[cx - 1, cy - 1] = (195, 149, 124, 255)
    return img.crop(img.getbbox())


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
    axe = Image.new('RGBA', base.size, (0, 0, 0, 0))
    axe.alpha_composite(base.crop((0, 6, base.width, 116)), (0, 6))  # 천장 판(0~5줄)과 옛 날은 뺌
    head = axe_head()
    axe.alpha_composite(head, (round(base.width / 2 - head.width / 2), AXE_BLADE_TOP))
    axe.save(os.path.join(OUT, 'axe.png'))
    print('traps ->', OUT)


if __name__ == '__main__':
    main()
