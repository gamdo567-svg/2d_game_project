"""몬스터 어그로 (2026-11-20 사용자 결정).

- 몬스터는 휴면으로 시작한다. 주인공이 config.AGGRO_WAKE_DISTANCE 칸 안에 들어오거나 때리면 깨어나 어그로가 끌린다.
- 주인공은 한 번에 **한 마리**만 끈다. 그동안 다른 몬스터는 다가가도 휴면 그대로이고, ~~맞으면 피해만 받음~~
  주인공의 공격이 아예 닿지 않는다 (2026-12-04 사용자: 어그로가 안 끌린 몬스터는 상호작용이 안 되게, 장면이 거름).
- 끈 몬스터가 죽으면 다시 비어, 가까운 휴면 몬스터가 다음에 끌린다.
- ~~끈 몬스터가 죽을 때까지 유지 (멀어져도 풀리지 않음)~~ → 2026-12-04 사용자: 멀어지면 풀림. AGGRO_LEASH 칸보다 멀어지면 풀리고
  몬스터는 제자리로 걸어 돌아가 체력을 채우고 다시 휴면 (`disengage`, 몬스터의 `homing`).
몬스터는 dormant / alive / distance_to(tile) / wake() 를 갖는다. 게임 로직 모듈이라 pico2d 를 import 하지 않는다.
"""
from __future__ import annotations

from typing import Protocol

from game import config

Tile = tuple[int, int]


class Monster(Protocol):
    @property
    def dormant(self) -> bool: ...

    @property
    def alive(self) -> bool: ...

    def distance_to(self, tile: Tile) -> int: ...

    def wake(self) -> None: ...

    def disengage(self) -> None: ...


class AggroTracker:
    """주인공 한 명이 끈 몬스터 (없으면 None)."""

    def __init__(self, wake_distance: int = config.AGGRO_WAKE_DISTANCE) -> None:
        self.wake_distance = wake_distance
        self.target: Monster | None = None

    def update(self, player_tile: Tile, monsters: list) -> None:
        """끈 몬스터가 죽었으면 놓고, 너무 멀어졌으면 풀어 제자리로 돌려보내고 (2026-12-04 사용자),
        비어 있으면 거리 안의 가장 가까운 휴면 몬스터를 깨워 끈다."""
        if self.target is not None and not self.target.alive:
            self.target = None
        if self.target is not None and self.target.distance_to(player_tile) > config.AGGRO_LEASH:
            self.target.disengage()  # 하던 동작을 마치고 제자리로 돌아가 휴면
            self.target = None
        if self.target is not None:
            return
        near = [m for m in monsters
                if m.alive and m.dormant and m.distance_to(player_tile) <= self.wake_distance]
        if near:
            self._pull(min(near, key=lambda m: m.distance_to(player_tile)))

    def on_hit(self, monster: Monster) -> None:
        """휴면 몬스터를 때림: 끈 몬스터가 없으면 거리와 상관없이 그 몬스터가 끌린다."""
        if self.target is None and monster.alive and monster.dormant:
            self._pull(monster)

    def _pull(self, monster: Monster) -> None:
        self.target = monster
        monster.wake()
