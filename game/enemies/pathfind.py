"""몬스터 길찾기 (2026-12-04 사용자: 큰 미로에서 벽 너머 주인공을 쫓아오지 못하고 벽에 부딪혀 있음).

몬스터의 왼쪽 아래 칸(몸 기준 칸)을 옮겨 가며 너비 우선 탐색(BFS)으로 주인공에게 닿는 가장 짧은 길을 찾고, 그 첫걸음 방향을 준다.
몸 크기(width × height)는 can_place 가 확인한다 (몸 칸이 모두 비었는지). 주인공에게 닿음 = 주인공 칸이 몸을 한 칸 두른 범위 안.
탐색 칸 수는 max_nodes 로 묶어 큰 맵에서도 가볍게. 길이 없으면 None (부른 쪽이 예전처럼 곧장 다가감).
pico2d 를 import 하지 않는 순수 로직이다.
"""
from __future__ import annotations

import math
from collections import deque
from collections.abc import Callable

from game import config

Tile = tuple[int, int]
STEPS: tuple[Tile, ...] = ((1, 0), (-1, 0), (0, 1), (0, -1))


def reaches(anchor: Tile, size: tuple[int, int], target: Tile) -> bool:
    """몸(anchor 에서 size)을 한 칸 두른 범위에 target 이 드는지."""
    c, r = anchor
    w, h = size
    return c - 1 <= target[0] <= c + w and r - 1 <= target[1] <= r + h


def next_step(anchor: Tile, size: tuple[int, int], target: Tile, can_place: Callable[[int, int], bool],
              max_nodes: int = config.MONSTER_PATH_MAX_NODES) -> Tile | None:
    """anchor 에서 target(주인공 칸)으로 가는 가장 짧은 길의 첫걸음 (dx, dy). 이미 닿았거나 길이 없으면 None.
    같은 거리면 주인공 쪽으로 곧게 가는 걸음을 먼저 봄 (모양이 덜 꺾이게)."""
    if reaches(anchor, size, target):
        return None
    tx, ty = target
    cx, cy = anchor[0] + (size[0] - 1) / 2, anchor[1] + (size[1] - 1) / 2
    order = sorted(STEPS, key=lambda s: -(s[0] * (tx - cx) + s[1] * (ty - cy)))
    first: dict[Tile, Tile] = {}
    queue = deque()
    for step in order:
        n = (anchor[0] + step[0], anchor[1] + step[1])
        if can_place(*n):
            first[n] = step
            queue.append(n)
    seen = {anchor, *first}
    while queue and len(seen) < max_nodes:
        cur = queue.popleft()
        if reaches(cur, size, target):
            return first[cur]
        for step in order:
            n = (cur[0] + step[0], cur[1] + step[1])
            if n not in seen and can_place(*n):
                seen.add(n)
                first[n] = first[cur]
                queue.append(n)
    return None


def line_clear(a: tuple[float, float], b: tuple[float, float], is_wall: Callable[[int, int], bool]) -> bool:
    """두 점(칸 좌표, 실수) 사이 곧은 선이 벽을 지나지 않는지 (몬스터가 주인공을 '보는지'). 0.25 칸마다 찍어 봄."""
    dist = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
    n = max(1, int(dist * 4))
    for k in range(n + 1):
        t = k / n
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        if is_wall(math.floor(x), math.floor(y)):
            return False
    return True


def sees(monster, player_tile: Tile) -> bool:
    """몬스터 몸 가운데에서 주인공 칸 가운데까지 벽이 없는지 (2026-12-04: 벽 너머로 공격하지 않고 길을 돌아옴)."""
    cx, cy = monster.center
    return line_clear((cx, cy), (player_tile[0] + 0.5, player_tile[1] + 0.5), monster.is_wall)
