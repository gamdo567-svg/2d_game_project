"""새 검 그림 2종 (2026-12-03 사용자 요청: 검 종류를 여러 개 만들어 인벤토리에서 장착, 외형 + 피해량).

낡은 검(build_old_sword.py)과 같은 규격: 56×10, 칼끝 오른쪽(0도), 손(주먹)이 그림 한가운데(28, 5).
칼날은 낡은 검과 같은 자리(31~51열)에 두어 검 속성 이펙트·찌르기 판정 그림이 그대로 맞게 한다.
- steel_sword 강철 장검: 푸른빛 도는 맑은 강철 칼날에 가운데 홈(풀러), 네모난 은색 가드, 검은 가죽 손잡이, 마름모 은 손잡이 끝.
- rift_sword 균열 검: 흑요석 칼날을 따라 빛나는 균열 하나가 흐름, 이 빠진 칼등, 흑요석 가드 가운데 호박 보석 (draw_rift).
사용: 저장소 루트에서 `python assets/concepts/weapons/build_new_swords.py` (뒤이어 build_back_sword.py 로 등에 멘 그림)
"""
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT_DIR = os.path.join(ROOT, 'assets', 'images', 'player', 'weapons')
WIDTH, HEIGHT = 56, 10
O = (0x16, 0x0F, 0x14)  # 외곽선 (낡은 검과 같음)

STEEL = {
    'L': (0xC9, 0xD3, 0xDD), 'W': (0xF2, 0xF6, 0xFA), 'M': (0xA0, 0xAC, 0xBA), 'D': (0x5C, 0x66, 0x78),
    'f': (0x74, 0x80, 0x94),  # 풀러(가운데 홈)
    'S': (0xB8, 0xBF, 0xCA), 's': (0x76, 0x7D, 0x8C), 'H': (0xEE, 0xF2, 0xF6),  # 은 가드
    'B': (0x3E, 0x2C, 0x2A), 'b': (0x24, 0x18, 0x1A),  # 검은 가죽
}
STEEL_STROKES = [
    # 칼날 31~49: 3행 밝은 면, 4행 풀러, 5행 어두운 날, 칼끝은 4행이 가장 길다
    (31, 48, 3, 'L'), (34, 38, 3, 'W'), (31, 49, 4, 'M'), (33, 45, 4, 'f'), (31, 48, 5, 'D'),
    (49, 50, 3, 'O'), (50, 50, 4, 'L'), (51, 51, 4, 'O'), (49, 50, 5, 'O'),
    (31, 48, 2, 'O'), (31, 49, 6, 'O'),
    # 네모난 은 가드 (29·30열, 1~8행)
    (30, 30, 1, 'H'), (30, 30, 2, 'S'), (30, 30, 3, 'S'), (30, 30, 4, 'H'), (30, 30, 5, 'S'), (30, 30, 6, 's'),
    (30, 30, 7, 's'), (30, 30, 8, 's'), (29, 29, 2, 'S'), (29, 29, 7, 's'),
    (30, 30, 0, 'O'), (30, 30, 9, 'O'), (29, 29, 0, 'O'), (29, 29, 1, 'O'), (29, 29, 3, 'O'), (29, 29, 6, 'O'),
    (29, 29, 8, 'O'), (29, 29, 9, 'O'), (31, 31, 0, 'O'), (31, 31, 1, 'O'), (31, 31, 7, 'O'), (31, 31, 8, 'O'),
    (31, 31, 9, 'O'),
] + [(x, x, 4, 'B' if x % 2 else 'b') for x in range(22, 29)] + [(x, x, 5, 'b' if x % 2 else 'B') for x in range(22, 29)] + [
    (22, 28, 3, 'O'), (22, 28, 6, 'O'),
    # 마름모 은 손잡이 끝 (18~21열)
    (20, 20, 3, 'S'), (19, 19, 4, 'S'), (20, 20, 4, 'H'), (21, 21, 4, 'S'), (19, 19, 5, 's'), (20, 20, 5, 'S'),
    (21, 21, 5, 's'), (20, 20, 6, 's'),
    (20, 20, 2, 'O'), (19, 19, 3, 'O'), (21, 21, 3, 'O'), (18, 18, 4, 'O'), (18, 18, 5, 'O'), (19, 19, 6, 'O'),
    (21, 21, 6, 'O'), (20, 20, 7, 'O'),
]

