"""공간 음향 계산 (2026-12-04 사용자: 벽 뒤에 있는 소리는 3D 공간음향 느낌으로 약간 작게). pico2d 를 import 하지 않는 순수 계산.

- occlusion: 소리가 난 곳과 주인공 사이 곧은 선이 지나는 벽 칸 수만큼 작게 (벽 하나마다 per_wall 배, 최소 floor 배).
  벽에 박힌 함정(불길·화살)처럼 소리가 벽 칸에서 나도, 양 끝 가까이의 벽은 세지 않음.
- pan: 소리가 주인공의 왼쪽·오른쪽 어디서 나는지에 따라 좌우 크기 (0~255). 가운데는 양쪽 다 크게.
수치는 config.SOUND_SPATIAL ([제안]).
"""
from __future__ import annotations

import math
from collections.abc import Callable

from game import config


def walls_between(source: tuple[float, float], listener: tuple[float, float],
                  is_wall: Callable[[int, int], bool]) -> int:
    """곧은 선이 지나는 벽 칸 수 (같은 벽 칸은 한 번, 양 끝 skip 칸 안은 빼고)."""
    spec = config.SOUND_SPATIAL
    sx, sy = source
    lx, ly = listener
    dist = math.hypot(lx - sx, ly - sy)
    if dist <= 2 * spec["skip"]:
        return 0
    n = max(1, int(dist * 4))
    seen: set = set()
    for k in range(n + 1):
        t = k / n
        if t * dist < spec["skip"] or (1 - t) * dist < spec["skip"]:
            continue
        tile = (math.floor(sx + (lx - sx) * t), math.floor(sy + (ly - sy) * t))
        if tile not in seen and is_wall(*tile):
            seen.add(tile)
    return len(seen)


def occlusion(source, listener, is_wall) -> float:
    """벽에 가려 작아지는 배율 0~1."""
    spec = config.SOUND_SPATIAL
    walls = walls_between(source, listener, is_wall)
    return max(spec["floor"], spec["per_wall"] ** walls)


def pan(source, listener) -> tuple[int, int]:
    """(왼쪽, 오른쪽) 크기 0~255: 소리가 오른쪽에서 나면 왼쪽을 줄임 (반대도)."""
    spec = config.SOUND_SPATIAL
    side = max(-1.0, min(1.0, (source[0] - listener[0]) / spec["pan_range"]))
    cut = spec["pan_depth"] * abs(side)
    left = 255 if side <= 0 else round(255 * (1 - cut))
    right = 255 if side >= 0 else round(255 * (1 - cut))
    return left, right
