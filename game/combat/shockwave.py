"""원형 충격파 (2026-11-21 무너진 방패병의 방패 내려찍기). 순수 로직이라 pico2d 를 import 하지 않는다.

바닥을 따라 바깥으로 퍼지는 고리. 반지름이 칸 가운데까지의 거리를 지나는 순간 그 칸에 한 번 판정한다
(고리가 지나가는 칸에만 판정이 있어 점프 시점이 읽힌다). 지나간 칸에 나중에 들어가도 맞지 않는다.
가운데에서 보이는 칸만 맞는다: 가운데에서 그 칸으로 쏜 줄이 벽에 막히면 넘어가지 않는다 (골렘 레이저와 같은 레이캐스트).
판정 규칙(패링·회피 무적으로 못 피하고 점프로만 넘음)은 EnemyAttack 의 parryable=False, dodgeable=False, jumpable=True 로 한정한다.
"""
from __future__ import annotations

import math
from collections.abc import Callable

from game.physics.raycast import first_open_stop

Tile = tuple[int, int]


class Shockwave:
    def __init__(self, center: tuple[float, float], is_wall: Callable[[int, int], bool], speed: float,
                 max_radius: float, start_radius: float = 0.5) -> None:
        self.center = center
        self.speed = speed
        self.max_radius = max_radius
        self.radius = start_radius
        self.age = 0.0
        cx, cy = center
        reach = math.ceil(max_radius)
        rings = []
        for c in range(math.floor(cx) - reach, math.floor(cx) + reach + 1):
            for r in range(math.floor(cy) - reach, math.floor(cy) + reach + 1):
                d = math.hypot(c + 0.5 - cx, r + 0.5 - cy)
                if d > max_radius or is_wall(c, r):
                    continue
                if first_open_stop(center, (c + 0.5, r + 0.5), is_wall)[1]:
                    continue  # 벽 너머
                rings.append((d, (c, r)))
        rings.sort()
        self._rings = rings  # (거리, 칸) 가까운 것부터
        self._next = 0  # 아직 고리가 지나지 않은 첫 칸

    @property
    def finished(self) -> bool:
        return self.radius >= self.max_radius

    @property
    def progress(self) -> float:
        return min(1.0, self.radius / self.max_radius)

    def update(self, dt: float) -> frozenset[Tile]:
        """dt 만큼 퍼지고, 이번에 고리가 지나간 칸들을 돌려준다 (처음 부를 때 start_radius 안의 칸도)."""
        self.age += dt
        self.radius = min(self.max_radius, self.radius + self.speed * dt)
        crossed = []
        while self._next < len(self._rings) and self._rings[self._next][0] <= self.radius:
            crossed.append(self._rings[self._next][1])
            self._next += 1
        return frozenset(crossed)

    def tiles_ahead(self, seconds: float) -> frozenset[Tile]:
        """앞으로 seconds 초 안에 고리가 지나갈 칸 (예고로 그림)."""
        limit = self.radius + self.speed * seconds
        tiles = []
        for d, tile in self._rings[self._next:]:
            if d > limit:
                break
            tiles.append(tile)
        return frozenset(tiles)

    def time_to(self, tile: Tile) -> float | None:
        """고리가 그 칸에 닿기까지 남은 시간 (이미 지났거나 닿지 않는 칸이면 None). 테스트·AI 용."""
        for d, t in self._rings[self._next:]:
            if t == tile:
                return (d - self.radius) / self.speed
        return None
