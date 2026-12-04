"""1스테이지 방 5개 글자 맵을 만든다 (2026-11-30).

사용자 지적 (같은 날 두 번):
1) 미로 같지 않고 함정을 피해 다 지나갈 수 있음 → 벽으로 가득 채운 판에서 통로·방을 깎아 내고 함정은 통로 폭 전체를 덮는 길목에.
2) 그래도 맵이 어설프고 함정 배치가 별로, 좀비고처럼 → 좀비고 맵에서 가져온 원칙 (맵 자체를 따라 하지 않음):
   - 장소마다 성격이 있다 (입구 고리 복도·불길 통로·바위 경사로·화살 갤러리·막사·동굴·전투장).
   - 블록을 빙 두르는 고리 길과 문이 둘인 방 → 길을 고를 수 있고 막다른 길만 있는 외길이 아님. 길마다 다른 함정.
   - 넓은 곳·좁은 곳이 번갈아 나오고, 함정 구간 사이에 쉼터, 바위 경사로 옆 비켜서는 홈처럼 함정을 읽고 피할 자리가 있다.
   - 함정은 줄지어 놓고 박자를 물결처럼 어긋나게 (game/config.py TRAP_WAVE) → 리듬을 읽고 지나감.
check() 는 입구에서 출구로 이어지는지, 어떤 길로 가도 함정 구간을 최소 min_traps 번은 지나야 하는지 (0-1 BFS) 검사한다.
몬스터가 있는 방은 몬스터를 다 잡아야 출구가 열린다 (game/scenes/stage.py).

1-0 은 함정·몬스터 없는 시험장 (2026-12-01).
좌표는 게임과 같이 (col, row), row 0 이 맨 아래. 출력: assets/maps/stage1_<n>.txt
실행: python assets/maps/build_stage1.py   (그다음 assets/concepts/pixellab/labyrinth/build_map_bg.py stage1_1 … 로 바탕 그림)
"""
from __future__ import annotations

import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))


class Room:
    def __init__(self, w: int, h: int, min_traps: int) -> None:
        self.w, self.h = w, h
        self.min_traps = min_traps  # 어떤 길로 가도 지나야 하는 함정 구간 수 (검사용)
        self.g = [['#'] * w for _ in range(h)]  # g[row][col]

    def carve(self, c0: int, r0: int, c1: int, r1: int) -> None:
        for r in range(min(r0, r1), max(r0, r1) + 1):
            for c in range(min(c0, c1), max(c0, c1) + 1):
                assert 0 < c < self.w - 1 and 0 < r < self.h - 1, (c, r)
                self.g[r][c] = '.'

    def put(self, c: int, r: int, ch: str) -> None:
        self.g[r][c] = ch

    def fill(self, c0: int, r0: int, c1: int, r1: int, ch: str) -> None:
        for r in range(min(r0, r1), max(r0, r1) + 1):
            for c in range(min(c0, c1), max(c0, c1) + 1):
                assert self.g[r][c] == '.', (c, r, self.g[r][c])
                self.g[r][c] = ch

    def text(self) -> str:
        return '\n'.join(''.join(self.g[r]) for r in range(self.h - 1, -1, -1)) + '\n'


def room0() -> Room:
    """1-0 시험장 (20×12, 2026-12-01 사용자 요청: 더미 하나만 있고 테스트할 수 있는 장소). 함정·몬스터 없음.
    아래에서 들어와 가운데 허수아비를 치고, 위 출구로 1-1 에 감 (몬스터가 없어 출구는 처음부터 열림)."""
    m = Room(20, 12, min_traps=0)
    m.carve(2, 1, 17, 9)               # 넓은 시험장
    m.put(9, 1, 'P')
    m.put(9, 6, 'D')                   # 허수아비 하나
    m.put(4, 8, 'I')                   # 네 귀퉁이 기둥
    m.put(15, 8, 'I')
    m.put(4, 3, 'I')
    m.put(15, 3, 'I')
    m.carve(9, 10, 9, 10)
    m.put(9, 11, '>')
    return m


