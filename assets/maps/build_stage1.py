"""1스테이지 방 5개 글자 맵을 만든다 (2026-11-30).

사용자 지적(같은 날): 미로 같지 않고 함정을 피해 다 지나갈 수 있음 → 벽으로 가득 채운 판에서 통로·방을 깎아 내고,
함정은 통로 폭 전체를 덮는 길목에 둔다. check() 가 함정마다 그 위험 칸을 막았을 때 입구에서 출구로 못 가는지(= 피해 갈 수 없는지) 검사한다.
몬스터가 있는 방은 몬스터를 다 잡아야 출구가 열린다 (game/scenes/stage.py).

좌표는 게임과 같이 (col, row), row 0 이 맨 아래. 출력: assets/maps/stage1_<n>.txt
실행: python assets/maps/build_stage1.py
"""
from __future__ import annotations

import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))


class Room:
    def __init__(self, w: int, h: int) -> None:
        self.w, self.h = w, h
        self.g = [['#'] * w for _ in range(h)]  # g[row][col]
        self.must: list[str] = []  # 피해 갈 수 없어야 하는 함정 이름 (검사용)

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


def room1() -> Room:
    """1-1 입구 (26×16): 아래 복도(가시) → 오른쪽 굴(옆에서 화살) → 위 복도(갈림길 막다른 굴에 허수아비) → 곡괭이꾼 방 → 위 출구."""
    m = Room(26, 16)
    m.carve(1, 1, 20, 2)          # 아래 복도 (2칸 높이)
    m.fill(8, 1, 10, 2, '^')      # 가시가 복도를 가로막음
    m.carve(21, 1, 23, 7)         # 오른쪽 굴 (3칸 폭, 위로)
    m.put(24, 5, 'L')             # 오른쪽 벽 화살 → 굴을 가로질러 왼쪽으로
    m.carve(2, 8, 23, 9)          # 위 복도 (왼쪽으로)
    m.carve(14, 10, 15, 13)       # 막다른 굴 (허수아비)
    m.put(14, 13, 'D')
    m.carve(2, 10, 2, 10)         # 곡괭이꾼 방 입구 (1칸)
    m.carve(1, 11, 11, 14)        # 곡괭이꾼 방
    m.put(8, 13, 'M')
    m.carve(4, 3, 5, 6)           # 막다른 갈림길 (아래 복도에서 위로)
    m.carve(6, 6, 12, 6)
    m.carve(17, 3, 18, 5)         # 막다른 갈림길 (가시 너머)
    m.carve(19, 10, 23, 10)       # 위 복도에서 갈라지는 막다른 굴
    m.carve(23, 11, 23, 14)
    m.carve(18, 14, 22, 14)
    m.put(6, 15, '>')
    m.put(2, 1, 'P')
    m.must = ['spikes', 'arrows']
    return m


def room2() -> Room:
    """1-2 함정 회랑 (40×18, 몬스터 없음): 복도(불길 2) → 3칸 굴(압력판 → 굴러오는 바위) → 복도(가시) → 1칸 굴(도끼)
    → 아래 복도 → 오른쪽 2칸 굴(옆 벽 화살 2) → 위 복도(가시) → 출구."""
    m = Room(40, 18)
    m.put(2, 0, '<')
    m.carve(1, 1, 4, 3)            # 들어온 자리
    m.carve(5, 2, 16, 3)           # 복도 (2칸 높이)
    m.put(9, 4, 'F')               # 위 벽 불길 → 아래로 복도 전체
    m.put(13, 4, 'F')
    m.carve(17, 2, 19, 12)         # 3칸 굴 (위로)
    m.put(18, 13, 'K')             # 굴 꼭대기 바위 구멍 → 아래로 굴러옴
    m.fill(17, 4, 19, 4, 'O')      # 굴 폭 전체에 압력판 (밟지 않고는 못 올라감)
    m.carve(20, 11, 31, 12)        # 오른쪽 복도
    m.fill(24, 11, 26, 12, '^')
    m.carve(32, 3, 32, 12)         # 1칸 굴 (아래로) — 도끼가 쓸고 지나감
    m.put(32, 8, 'A')
    m.carve(33, 3, 38, 4)          # 아래 복도 (오른쪽으로)
    m.carve(37, 5, 38, 14)         # 오른쪽 2칸 굴 (위로)
    m.put(39, 8, 'L')              # 오른쪽 바깥 벽 화살 → 굴을 가로질러 왼쪽으로
    m.put(39, 12, 'L')
    m.carve(20, 15, 38, 16)        # 위 복도 (왼쪽으로)
    m.carve(37, 15, 38, 15)
    m.fill(28, 15, 30, 16, '^')
    m.carve(6, 4, 7, 7)            # 첫 복도에서 위로 갈라지는 막다른 방
    m.carve(3, 8, 12, 10)
    m.fill(9, 9, 10, 9, '^')
    m.carve(27, 6, 28, 10)         # 오른쪽 복도에서 아래로 갈라지는 막다른 굴
    m.carve(22, 6, 26, 7)
    m.carve(34, 1, 36, 2)          # 아래 복도 밑 막다른 굴
    m.carve(4, 15, 19, 16)         # 출구를 지나 왼쪽으로 이어지는 막다른 복도
    m.carve(4, 12, 5, 14)
    m.put(21, 17, '>')
    m.must = ['flames', 'boulder', 'spikes', 'axe', 'arrows']
    return m


