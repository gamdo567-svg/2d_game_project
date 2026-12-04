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
import random
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
from game import config  # noqa: E402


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


# ---------------------------------------------------------------------------
# 2026-12-04 사용자: 스테이지가 너무 작고 풀기·함정 피하기가 너무 쉬움 → 크기 약 3배, 갈림길·막다른 길 많이, 출구를 멀고 숨게,
# 함정을 겹쳐 배치, 방은 5개 그대로. 손으로 깎던 방(예전 room1~room5, git 기록)을 씨앗을 고정한 미로 생성기로 바꿈:
# - 칸 3개 = 미로 한 칸 (바닥 2 + 벽 1) → 통로 폭 2. 무작위 깊이 우선 미로(막다른 길이 많음)에 고리를 조금 더해 갈림길을 만듦.
# - 방(몬스터 방·테슬라 방·바위 미끄럼틀·최후의 전투장)은 미로 칸 여러 개를 터서 만듦.
# - 입구는 아래 벽, 출구는 위 벽에서 입구로부터 가장 먼 칸 (미로를 한참 돌아가야 닿음).
# - 함정: "어떤 길로 가도 지나야 하는 함정 구간 수"(check 와 같은 0-1 BFS)가 min_traps 가 될 때까지, 그 수가 가장 적은 길 위의
#   통로 이음목에 겹친 함정 묶음(가시 + 불길, 도끼 + 가시, 두 줄 도끼, 불길 + 화살 …)을 하나씩 더함.
# - 상자는 입구에서 먼 막다른 길 끝에, 그 막다른 길 들머리에도 함정 묶음 (보상을 지킴).
# 씨앗이 같으면 늘 같은 맵 (tests/test_stage.py 가 파일과 생성기 결과가 같은지 확인).

# 미로 한 칸 = 바닥 W + 벽 1. ~~3 (통로 폭 2)~~ → 4 (통로 폭 3, 2026-12-04 사용자: 좁은 골목이 쓸데없이 많음). 게임의 짝 함정 박자도 이 묶음을 씀
CELL = config.MAZE_CELL
W = CELL - 1  # 통로 폭


