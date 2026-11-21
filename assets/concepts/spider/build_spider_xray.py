"""균열 거미가 감전될 때 비치는 몸속 (2026-11-21 사용자: 감전당할 때 거미 내부도).

골렘처럼(assets/concepts/shock/build_shock_silhouettes.py) 검은 그림자 위에는 밝은 속, 흰 그림 위에는 진한 속을 겹친다.
지하 미궁의 돌 거미라 해골 대신:
- 균열 심장: 등껍질 가운데 갈라진 정동석(마름모 수정) 심장과 룬 고리
- 균열 핏줄: 심장에서 다리 뿌리 8곳·등껍질 가장자리로 돌판 틈을 따라 뻗는 빛줄기 (꺾이는 곳마다 마디)
- 실샘: 배 뒤쪽에 거미줄이 감긴 실타래 (소용돌이)
- 머리(정면·옆): 신경절에서 눈으로 이어지는 신경, 엄니 뒤 독샘 두 개
몸 모양(body_<방향>.png) 안쪽만 남긴다. 다리 속 뼈대는 게임이 다리를 그릴 때 함께 그린다 (spider_legs).
출력: assets/images/spider/xray_{south,north,east}_{light,dark}.png (서쪽은 east 를 뒤집어 씀),
      shock_{south,north,east}_{rim,charge}.png (골렘과 같은 전기 테두리·파랗게 달아오른 몸)
실행: python assets/concepts/spider/build_spider_xray.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', 'shock')))
import build_shock_silhouettes as shock  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'images', 'spider'))


def silk_sac(b, cx, cy, r, vertical=False):
    """실샘 (2026-11-21 사용자: 고리 안 소용돌이가 항문처럼 보임 → 실이 감긴 실타래로): 나란히 감긴 실 가닥 몇 줄이
    살짝 휘어 겹쳐 실뭉치 모양을 이루고, 가닥 사이사이 빛나는 실 방울. 둘레 고리 없음."""
    n = 5
    for k in range(n):
        off = (k - (n - 1) / 2) * 2.2
        half = r * math.sqrt(max(0.0, 1 - (off / (r * 1.05)) ** 2))
        pts = []
        for i in range(9):
            t = i / 8
            along = -half + 2 * half * t
            bend = math.sin(t * math.pi) * 1.2 * (1 if k % 2 else -1)
            pts.append((cx + off + bend, cy + along) if vertical else (cx + along, cy + off + bend))
        b.d.line(pts, fill=1, width=1)
    for k in range(3):
        a = k * 2.1 + 0.5
        b.d.rectangle([cx + math.cos(a) * r * 0.45, cy + math.sin(a) * r * 0.35,
                       cx + math.cos(a) * r * 0.45 + 1, cy + math.sin(a) * r * 0.35 + 1], fill=4)


def ganglion(b, cx, cy, eyes):
    """머리 신경절: 빛나는 마디에서 눈으로 신경."""
    for ex, ey in eyes:
        b.d.line([(cx, cy), (ex, ey)], fill=2, width=1)
        b.d.rectangle([ex - 1, ey - 1, ex, ey], fill=4)
    b.node(cx, cy, 3)


def venom(b, glands, mouth):
    """독샘: 엄니 뒤 작은 주머니 둘, 관이 입으로."""
    for gx, gy in glands:
        b.d.ellipse([gx - 2.5, gy - 2, gx + 2.5, gy + 2], fill=1)
        b.d.line([(gx, gy), mouth], fill=2, width=1)
        b.d.point([(gx, gy)], fill=4)


def veins(b, heart, sockets):
    """균열 핏줄: 심장에서 다리 뿌리로, 가운데쯤에서 한 번 꺾임 (돌판 틈을 따라)."""
    hx, hy = heart
    for sx, sy in sockets:
        mx = hx + (sx - hx) * 0.55 + (2 if sx > hx else -2)
        my = hy + (sy - hy) * 0.35
        b.circuit([(hx, hy), (mx, my), (sx, sy)], ticks=False)


def south(b):
    heart = (42, 24)
    veins(b, heart, [(14, 30), (20, 37), (22, 42), (26, 45), (70, 30), (64, 37), (62, 42), (58, 45)])
    b.circuit([heart, (42, 12), (42, 5)], ticks=False)  # 등 가운데 균열
    silk_sac(b, 42, 11, 6)
    b.heart(*heart, 5)
    ganglion(b, 42, 47, [(35, 45), (48, 45), (30, 43), (55, 43)])
    venom(b, [(37, 53), (48, 53)], (42, 56))


def north(b):
    heart = (42, 28)
    veins(b, heart, [(13, 34), (18, 41), (22, 45), (27, 48), (71, 34), (66, 41), (62, 45), (57, 48)])
    b.circuit([heart, (42, 14), (42, 7)], ticks=False)
    silk_sac(b, 42, 42, 7)  # 배 뒤쪽이 보는 사람 쪽
    b.heart(*heart, 5)


def east(b):
    heart = (40, 24)
    veins(b, heart, [(22, 38), (34, 41), (48, 40), (58, 36), (26, 12), (50, 10)])
    silk_sac(b, 14, 24, 7, vertical=True)  # 배 뒤쪽 (왼쪽)
    b.heart(*heart, 5)
    ganglion(b, 69, 38, [(74, 35), (70, 34), (79, 37)])
    venom(b, [(75, 44)], (80, 46))


def main():
    for view, fn in (('south', south), ('north', north), ('east', east)):
        src = os.path.join(OUT, f'body_{view}.png')
        b = shock.Bones(Image.open(src).size)
        fn(b)
        b.paint(src, shock.BONE_LIGHT, os.path.join(OUT, f'xray_{view}_light.png'), outline=False)
        b.paint(src, shock.BONE_DARK, os.path.join(OUT, f'xray_{view}_dark.png'), outline=False)
        shock.rim(src, os.path.join(OUT, f'shock_{view}_rim.png'))  # 감전 중 몸을 감싸 깜빡이는 전기 테두리
        shock.silhouette(src, os.path.join(OUT, f'shock_{view}_charge.png'), shock.CHARGE)  # 방전 직전 파랗게 달아오른 몸
    print('spider xray ->', OUT)


if __name__ == '__main__':
    main()