def room3() -> Room:
    """1-3 수비대 (32×22): 입구 홀 → 위아래로 쓰는 테슬라 번개 띠를 건너야 함 → 왼쪽(골렘)·오른쪽(방패병) 방으로 갈림
    → 각각 가시·화살 길로 위 방(곡괭이꾼) → 출구. 몬스터를 다 잡아야 출구가 열림."""
    m = Room(32, 22)
    m.put(16, 0, '<')
    m.carve(14, 1, 18, 3)          # 입구 홀
    m.carve(10, 4, 22, 9)          # 테슬라 구역 (번개가 위아래로 쓸고 지나감)
    for r in range(4, 10):
        m.put(9, r, '=')
        m.put(23, r, '=')
    m.put(9, 6, 'T')
    m.put(23, 6, 'T')
    m.carve(11, 10, 11, 10)        # 왼쪽 갈림길
    m.carve(21, 10, 21, 10)        # 오른쪽 갈림길
    m.carve(2, 11, 12, 16)         # 골렘 방
    m.put(6, 13, 'G')
    m.put(4, 15, 'I')
    m.carve(20, 11, 30, 16)        # 방패병 방
    m.put(25, 13, 'H')
    m.put(28, 15, 'I')
    m.carve(3, 17, 4, 19)          # 왼쪽 길 (가시)
    m.fill(3, 18, 4, 18, '^')
    m.carve(5, 19, 9, 19)
    m.carve(28, 17, 29, 19)        # 오른쪽 길 (화살)
    m.put(30, 18, 'L')
    m.carve(23, 19, 27, 19)
    m.carve(10, 18, 22, 20)        # 위 방
    m.put(16, 19, 'M')
    m.carve(1, 2, 12, 2)           # 입구 홀 양옆 막다른 복도
    m.carve(13, 2, 13, 2)
    m.carve(19, 2, 30, 2)
    m.carve(1, 3, 1, 9)            # 왼쪽 끝에서 위로 (막다른 굴)
    m.carve(30, 3, 30, 9)
    m.put(16, 21, '>')
    m.must = ['tesla']
    return m


def room4() -> Room:
    """1-4 균열 (38×24): 복도(위 벽 화살 2) → 3칸 굴(옆 벽 불길 2) → 거미 굴 → 서쪽 테슬라 방(좌우로 쓰는 번개)
    → 왼쪽 굴 → 위 복도(불길 2·곡괭이꾼) → 출구."""
    m = Room(38, 24)
    m.put(3, 0, '<')
    m.carve(1, 1, 5, 3)            # 들어온 자리
    m.carve(6, 2, 20, 3)           # 복도
    m.put(12, 4, 'L')              # 위 벽 화살 → 아래로 복도를 가로지름
    m.put(17, 4, 'L')
    m.carve(21, 2, 23, 9)          # 3칸 굴 (위로)
    m.put(20, 6, 'F')              # 왼쪽 벽 불길 → 오른쪽으로 굴 전체
    m.put(24, 8, 'F')              # 오른쪽 벽 불길 → 왼쪽으로
    m.carve(18, 10, 32, 17)        # 거미 굴
    m.put(24, 12, 'S')
    m.put(30, 16, 'C')
    m.carve(16, 15, 17, 16)        # 테슬라 방 입구
    m.carve(4, 13, 15, 18)         # 테슬라 방 (번개가 좌우로 쓸고 지나감)
    for c in range(4, 16):
        m.put(c, 12, '=')
        m.put(c, 19, '=')
    m.put(9, 12, 'T')
    m.put(9, 19, 'T')
    m.carve(2, 15, 3, 16)          # 테슬라 방 출구 (서쪽)
    m.carve(2, 17, 3, 20)          # 왼쪽 굴 (위로)
    m.carve(2, 21, 20, 22)         # 위 복도 (동쪽으로)
    m.put(8, 23, 'F')              # 위 벽 불길 → 아래로 복도 전체
    m.put(15, 23, 'F')
    m.put(12, 21, 'M')
    m.carve(8, 4, 9, 8)            # 복도에서 위로 갈라지는 막다른 방
    m.carve(5, 8, 14, 10)
    m.carve(33, 12, 36, 12)        # 거미 굴 동쪽 막다른 굴
    m.carve(36, 3, 36, 11)
    m.carve(26, 3, 35, 3)
    m.carve(21, 18, 21, 19)        # 거미 굴 북쪽 갈림길 → 위 복도 끝 막다른 방 (위 복도와는 벽으로 막힘)
    m.carve(22, 19, 34, 20)
    m.carve(24, 21, 36, 22)
    m.put(20, 23, '>')
    m.must = ['arrows', 'flames', 'tesla']
    return m