def room1() -> Room:
    """1-1 입구 고리 복도 (28×20): 가운데 막힌 블록을 2칸 복도가 빙 두름. 위로 가는 길은 셋 —
    왼쪽 복도(가시 바닥) / 가운데 가시 방(엇갈려 솟는 가시) / 오른쪽 복도(옆 벽 화살 둘). 왼쪽 복도 옆 홈에 연습용 허수아비.
    위 복도에서 문 둘로 곡괭이꾼 방 → 출구."""
    m = Room(28, 20, min_traps=1)
    m.carve(10, 1, 17, 3)              # 들어온 홀
    m.put(13, 0, '<')                  # 1-0 시험장에서 들어옴 (2026-12-01)
    m.carve(4, 4, 23, 5)               # 고리: 아래
    m.carve(4, 4, 5, 14)               # 고리: 왼쪽
    m.carve(22, 4, 23, 14)             # 고리: 오른쪽
    m.carve(4, 13, 23, 14)             # 고리: 위
    m.fill(4, 9, 5, 10, '^')           # 왼쪽 길: 가시 바닥
    m.put(24, 8, 'L')                  # 오른쪽 길: 바깥 벽 화살 → 복도를 가로질러
    m.put(24, 11, 'L')
    m.carve(10, 7, 17, 11)             # 가운데 가시 방 (문 둘)
    m.carve(13, 6, 14, 6)
    m.carve(13, 12, 14, 12)
    m.fill(10, 8, 17, 10, '^')
    m.carve(1, 7, 2, 11)               # 허수아비 홈
    m.carve(3, 9, 3, 9)
    m.put(1, 10, 'D')
    m.carve(8, 15, 8, 15)              # 곡괭이꾼 방 문 둘
    m.carve(19, 15, 19, 15)
    m.carve(5, 16, 22, 18)             # 곡괭이꾼 방
    m.put(14, 17, 'M')
    m.put(10, 17, 'I')
    m.put(18, 17, 'I')
    m.put(14, 19, '>')
    return m


def room2() -> Room:
    """1-2 함정 회랑 (44×24, 몬스터 없음): 불길 통로(위 벽 분출구 다섯, 물결) → 쉼터 → 바위 경사로(3칸, 3초마다 바위가 굴러옴, 양옆 비켜서는 홈)
    → 꼭대기에서 갈림: 서쪽 도끼 다리 / 동쪽 화살 갤러리 → 북쪽 큰 복도에서 만나 가시 바닥을 지나 출구."""
    m = Room(44, 24, min_traps=6)
    m.put(3, 0, '<')
    m.carve(1, 1, 6, 4)                # 들어온 곳
    m.carve(7, 2, 22, 3)               # 불길 통로
    for c in (9, 12, 15, 18, 21):
        m.put(c, 4, 'F')
    m.carve(23, 1, 28, 6)              # 쉼터
    m.carve(24, 7, 26, 17)             # 바위 경사로
    m.put(25, 18, 'K')
    m.carve(23, 10, 23, 11)            # 비켜서는 홈 (바위가 지나가는 줄 밖)
    m.carve(27, 13, 27, 14)
    m.carve(15, 16, 23, 17)            # 서쪽: 도끼 다리로
    m.carve(15, 18, 15, 20)            # 1칸 다리 (도끼가 가로질러 흔들림)
    m.put(15, 19, 'A')
    m.carve(27, 16, 38, 17)            # 동쪽: 화살 갤러리
    for c in (29, 32, 35):
        m.put(c, 18, 'L')
    m.carve(37, 18, 38, 20)
    m.carve(4, 21, 40, 22)             # 북쪽 큰 복도
    m.fill(9, 21, 12, 22, '^')         # 가시 바닥 (엇갈려 솟음)
    m.carve(41, 19, 42, 22)            # 북동쪽 막다른 홈
    m.carve(1, 18, 3, 22)              # 북서쪽 출구 앞 방
    m.put(2, 23, '>')
    return m


