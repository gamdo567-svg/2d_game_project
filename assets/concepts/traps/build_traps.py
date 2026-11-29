"""함정 그림 (2026-11-29).

- spike.png (32×48 × 4장, 아래 32×32 가 칸): PixelLab 철판(구멍 9개, pixellab/spike_base.png)을 칸 아래에 두고,
  구멍마다 쇠가시를 계산으로 세운다 (PixelLab 이 그린 '솟은 가시'는 판에 납작하게 붙어 솟는 느낌이 없어서).
  0 들어감 · 1 끝이 삐죽 (2픽셀) · 2 반쯤 (6픽셀) · 3 다 솟음 (12픽셀). 뒷줄 가시부터 그려 앞줄이 앞에 보이게.
- axe.png (64×160): 자루·축 고리·쇠테는 PixelLab 진자 도끼(pixellab/axe_34.png, 맨 위 천장 판 0~5줄은 지움 — 게임이 자루를
  늘이고 줄여 원근을 그림). 날은 같은 색으로 직접 그린 **세운 양날 도끼 머리를 세로축으로 90° 돌린 모습**(날을 옆에서 봄):
  위·아래로 뾰족한 방추형 날 + 가운데 가로 쇠테 (2026-11-29 사용자: 날이 위아래로 날카롭게, 2026-11-30: 날이 누워 있음 → 세워 줘).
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
AXE_EDGE_HALF_H, AXE_EDGE_HALF_W, AXE_EDGE_FLAT = 16, 5, 5  # 반높이, 가운데 반폭, 반폭 그대로인 가운데 줄 수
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
    """세운 양날 도끼 머리를 세로축으로 90° 돌린 모습 (날을 옆에서 봄, 2026-11-30 사용자: 날이 누워 있음 → 세워 줘):
    위·아래로 뾰족한 방추형 날 (왼쪽은 빛, 오른쪽은 그늘, 왼쪽 날 선·날끝 반짝임), 가운데 가로 쇠테(허브),
    위로는 자루 끝이 허브까지 이어짐."""
    hh, half, flat = AXE_EDGE_HALF_H, AXE_EDGE_HALF_W, AXE_EDGE_FLAT

    def half_w(ay):
        return half if ay <= flat else half * (hh - ay) / (hh - flat)

    cx, cy = half + 2, hh + 1
    img = Image.new('RGBA', (2 * half + 5, 2 * hh + 3), (0, 0, 0, 0))
    p = img.load()
    for y in range(-hh, hh + 1):
        w = half_w(abs(y))
        n = round(w)
        if w < 0.35:
            continue
        for x in range(-n, n + 1):
            if abs(x) == n:
                c = B_OUT
            else:
                f = (x + n) / (2 * n)  # 0 왼쪽(빛) → 1 오른쪽(그늘)
                c = B_ED if f < 0.25 else B_L2 if f < 0.45 else B_LT if f < 0.6 else B_M2 if f < 0.8 else B_MD
                if x == -n + 1:
                    c = B_GL  # 왼쪽 날 선
            p[cx + x, cy + y] = c + (255,)
        if n == 0:
            p[cx, cy + y] = B_OUT + (255,)
    for y in (-hh + 1, -hh + 2, -hh + 3, hh - 3, hh - 2, hh - 1):  # 날끝 반짝임
        if half_w(abs(y)) >= 0.6:
            p[cx, cy + y] = (240, 238, 246, 255)
    for y in (-hh + 4, hh - 4):
        p[cx - 1, cy + y] = B_GL + (255,)
    for y in range(-hh - 1, -hh + 5):  # 자루 끝
        p[cx - 2, cy + y] = ROD[0] + (255,)
        p[cx - 1, cy + y] = ROD[3] + (255,)
        p[cx, cy + y] = ROD[1] + (255,)
        p[cx + 1, cy + y] = ROD[0] + (255,)
    for y in range(-2, 3):  # 허브 (가로 쇠테)
        for x in range(-half - 1, half + 2):
            if abs(y) == 2 or abs(x) == half + 1:
                c = ROD[0]
            else:
                c = ROD[3] if y == -1 and x < 0 else ROD[2] if y <= 0 else ROD[1]
            p[cx + x, cy + y] = c + (255,)
    p[cx - half + 1, cy - 1] = (195, 149, 124, 255)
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
    axe.alpha_composite(head, (round(31.5 - head.width / 2), AXE_BLADE_TOP))  # 자루(30~33열) 가운데
    axe.save(os.path.join(OUT, 'axe.png'))
    print('traps ->', OUT)


if __name__ == '__main__':
    main()