# 균열 검 (2026-12-04 사용자: 디자인이 너무 구림 → 다시): 흑요석 칼날 + 칼날을 따라 끊기지 않고 구불구불 흐르는 균열 하나.
# 균열은 가운데가 흰빛 → 노랑, 둘레로 호박 → 어두운 호박으로 식어 빛나 보이고, 칼등은 두 군데 이가 빠진 돌,
# 칼날 위쪽 빗면은 밝게·아래 날은 어둡게, 날끝 쪽에 반짝임. 가드는 앞으로 휜 흑요석 날개 가운데 호박 보석.
RIFT = {
    'K': (0x1C, 0x18, 0x22), 'D': (0x2B, 0x26, 0x33), 'M': (0x40, 0x3A, 0x49), 'L': (0x66, 0x5F, 0x72),
    'W': (0xA6, 0xA0, 0xB4),  # 흑요석 (가장 어두움 → 반짝임)
    'a': (0x6E, 0x34, 0x1A), 'A': (0xD6, 0x78, 0x26), 'Y': (0xFF, 0xC8, 0x5A), 'w': (0xFF, 0xF2, 0xC8),  # 균열 빛
    'G': (0x3A, 0x34, 0x42), 'g': (0x22, 0x1E, 0x28), 'h': (0x62, 0x5A, 0x6C),  # 가드
    'B': (0x52, 0x36, 0x2C), 'b': (0x30, 0x20, 0x1C),
}
# 칼날: 행마다 (끝 열) — 2~6행, 칼끝 50열(4행)로 비스듬히 모임. 칼등(1행) 이 빠진 열.
RIFT_BLADE_END = {2: 45, 3: 47, 4: 49, 5: 47, 6: 45}
RIFT_BLADE_BASE = {2: 'L', 3: 'M', 4: 'M', 5: 'D', 6: 'K'}
RIFT_CHIPS = (38, 43)
# 균열 가운데 줄 (x, y): 가드 옆에서 날끝 앞까지 구불구불, 'w' 는 가장 뜨거운 곳
# 균열 가운데 줄 (x, y, 색): 기본은 호박, Y·w 는 뜨거운 곳 (가드 쪽이 가장 뜨겁고 날끝으로 식음)
RIFT_CORE = [(32, 4, 'Y'), (33, 4, 'w'), (34, 3, 'Y'), (35, 3, 'A'), (36, 4, 'A'), (37, 4, 'Y'), (38, 4, 'A'),
             (39, 5, 'A'), (40, 5, 'Y'), (41, 4, 'A'), (42, 4, 'A'), (43, 3, 'Y'), (44, 4, 'A'), (45, 4, 'a')]
RIFT_BRANCH = [(40, 6, 'a'), (35, 2, 'a')]  # 잔금