def room3() -> Room:
    """1-3 수비대 막사 (34×24): 들어오면 가운데 홀을 위아래로 쓰는 테슬라 번개를 건너야 함. 홀 위 문 둘 → 왼쪽 막사(골렘)·
    오른쪽 막사(방패병, 돌진할 만큼 넓게) — 막사마다 문이 둘(홀·북쪽 복도). 북쪽 복도 양쪽 끝에 불길, 가운데 곡괭이꾼 방 → 출구."""
    m = Room(34, 24, min_traps=2)
    m.put(17, 0, '<')
    m.carve(15, 1, 19, 2)              # 들어온 곳
    m.carve(9, 3, 25, 10)              # 가운데 홀 (테슬라)
    for r in range(3, 11):
        m.put(8, r, '=')
        m.put(26, r, '=')
    m.put(8, 6, 'T')
    m.put(26, 6, 'T')
    m.carve(12, 11, 12, 11)            # 홀 → 막사 문
    m.carve(22, 11, 22, 11)
    m.carve(2, 12, 14, 17)             # 왼쪽 막사 (골렘)
    m.put(7, 14, 'G')
    m.put(3, 16, 'B')
    m.put(13, 13, 'C')
    m.carve(20, 12, 32, 17)            # 오른쪽 막사 (방패병)
    m.put(26, 14, 'H')
    m.put(31, 16, 'B')
    m.carve(4, 18, 4, 18)              # 막사 → 북쪽 복도 문
    m.carve(30, 18, 30, 18)
    m.carve(2, 19, 32, 20)             # 북쪽 복도
    m.put(7, 21, 'F')                  # 복도 위 벽 불길 (왼쪽 길·오른쪽 길에 하나씩)
    m.put(27, 21, 'F')
    m.carve(13, 21, 21, 22)            # 곡괭이꾼 방
    m.put(17, 21, 'M')
    m.put(17, 23, '>')
    return m


def room4() -> Room:
    """1-4 균열 동굴 (40×26): 남쪽 복도(위 벽 화살 넷, 물결) → 동쪽 굴(양옆 벽 불길) → 거미 동굴 (기둥, 동쪽 막다른 굴)
    → 서쪽 테슬라 방(번개가 좌우로 쓸고 지나감) → 서쪽 굴 → 북쪽 복도(위 벽 불길 셋) → 곡괭이꾼 문지기 방 → 출구."""
    m = Room(40, 26, min_traps=8)
    m.put(4, 0, '<')
    m.carve(2, 1, 7, 3)                # 들어온 곳
    m.carve(8, 2, 30, 3)               # 남쪽 복도
    for c in (11, 15, 19, 23):
        m.put(c, 4, 'L')
    m.carve(31, 2, 33, 10)             # 동쪽 굴
    m.put(30, 6, 'F')
    m.put(34, 8, 'F')
    m.carve(14, 11, 34, 19)            # 거미 동굴
    m.put(22, 14, 'S')
    for c, r in ((17, 17), (30, 13), (18, 12)):
        m.put(c, r, 'I')
    m.carve(35, 13, 38, 17)            # 동쪽 막다른 굴
    m.carve(13, 14, 13, 16)            # 동굴 → 테슬라 방
    m.carve(3, 11, 12, 19)             # 테슬라 방 (번개가 좌우로)
    for c in range(3, 13):
        m.put(c, 10, '=')
        m.put(c, 20, '=')
    m.put(7, 10, 'T')
    m.put(7, 20, 'T')
    m.carve(1, 14, 2, 21)              # 서쪽 굴
    m.carve(1, 22, 24, 23)             # 북쪽 복도
    for c in (8, 14, 20):
        m.put(c, 24, 'F')
    m.carve(25, 21, 33, 23)            # 문지기 방 (곡괭이꾼)
    m.put(30, 22, 'M')
    m.carve(30, 24, 30, 24)
    m.put(30, 25, '>')
    return m


def room5() -> Room:
    """1-5 최후의 방 (32×22): 구불구불한 가시 길목 → 큰 전투장 (기둥 넷, 양옆 벽 불길이 가운데 줄을 엇갈려 막음)
    골렘·거미·방패병·곡괭이꾼. 다 잡으면 위 출구가 열림."""
    m = Room(32, 22, min_traps=1)
    m.put(16, 0, '<')
    m.carve(15, 1, 17, 1)
    m.carve(18, 1, 25, 2)              # 구불구불한 길목
    m.carve(24, 3, 25, 3)
    m.fill(19, 1, 21, 2, '^')
    m.carve(2, 4, 29, 18)              # 전투장
    for c, r in ((7, 8), (24, 8), (7, 14), (24, 14)):
        m.put(c, r, 'I')
    m.put(1, 11, 'F')                  # 양옆 벽 불길
    m.put(30, 11, 'F')
    m.put(9, 12, 'G')
    m.put(22, 12, 'H')
    m.put(14, 9, 'S')
    m.put(20, 6, 'M')
    m.carve(16, 19, 16, 20)
    m.put(16, 21, '>')
    return m