def room5() -> Room:
    """1-5 최후의 방 (30×20): 가시 길목 → 큰 전투 방 (골렘·거미·방패병·곡괭이꾼, 기둥). 다 잡으면 위 출구가 열림."""
    m = Room(30, 20)
    m.put(15, 0, '<')
    m.carve(14, 1, 16, 1)
    m.carve(17, 1, 24, 2)          # 구불구불한 길목
    m.carve(23, 3, 24, 3)
    m.fill(19, 1, 21, 2, '^')
    m.carve(2, 4, 27, 17)
    for c, r in ((6, 8), (23, 8), (6, 14), (23, 14)):
        m.put(c, r, 'I')
    m.put(8, 12, 'G')
    m.put(21, 12, 'H')
    m.put(13, 9, 'S')
    m.put(20, 6, 'M')
    m.carve(15, 18, 15, 18)
    m.put(15, 19, '>')
    m.must = ['spikes']
    return m


ROOMS = [room1, room2, room3, room4, room5]


def check(index: int, room: Room) -> list[str]:
    """입구에서 출구로 이어지는지, must 함정마다 그 위험 칸을 막으면 출구에 못 가는지 (= 피해 갈 수 없음)."""
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
    from game.scenes.field_scene import FieldScene
    from game.world.tile_map import TileMap
    tm = TileMap.from_text(room.text())
    scene = FieldScene(tile_map=tm, respawn=False)
    start = tm.player_start or tm.back_doors[0]
    goal = tm.next_doors[0]

    def reach(blocked: set) -> bool:
        seen, queue = {start}, deque([start])
        while queue:
            c, r = queue.popleft()
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c + dc, r + dr)
                if n in seen or n in blocked or not tm.in_bounds(*n) or tm.is_wall(*n):
                    continue
                if any(n in mo.tiles for mo in scene.monsters):
                    continue
                seen.add(n)
                queue.append(n)
        return goal in seen

    problems = []
    if not reach(set()):
        problems.append('출구에 못 감')
    danger = {
        'spikes': [{(s.col, s.row) for s in scene.spikes}],
        'arrows': [set(a.path) for a in scene.arrow_traps],
        'flames': [set(f.tiles) for f in scene.flame_vents],
        'boulder': [set(b.path_area()) for b in scene.boulder_traps],
        'axe': [set(a.tiles) for a in scene.axes],
        'tesla': [{t for k in range(p.lo, p.hi + 1) for t in p.line_tiles(k)} for p in scene.tesla_pairs],
    }
    for name in room.must:
        sets = danger[name]
        if not sets:
            problems.append(f'{name} 없음')
        for i, tiles in enumerate(sets):
            if reach(tiles):
                problems.append(f'{name}[{i}] 피해 갈 수 있음')
    return problems


def main() -> None:
    ok = True
    for i, make in enumerate(ROOMS, 1):
        room = make()
        problems = check(i, room)
        print(f'stage1_{i}', f'{room.w}x{room.h}', 'OK' if not problems else problems)
        ok &= not problems
        with open(os.path.join(HERE, f'stage1_{i}.txt'), 'w', encoding='utf-8', newline='\n') as fp:
            fp.write(room.text())
    if not ok:
        sys.exit(1)


if __name__ == '__main__':
    main()