def draw_rift() -> Image.Image:
    img = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    grid: dict[tuple[int, int], str] = {}
    for y, end in RIFT_BLADE_END.items():
        for x in range(31, end + 1):
            grid[(x, y)] = RIFT_BLADE_BASE[y]
    for x in (32, 33, 34):  # 가드 쪽 빗면 반짝임
        grid[(x, 2)] = 'W'
    grid[(46, 3)] = grid[(47, 3)] = 'L'
    grid[(48, 4)] = 'L'
    for x in (41, 42, 43):  # 아래 날 벼린 자리
        grid[(x, 6)] = 'D'
    grid[(49, 4)] = 'W'  # 날끝 반짝임
    # 균열: 1 픽셀 빛줄기, 가장 뜨거운 곳(w)만 위아래로 어두운 호박 번짐 (돌이 많이 보이게)
    core = {(x, y): c for x, y, c in RIFT_CORE}
    for (x, y), c in core.items():
        if c == 'w':
            for q in ((x, y - 1), (x, y + 1)):
                if q in grid and q not in core:
                    grid[q] = 'a'
    grid.update(core)
    for x, y, c in RIFT_BRANCH:
        grid[(x, y)] = c
    # 외곽선: 칼날 둘레 (이 빠진 칼등은 한 칸 안으로)
    blade = set(grid)
    for x in RIFT_CHIPS:
        grid.pop((x, 2), None)
        blade.discard((x, 2))
    outline = set()
    for (x, y) in blade:
        for dx, dy in ((0, -1), (0, 1), (1, 0), (1, -1), (1, 1)):
            q = (x + dx, y + dy)
            if q not in blade and q[0] >= 31:
                outline.add(q)
    for q in outline:
        grid[q] = 'O'
    # 가드: 앞으로 휜 흑요석 날개 + 가운데 호박 보석 (29·30열)
    guard = {
        (30, 0): 'O', (31, 0): 'O', (29, 1): 'O', (30, 1): 'h', (31, 1): 'O', (29, 2): 'O', (30, 2): 'G',
        (29, 3): 'O', (30, 3): 'A', (29, 4): 'G', (30, 4): 'w', (29, 5): 'G', (30, 5): 'Y', (29, 6): 'O', (30, 6): 'a',
        (29, 7): 'O', (30, 7): 'G', (29, 8): 'O', (30, 8): 'g', (31, 8): 'O', (30, 9): 'O', (31, 9): 'O',
        (31, 7): 'g', (32, 8): 'O',
    }
    grid.update(guard)
    # 손잡이 (22~28열, 4·5행): 감은 가죽
    for x in range(22, 29):
        grid[(x, 4)] = 'B' if x % 2 else 'b'
        grid[(x, 5)] = 'b' if x % 2 else 'B'
        grid[(x, 3)] = grid[(x, 6)] = 'O'
    # 손잡이 끝: 흑요석 마름모에 호박 점
    grid.update({(20, 3): 'h', (19, 4): 'G', (20, 4): 'A', (21, 4): 'G', (19, 5): 'g', (20, 5): 'G', (21, 5): 'g',
                 (20, 6): 'g', (20, 2): 'O', (19, 3): 'O', (21, 3): 'O', (18, 4): 'O', (18, 5): 'O', (19, 6): 'O',
                 (21, 6): 'O', (20, 7): 'O'})
    for (x, y), ch in grid.items():
        img.putpixel((x, y), (O if ch == 'O' else RIFT[ch]) + (255,))
    return img


SWORDS = {'steel_sword': lambda: draw(STEEL, STEEL_STROKES), 'rift_sword': draw_rift}


def draw(colors: dict, strokes: list) -> Image.Image:
    img = Image.new('RGBA', (WIDTH, HEIGHT), (0, 0, 0, 0))
    for x0, x1, y, ch in strokes:
        color = O if ch == 'O' else colors[ch]
        for x in range(x0, x1 + 1):
            img.putpixel((x, y), color + (255,))
    return img


def main() -> None:
    old = Image.open(os.path.join(OUT_DIR, 'old_sword.png')).convert('RGBA')
    sheet = Image.new('RGBA', (WIDTH, HEIGHT * 3 + 4), (0, 0, 0, 0))
    sheet.paste(old, (0, 0))
    for k, (name, build) in enumerate(SWORDS.items()):
        img = build()
        img.save(os.path.join(OUT_DIR, f'{name}.png'))
        sheet.paste(img, (0, (HEIGHT + 2) * (k + 1)))
    sheet.resize((sheet.width * 10, sheet.height * 10), Image.NEAREST).save(
        os.path.join(os.path.dirname(__file__), 'swords_x10.png'))


if __name__ == '__main__':
    main()