ROOMS = [room0, room1, room2, room3, room4, room5]  # stage1_0 … stage1_5
# 상자 (2026-12-04 사용자 요청: 상자 시스템 만들어 배치). 방 번호 → [(칸, 줄, 글자)], w = 나무(포션 위주), x = 철(룬·검 하나는 꼭).
# 막다른 굴·쉼터·전투 방 구석에 두어 찾아가는 보상이 되게. 놓는 칸은 바닥이어야 함 (아래 main 이 확인).
CHESTS = {
    0: [(5, 6, 'w'), (14, 6, 'x')],     # 시험장: 하나씩
    1: [(1, 8, 'w'), (21, 17, 'x')],    # 허수아비 홈 안쪽 / 곡괭이꾼 방 구석
    2: [(42, 19, 'w'), (1, 21, 'x')],   # 화살 갤러리 끝 막다른 홈 / 출구 앞 굴
    3: [(32, 12, 'w'), (2, 12, 'x')],   # 방패병 막사 / 골렘 막사 구석
    4: [(3, 11, 'w'), (38, 17, 'x')],   # 테슬라 방 아래 구석 / 거미 동굴 오른쪽 끝
    5: [(29, 18, 'w'), (2, 18, 'x')],   # 최후의 방 위 양쪽 구석
}


def build(index: int) -> Room:
    """방 하나를 만들고 상자를 놓는다 (상자 칸은 바닥이어야 함)."""
    room = ROOMS[index]()
    for c, r, ch in CHESTS.get(index, []):
        assert room.g[r][c] == '.', (index, c, r, room.g[r][c])
        room.put(c, r, ch)
    return room


def check(index: int, room: Room) -> list[str]:
    """입구(또는 P) → 출구가 이어지는지, 어떤 길로 가도 함정 구간을 min_traps 번 이상 지나는지 (0-1 BFS:
    함정 위험 칸에 들어설 때 그 칸이 방금 있던 칸과 다른 함정이면 1)."""
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
    from game.scenes.field_scene import FieldScene
    from game.world.tile_map import TileMap
    tm = TileMap.from_text(room.text())
    scene = FieldScene(tile_map=tm, respawn=False)
    start = tm.player_start or tm.back_doors[0]
    goal = tm.next_doors[0]
    groups: dict = {}
    zones = ([set(a.path) for a in scene.arrow_traps]
             + [set(f.tiles) for f in scene.flame_vents] + [set(b.path_area()) for b in scene.boulder_traps]
             + [set(a.tiles) for a in scene.axes]
             + [{t for k in range(p.lo, p.hi + 1) for t in p.line_tiles(k)} for p in scene.tesla_pairs])
    for i, tiles in enumerate(zones):
        for t in tiles:
            groups.setdefault(t, set()).add(i)
    for s in scene.spikes:  # 붙어 있는 가시는 한 구간
        groups.setdefault((s.col, s.row), set()).add('spikes')
    body = set()
    for mo in scene.monsters:
        body |= mo.tiles
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        c, r = cur
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c + dc, r + dr)
            if not tm.in_bounds(*n) or tm.is_wall(*n) or n in body:
                continue
            cost = 1 if groups.get(n, set()) - groups.get(cur, set()) else 0
            d = dist[cur] + cost
            if d < dist.get(n, 1 << 30):
                dist[n] = d
                if cost:
                    queue.append(n)
                else:
                    queue.appendleft(n)
    problems = []
    if goal not in dist:
        problems.append('출구에 못 감')
    elif dist[goal] < room.min_traps:
        problems.append(f'함정을 {dist[goal]}번만 지나도 됨 (최소 {room.min_traps})')
    return problems


def main() -> None:
    ok = True
    for i, make in enumerate(ROOMS):
        room = build(i)
        problems = check(i, room)
        print(f'stage1_{i}', f'{room.w}x{room.h}', 'OK' if not problems else problems)
        ok &= not problems
        with open(os.path.join(HERE, f'stage1_{i}.txt'), 'w', encoding='utf-8', newline='\n') as fp:
            fp.write(room.text())
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