class Maze:
    """미로 칸 (i, j) 의 바닥은 칸 (1+3i ~ 2+3i, 1+3j ~ 2+3j). 이웃 칸 사이 이음목은 벽 줄의 2칸."""

    def __init__(self, cw: int, ch: int, min_traps: int, seed: int) -> None:
        self.cw, self.ch = cw, ch
        self.rng = random.Random(seed)
        self.room = Room(CELL * cw + 1, CELL * ch + 1, min_traps)
        self.links: dict[tuple, set] = {(i, j): set() for i in range(cw) for j in range(ch)}
        self.chambers: list[tuple[int, int, int, int]] = []  # (i0, j0, i1, j1) 칸 범위 (터진 방)
        self.trapped: set = set()  # 함정 묶음을 놓은 이음목 (a, b)
        self.removed: set = set()  # 막다른 길 정리로 메운 칸
        for i in range(cw):
            for j in range(ch):
                c, r = 1 + CELL * i, 1 + CELL * j
                self.room.carve(c, r, c + W - 1, r + W - 1)

    # ----- 칸 · 이음목 -----
    def neighbors(self, cell):
        i, j = cell
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (i + di, j + dj)
            if n in self.links:
                yield n

    def link(self, a, b) -> None:
        if b in self.links[a]:
            return
        self.links[a].add(b)
        self.links[b].add(a)
        for t in self.gap(a, b):
            self.room.g[t[1]][t[0]] = '.'

    @staticmethod
    def gap(a, b) -> list:
        """두 이웃 칸 사이 벽 줄의 W 칸."""
        (i, j), (k, l) = sorted((a, b))
        if j == l:  # 가로 이웃
            c = CELL * (i + 1)
            return [(c, 1 + CELL * j + n) for n in range(W)]
        r = CELL * (j + 1)
        return [(1 + CELL * i + n, r) for n in range(W)]

    def in_chamber(self, cell) -> bool:
        return any(i0 <= cell[0] <= i1 and j0 <= cell[1] <= j1 for i0, j0, i1, j1 in self.chambers)

    # ----- 만들기 -----
    def carve_maze(self, start) -> None:
        """무작위 깊이 우선: 막다른 길이 많은 미로."""
        seen, stack = {start}, [start]
        while stack:
            cur = stack[-1]
            options = [n for n in self.neighbors(cur) if n not in seen]
            if not options:
                stack.pop()
                continue
            nxt = self.rng.choice(options)
            self.link(cur, nxt)
            seen.add(nxt)
            stack.append(nxt)

    def unlink(self, a, b) -> None:
        self.links[a].discard(b)
        self.links[b].discard(a)
        for t in self.gap(a, b):
            self.room.g[t[1]][t[0]] = '#'

    def remove_cell(self, cell) -> None:
        """칸을 없앰 (이음목을 막고 바닥을 벽으로 메움)."""
        for n in list(self.links[cell]):
            self.unlink(cell, n)
        i, j = cell
        for r in range(1 + CELL * j, 1 + CELL * j + W):
            for c in range(1 + CELL * i, 1 + CELL * i + W):
                self.room.g[r][c] = '#'
        self.removed.add(cell)

    def prune(self, keep: int, braid: float, protect=()) -> None:
        """막다른 길 정리 (2026-12-04 사용자: 쓸모없는 길이 너무 많음): 막다른 칸이 keep 개가 될 때까지, braid 확률로 옆 칸과 이어
        고리 길로 만들고 아니면 그 칸을 메워 없앰 (곁가지가 통째로 사라짐). 방 칸·protect 칸은 건드리지 않음."""
        while True:
            ends = [c for c, ls in self.links.items() if len(ls) == 1 and c not in self.removed
                    and not self.in_chamber(c) and c not in protect]
            if len(ends) <= keep:
                return
            cell = self.rng.choice(sorted(ends))
            others = [n for n in self.neighbors(cell) if n not in self.links[cell] and n not in self.removed]
            if others and self.rng.random() < braid:
                self.link(cell, self.rng.choice(others))
            else:
                self.remove_cell(cell)

    def add_loops(self, fraction: float) -> None:
        """막힌 이웃 벽 일부를 터서 고리 길(갈림길)을 만듦. 막다른 길은 그대로 남게 막다른 칸은 건드리지 않음."""
        walls = [(a, b) for a in self.links for b in self.neighbors(a) if a < b and b not in self.links[a]
                 and len(self.links[a]) > 1 and len(self.links[b]) > 1]
        self.rng.shuffle(walls)
        for a, b in walls[:int(len(walls) * fraction)]:
            self.link(a, b)

    def open_chamber(self, i0: int, j0: int, i1: int, j1: int) -> None:
        """칸 (i0, j0) ~ (i1, j1) 을 한 방으로 틈 (안의 벽·기둥 자리를 모두 바닥으로, 메운 칸이면 다시 팜)."""
        for i in range(i0, i1 + 1):
            for j in range(j0, j1 + 1):
                if (i, j) in self.removed:
                    self.removed.discard((i, j))
                    c, r = 1 + CELL * i, 1 + CELL * j
                    self.room.carve(c, r, c + W - 1, r + W - 1)
                if i < i1:
                    self.link((i, j), (i + 1, j))
                if j < j1:
                    self.link((i, j), (i, j + 1))
                if i < i1 and j < j1:
                    self.room.g[CELL * (j + 1)][CELL * (i + 1)] = '.'
        self.chambers.append((i0, j0, i1, j1))

    def chamber_rect(self, ch) -> tuple[int, int, int, int]:
        i0, j0, i1, j1 = ch
        return 1 + CELL * i0, 1 + CELL * j0, W + CELL * i1, W + CELL * j1

    def distances(self, start) -> dict:
        dist, queue = {start: 0}, deque([start])
        while queue:
            cur = queue.popleft()
            for n in self.links[cur]:
                if n not in dist:
                    dist[n] = dist[cur] + 1
                    queue.append(n)
        return dist

    def doors(self, entry_i: int) -> tuple:
        """입구(아래 벽)와 출구(위 벽, 입구에서 가장 먼 맨 위 줄 칸)를 냄."""
        entry = (entry_i, 0)
        self.room.put(1 + CELL * entry_i + W // 2, 0, '<')
        dist = self.distances(entry)
        top = [(i, self.ch - 1) for i in range(self.cw) if not self.in_chamber((i, self.ch - 1)) and (i, self.ch - 1) in dist]
        exit_cell = max(top, key=lambda c: (dist.get(c, -1), c))
        self.room.put(1 + CELL * exit_cell[0] + W // 2, self.room.h - 1, '>')
        return entry, exit_cell

    def dead_ends(self) -> list:
        return [c for c, ls in self.links.items() if len(ls) == 1 and not self.in_chamber(c)]

    # ----- 함정 -----
    def _wall_trap_ok(self, c: int, r: int, d) -> bool:
        """벽 칸 (c, r) 에 박은 함정이 d 쪽으로 쏘는지 (게임과 같은 open_direction)."""
        from game.combat.traps import open_direction
        g = self.room.g
        if not (0 < c < self.room.w - 1 and 0 < r < self.room.h - 1) or g[r][c] != '#':
            return False
        is_wall = lambda cc, rr: not (0 <= cc < self.room.w and 0 <= rr < self.room.h) or g[rr][cc] in WALLISH  # noqa: E731
        return open_direction(c, r, is_wall) == d

    def place_combo(self, a, b) -> bool:
        """이음목 a-b 에 겹친 함정 묶음 하나 (가능한 것 중 무작위). 놓았으면 True."""
        g = self.room.g
        (i, j), (k, l) = sorted((a, b))
        horizontal = j == l  # 가로로 지나가는 통로 (함정 줄은 세로)
        if horizontal:
            x = CELL * (i + 1)
            lanes = [x - 1, x, x + 1]  # 지나가는 쪽으로 세 줄
            across = [1 + CELL * j + n for n in range(W)]
            cross = lambda p, q: (p, q)  # noqa: E731  (지나가는 쪽 p, 가로지르는 쪽 q) → 칸
            side_walls = [(across[-1] + 1, (0, -1)), (across[0] - 1, (0, 1))]  # 위 벽은 아래로, 아래 벽은 위로 쏨
        else:
            y = CELL * (j + 1)
            lanes = [y - 1, y, y + 1]
            across = [1 + CELL * i + n for n in range(W)]
            cross = lambda p, q: (q, p)  # noqa: E731
            side_walls = [(across[-1] + 1, (-1, 0)), (across[0] - 1, (1, 0))]
        tiles = [cross(p, q) for p in lanes for q in across]
        if any(g[r][c] != '.' for c, r in tiles):
            return False

        def wall_trap(p, ch):
            for q, d in self.rng.sample(side_walls, 2):
                c, r = cross(p, q)
                if self._wall_trap_ok(c, r, d):
                    return (c, r, ch)
            return None

        recipes = []
        mid = lanes[1]
        # ① 가시 바닥 + 가운데 줄 불길
        f = wall_trap(mid, 'F')
        if f:
            recipes.append([t + ('^',) for t in tiles] + [f])
        # ② 도끼 + 양옆 가시 (가로 통로: 도끼가 위아래로 쓸며 통로를 가로지름)
        if horizontal:
            recipes.append([cross(mid, across[0]) + ('A',)] + [cross(p, q) + ('^',) for p in (lanes[0], lanes[2])
                                                               for q in across])
        else:  # 세로 통로: 줄마다 도끼 (박자가 어긋나 번갈아 지나감)
            recipes.append([cross(mid, q) + ('A',) for q in across])
        # ③ 불길 두 줄 (앞뒤로 엇갈려) + 가운데 가시
        f0, f2 = wall_trap(lanes[0], 'F'), wall_trap(lanes[2], 'F')
        if f0 and f2:
            recipes.append([f0, f2] + [cross(mid, q) + ('^',) for q in across])
        # ④ 화살 + 불길
        ar = wall_trap(lanes[0], 'L')
        if ar and f2:
            recipes.append([ar, f2])
        # ⑤ 화살 두 줄 + 가시
        a2 = wall_trap(lanes[2], 'L')
        if ar and a2:
            recipes.append([ar, a2] + [cross(mid, q) + ('^',) for q in across])
        # 함정 3차 (2026-12-04 사용자: 함정 종류를 더): ⑥ 천장 블록 둘 + 가시 / ⑦ 무너지는 바닥 + 불길 / ⑧ 두 줄 톱날 / ⑨ 블록 + 무너지는 바닥
        recipes.append([cross(mid, q) + ('X',) for q in across] + [cross(lanes[2], q) + ('^',) for q in across])
        crumble = [t + ('V',) for t in tiles]
        recipes.append(crumble + ([f] if f else []))
        saws = [cross(mid, q) + ('Z',) for q in across]
        if self._saw_ok(saws, horizontal):
            recipes.append(saws)
        recipes.append([cross(mid, q) + ('X',) for q in across] + [cross(p, q) + ('V',) for p in (lanes[0], lanes[2])
                                                                   for q in across])
        if not recipes:
            return False
        for c, r, ch in self.rng.choice(recipes):
            g[r][c] = ch
        self.trapped.add((a, b))
        return True

    def _saw_ok(self, saws, horizontal: bool) -> bool:
        """톱날 홈이 통로를 따라 (지나가는 쪽으로) 4칸 이상 곧게 이어지는지 (홈은 게임과 같은 saw_track)."""
        from game.combat.traps3 import saw_track
        g = self.room.g
        is_wall = lambda cc, rr: not (0 <= cc < self.room.w and 0 <= rr < self.room.h) or g[rr][cc] in WALLISH  # noqa: E731
        for c, r, _ in saws:
            along, lo, hi = saw_track(c, r, is_wall)
            if along != horizontal or hi - lo < 3:
                return False
        return True

    def arrow_corridors(self, count: int) -> None:
        """긴 곧은 통로(미로 칸 4개 이상 곧게 이어짐) 끝 벽에 화살 벽 두 줄 — 통로를 따라 쏨 (2026-12-04 사용자: 화살도 늘림)."""
        runs = []
        for (i, j) in self.links:
            for di, dj in ((1, 0), (0, 1)):
                if (i - di, j - dj) in self.links.get((i, j), set()):
                    continue  # 이어진 줄의 처음 칸에서만 셈
                cells = [(i, j)]
                while (cells[-1][0] + di, cells[-1][1] + dj) in self.links[cells[-1]]:
                    cells.append((cells[-1][0] + di, cells[-1][1] + dj))
                if len(cells) >= 4 and not any(self.in_chamber(c) for c in cells):
                    runs.append((cells, (di, dj)))
        self.rng.shuffle(runs)
        placed = 0
        for cells, (di, dj) in runs:
            if placed >= count:
                return
            for end, sign in ((cells[-1], 1), (cells[0], -1)):
                i, j = end
                if di:
                    c = CELL * (i + 1) if sign > 0 else CELL * i
                    spots = [(c, 1 + CELL * j + n) for n in range(W)]
                    d = (-sign, 0)
                else:
                    r = CELL * (j + 1) if sign > 0 else CELL * j
                    spots = [(1 + CELL * i + n, r) for n in range(W)]
                    d = (0, -sign)
                if all(self._wall_trap_ok(c, r, d) for c, r in spots):
                    for c, r in spots:
                        self.room.g[r][c] = 'L'
                    placed += 1
                    break

    def reachable(self) -> bool:
        """입구 → 출구가 이어지는지 (함정 무시, 벽·레일·소품만)."""
        tm_start = (self.entry_tile, 0)
        g = self.room.g
        seen, queue = {tm_start}, deque([tm_start])
        goal = (self.exit_tile, self.room.h - 1)
        while queue:
            c, r = queue.popleft()
            if (c, r) == goal:
                return True
            for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n = (c + dc, r + dr)
                if 0 <= n[0] < self.room.w and 0 <= n[1] < self.room.h and n not in seen and g[n[1]][n[0]] not in WALLISH:
                    seen.add(n)
                    queue.append(n)
        return False

    def free_rect(self, w: int, h: int, tries: int = 60):
        """다른 방과 한 칸 이상 떨어진 w × h 칸 자리 (입구·출구 줄은 피함). 없으면 None."""
        for _ in range(tries):
            i0 = self.rng.randint(1, self.cw - w - 1)
            j0 = self.rng.randint(1, self.ch - h - 2)
            rect = (i0, j0, i0 + w - 1, j0 + h - 1)
            if not any(not (rect[2] + 1 < a[0] or a[2] + 1 < rect[0] or rect[3] + 1 < a[1] or a[3] + 1 < rect[1])
                       for a in self.chambers):
                return rect
        return None

    def open_plain_rooms(self, count: int) -> None:
        """빈 넓은 방 (2026-12-04 사용자: 좁은 골목만 많음 → 넓은 곳과 통로가 번갈아). 가운데 기둥 몇 개."""
        for _ in range(count):
            rect = self.free_rect(self.rng.randint(2, 4), self.rng.randint(2, 3))
            if rect is None:
                return
            self.open_chamber(*rect)
            self.pillars(rect, self.rng.randint(0, 2))

    def extra_rooms(self, teslas: int, boulders: int) -> None:
        """테슬라 방·바위 미끄럼틀을 더 틈 (2026-12-04 사용자: 미로에 거의 안 나옴). 다른 방과 겹치지 않는 곳, 입구·출구 줄은 피함.
        레일이 옆 이음목을 막아 출구에 못 가게 되면 되돌림."""
        wants = ['tesla'] * teslas + ['boulder'] * boulders
        for kind in wants:
            for _ in range(40):
                w, h = (self.rng.randint(3, 5), self.rng.randint(2, 3)) if kind == 'tesla' else (2, self.rng.randint(4, 7))
                i0 = self.rng.randint(1, self.cw - w - 1)
                j0 = self.rng.randint(1, self.ch - h - 2)
                rect = (i0, j0, i0 + w - 1, j0 + h - 1)
                if any(not (rect[2] + 1 < a[0] or a[2] + 1 < rect[0] or rect[3] + 1 < a[1] or a[3] + 1 < rect[1])
                       for a in self.chambers):
                    continue
                saved = [row[:] for row in self.room.g]
                links = {k: set(v) for k, v in self.links.items()}
                removed = set(self.removed)
                self.open_chamber(*rect)
                ok = self.tesla_chamber(rect) if kind == 'tesla' else self.boulder_chute(rect)
                if ok and self.reachable():
                    break
                self.room.g, self.links, self.removed = saved, links, removed
                self.chambers.pop()

    def route(self, start, goal) -> tuple[int, list]:
        """check 와 같은 0-1 BFS: (지나야 하는 함정 구간 수, 그 길의 칸들)."""
        dist, prev = trap_bfs(self.room, start)
        if goal not in dist:
            return -1, []
        path, cur = [], goal
        while cur is not None:
            path.append(cur)
            cur = prev.get(cur)
        return dist[goal], path[::-1]

    def tile_cell(self, t):
        c, r = t
        if c % CELL == 0 or r % CELL == 0:
            return None
        return (c - 1) // CELL, (r - 1) // CELL

    def fill_traps(self, start, goal, budget: int = 80) -> None:
        """어떤 길로 가도 min_traps 구간은 지나도록, 가장 쉬운 길 위 이음목에 함정 묶음을 더함."""
        for _ in range(budget):
            n, path = self.route(start, goal)
            if n < 0:
                raise RuntimeError('출구에 못 감')
            if n >= self.room.min_traps:
                return
            cells = []
            for t in path:
                cell = self.tile_cell(t)
                if cell is not None and (not cells or cells[-1] != cell):
                    cells.append(cell)
            pairs = [(a, b) for a, b in zip(cells, cells[1:]) if b in self.links[a]
                     and not self.in_chamber(a) and not self.in_chamber(b)
                     and (a, b) not in self.trapped and (b, a) not in self.trapped]
            # 입구·출구 바로 앞은 비워 둠 (들어서자마자 맞지 않게), 이미 함정 가까이는 피함
            pairs = [p for p in pairs if not self._near_trap(p)] or pairs
            self.rng.shuffle(pairs)
            if not any(self.place_combo(a, b) for a, b in pairs[:12]):
                raise RuntimeError(f'함정 둘 곳이 없음 ({n}/{self.room.min_traps})')
        raise RuntimeError('함정 채우기 실패')

    def _near_trap(self, pair) -> bool:
        a, b = pair
        for x, y in self.trapped:
            for u in (a, b):
                for v in (x, y):
                    if abs(u[0] - v[0]) + abs(u[1] - v[1]) <= 1:
                        return True
        return False

    def sprinkle(self, density: float) -> None:
        """미로 곳곳(곁길·막다른 길 포함)에 함정 묶음을 더 뿌림 (2026-12-04 사용자: 맵 크기·길에 비해 함정이 너무 적음).
        통로 이음목의 density 비율이 될 때까지, 이미 놓은 묶음과 붙지 않게."""
        pairs = [(a, b) for a in self.links for b in self.links[a] if a < b
                 and not self.in_chamber(a) and not self.in_chamber(b) and a[1] > 0]
        target = int(len(pairs) * density)
        self.rng.shuffle(pairs)
        for a, b in pairs:
            if len(self.trapped) >= target:
                return
            if (a, b) in self.trapped or (b, a) in self.trapped or self._near_trap((a, b)):
                continue
            self.place_combo(a, b)

    def guard_dead_ends(self, cells: list) -> None:
        """막다른 길(상자) 들머리 이음목에 함정 묶음."""
        for cell in cells:
            (n,) = self.links[cell]
            if (cell, n) not in self.trapped and not self.in_chamber(n):
                self.place_combo(cell, n)

    # ----- 방 꾸미기 -----
    def tesla_chamber(self, ch) -> bool:
        """방 양옆 벽에 레일을 깔고 가운데 줄에 코일 한 쌍 (번개가 방을 위아래로 쓸고 지나감). 옆 벽 이음목은 레일로 막힘."""
        c0, r0, c1, r1 = self.chamber_rect(ch)
        g = self.room.g
        for c in (c0 - 1, c1 + 1):
            if c <= 0 or c >= self.room.w - 1:
                return False
        for r in range(r0, r1 + 1):
            g[r][c0 - 1] = '='
            g[r][c1 + 1] = '='
        mid = (r0 + r1) // 2
        g[mid][c0 - 1] = 'T'
        g[mid][c1 + 1] = 'T'
        return True

    def boulder_chute(self, ch) -> bool:
        """방 위 벽 가운데에 바위 구멍 (바위가 방을 세로로 굴러 내려옴), 바위 길 양옆 한 줄에는 가시 (겹친 함정)."""
        c0, r0, c1, r1 = self.chamber_rect(ch)
        mid = (c0 + c1) // 2
        g = self.room.g
        if g[r1 + 1][mid] != '#' or not self._wall_trap_ok(mid, r1 + 1, (0, -1)):
            return False
        g[r1 + 1][mid] = 'K'
        for r in range(r0 + 2, r1 - 1, 3):  # 비켜서는 줄에 드문드문 가시
            for c in (c0, c1):
                if g[r][c] == '.':
                    g[r][c] = '^'
        return True

    def pillars(self, ch, count: int) -> None:
        """방 안 기둥 자리에 기둥 몇 개 (막는 소품)."""
        i0, j0, i1, j1 = ch
        spots = [(CELL * (i + 1), CELL * (j + 1)) for i in range(i0, i1) for j in range(j0, j1)]
        self.rng.shuffle(spots)
        for c, r in spots[:count]:
            if self.room.g[r][c] == '.':
                self.room.g[r][c] = 'I'

    def place(self, ch, glyph: str, dx: int = 0, dy: int = 0) -> None:
        """방 가운데(에서 dx, dy)에 몬스터 글자."""
        c0, r0, c1, r1 = self.chamber_rect(ch)
        c, r = (c0 + c1) // 2 + dx, (r0 + r1) // 2 + dy
        size = {'S': (3, 3), 'G': (1, 2), 'H': (1, 2)}.get(glyph, (1, 1))
        for cc in range(c, c + size[0]):
            for rr in range(r, r + size[1]):
                assert self.room.g[rr][cc] == '.', (glyph, cc, rr, self.room.g[rr][cc])
        self.room.g[r][c] = glyph


WALLISH = set('#LFKT=IBCwx')  # 지나갈 수 없는 글자 (open_direction 검사용)


def generated(cw: int, ch: int, min_traps: int, seed: int, chambers: list, entry_i: int, plain: int = 4,
              keep_ends: int = 5) -> tuple:
    """미로 방 하나: 미로 → 고리 → 터진 방(몬스터·장치 방 + 빈 넓은 방 plain 개) → 막다른 길 정리 → 문.
    (Maze, 입구 칸, 출구 칸) 을 돌려줌 (방 꾸미기는 부른 쪽)."""
    m = Maze(cw, ch, min_traps, seed)
    m.carve_maze((entry_i, 0))
    m.add_loops(0.12)
    for rect in chambers:
        m.open_chamber(*rect)
    m.open_plain_rooms(plain)
    m.prune(keep_ends, braid=0.45, protect=[(entry_i, 0)])
    entry, exit_cell = m.doors(entry_i)
    m.entry_tile, m.exit_tile = 1 + CELL * entry[0] + W // 2, 1 + CELL * exit_cell[0] + W // 2
    return m, entry, exit_cell


def finish(m: Maze, entry, exit_cell, chests: int = 3, density: float = 0.25, teslas: int = 1, boulders: int = 1,
           arrows: int = 6) -> Room:
    """상자(입구에서 먼 막다른 길 끝, 나무 → 철 순) + 그 들머리 함정, 그리고 가장 쉬운 길에 함정을 채움."""
    dist = m.distances(entry)
    ends = sorted((c for c in m.dead_ends() if c not in (entry, exit_cell) and c[1] > 0),
                  key=lambda c: (-dist.get(c, 0), c))
    picked = []
    for c in ends:
        if all(abs(c[0] - p[0]) + abs(c[1] - p[1]) > 6 for p in picked):
            picked.append(c)
        if len(picked) == chests:
            break
    for k, (i, j) in enumerate(picked):
        m.room.put(1 + CELL * i, 1 + CELL * j, 'x' if k == 0 else 'w')
    m.extra_rooms(teslas, boulders)
    m.arrow_corridors(arrows)
    m.guard_dead_ends(picked)
    start = (m.entry_tile, 0)
    goal = (m.exit_tile, m.room.h - 1)
    m.fill_traps(start, goal)
    m.sprinkle(density)
    return m.room


def room1() -> Room:
    """1-1 입구 미궁 (69×49, 통로 폭 3): 미로 + 곡괭이꾼 방 둘 + 빈 넓은 방. 출구는 위 벽 먼 곳."""
    m, entry, ex = generated(17, 12, 11, seed=1101, chambers=[(2, 3, 4, 5), (11, 7, 14, 9)], entry_i=8, plain=3)
    m.place(m.chambers[0], 'M')
    m.place(m.chambers[1], 'M')
    for chb in m.chambers[:2]:
        m.pillars(chb, 2)
    return finish(m, entry, ex)


def room2() -> Room:
    """1-2 함정 회랑 (89×53, 몬스터 없음): 곳곳에 겹친 함정, 바위 미끄럼틀 둘, 테슬라 방 하나 (+ 더 놓는 장치 방)."""
    m, entry, ex = generated(22, 13, 21, seed=1202, chambers=[(6, 3, 7, 8), (15, 5, 16, 10), (9, 9, 12, 11)],
                             entry_i=2, plain=3)
    m.boulder_chute(m.chambers[0])
    m.boulder_chute(m.chambers[1])
    m.tesla_chamber(m.chambers[2])
    return finish(m, entry, ex, chests=4, density=0.35, teslas=1, boulders=1, arrows=10)  # 함정 회랑: 가장 촘촘히


def room3() -> Room:
    """1-3 수비대 막사 (77×53): 테슬라 방, 골렘 막사·방패병 막사(돌진할 만큼 넓게), 곡괭이꾼 방, 사이사이 미로와 함정."""
    m, entry, ex = generated(19, 13, 13, seed=1303,
                             chambers=[(7, 1, 10, 3), (1, 5, 5, 8), (13, 6, 17, 9), (8, 10, 10, 11)], entry_i=9, plain=3)
    m.tesla_chamber(m.chambers[0])
    m.place(m.chambers[1], 'G')
    m.place(m.chambers[2], 'H')
    m.place(m.chambers[3], 'M')
    for chb in m.chambers[1:4]:
        m.pillars(chb, 3)
    return finish(m, entry, ex)


def room4() -> Room:
    """1-4 균열 동굴 (89×57): 큰 거미 동굴, 테슬라 방, 바위 미끄럼틀, 곡괭이꾼 문지기 방."""
    m, entry, ex = generated(22, 14, 16, seed=1404,
                             chambers=[(8, 5, 12, 8), (1, 9, 5, 11), (18, 2, 19, 8), (14, 11, 17, 12)], entry_i=2, plain=3)
    m.place(m.chambers[0], 'S', -1, -1)
    m.pillars(m.chambers[0], 5)
    m.tesla_chamber(m.chambers[1])
    m.boulder_chute(m.chambers[2])
    m.place(m.chambers[3], 'M')
    return finish(m, entry, ex)


def room5() -> Room:
    """1-5 최후의 방 (73×49): 미로를 지나 위쪽 큰 전투장 (기둥, 양옆 벽 불길) — 골렘·거미·방패병·곡괭이꾼."""
    m, entry, ex = generated(18, 12, 11, seed=1505, chambers=[(5, 6, 12, 10), (1, 1, 3, 3), (14, 1, 16, 3)], entry_i=9, plain=3)
    arena = m.chambers[0]
    m.place(arena, 'G', -8, 0)
    m.place(arena, 'H', 8, 0)
    m.place(arena, 'S', -1, -6)
    m.place(arena, 'M', 0, 5)
    m.pillars(arena, 6)
    c0, r0, c1, r1 = m.chamber_rect(arena)
    for r in range(r0 + 2, r1 - 1, 4):  # 양옆 벽 불길 (안쪽으로)
        for c, d in ((c0 - 1, (1, 0)), (c1 + 1, (-1, 0))):
            if m._wall_trap_ok(c, r, d):
                m.room.put(c, r, 'F')
    return finish(m, entry, ex)


ROOMS = [room0, room1, room2, room3, room4, room5]  # stage1_0 … stage1_5
# 상자 (2026-12-04 사용자 요청: 상자 시스템 만들어 배치). 1-0 시험장만 손으로 놓고, 1-1 ~ 1-5 는 생성기가 먼 막다른 길 끝에 놓음
# (finish: 첫째는 철 x, 나머지는 나무 w). 놓는 칸은 바닥이어야 함.
CHESTS = {
    0: [(5, 6, 'w'), (14, 6, 'x')],     # 시험장: 하나씩
}


def trap_bfs(room: Room, start) -> tuple[dict, dict]:
    """함정 구간 0-1 BFS (check 와 같은 규칙): 칸 → 지나온 함정 구간 수, 칸 → 앞 칸."""
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
    from game.scenes.field_scene import FieldScene
    from game.world.tile_map import TileMap
    tm = TileMap.from_text(room.text())
    scene = FieldScene(tile_map=tm, respawn=False)
    groups: dict = {}
    zones = ([set(a.path) for a in scene.arrow_traps]
             + [set(f.tiles) for f in scene.flame_vents] + [set(b.path_area()) for b in scene.boulder_traps]
             + [set(a.tiles) for a in scene.axes]
             + [{t for k in range(p.lo, p.hi + 1) for t in p.line_tiles(k)} for p in scene.tesla_pairs])
    for i, tiles in enumerate(zones):
        for t in tiles:
            groups.setdefault(t, set()).add(i)
    zones2 = ([{c.tile} for c in scene.crushers] + [set(s.track) for s in scene.saws])  # 함정 3차 (2026-12-04)
    for i, tiles in enumerate(zones2):
        for t in tiles:
            groups.setdefault(t, set()).add(('t3', i))
    for s in scene.spikes:  # 붙어 있는 가시는 한 구간
        groups.setdefault((s.col, s.row), set()).add('spikes')
    for f in scene.crumbles:  # 붙어 있는 무너지는 바닥도 한 구간
        groups.setdefault(f.tile, set()).add('crumbles')
    body = set()
    for mo in scene.monsters:
        body |= mo.tiles
    dist, prev = {start: 0}, {start: None}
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
                prev[n] = cur
                if cost:
                    queue.append(n)
                else:
                    queue.appendleft(n)
    return dist, prev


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
    from game.world.tile_map import TileMap
    tm = TileMap.from_text(room.text())
    start = tm.player_start or tm.back_doors[0]
    goal = tm.next_doors[0]
    dist, _ = trap_bfs(room, start)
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
