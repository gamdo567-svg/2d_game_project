"""함정 (2026-11-29 사용자 결정, 수치는 config 의 TRAP_* 시험용 임시값). 순수 로직이라 pico2d 를 import 하지 않는다.

- SpikeTrap (맵 글자 `^`, 바닥 1칸): 일정 주기로 쉼 → 예고(가시 끝이 삐죽, 덜컹) → 솟음 → 들어감.
  솟아 있는 동안 그 칸의 주인공이 맞는다 (한 번 솟을 때 한 번만). 점프(공중)·회피 무적으로 피한다 (사용자 결정).
- AxeTrap (맵 글자 `A`, 축 칸): 천장에 매달린 진자 도끼가 축 칸을 가운데로 가로 3칸을 좌우로 왕복한다 (사용자 결정).
  날이 지금 지나가는 칸의 주인공이 맞고 날이 가는 쪽으로 밀려난다. 회피 무적으로만 피한다 (점프로는 못 넘음, 사용자 결정).
- 함정에는 주인공만 맞는다 (몬스터는 지나가도 안 맞음, 사용자 결정). 지나갈 수 없는 칸은 아니다.
시간은 dt(초), 판정은 칸 좌표.
"""
from __future__ import annotations

import math

from game import config
from game.combat.enemy_attack import EnemyAttack

Tile = tuple[int, int]

REST, WARN, UP, RETRACT = "rest", "warn", "up", "retract"


class SpikeTrap:
    def __init__(self, col: int, row: int, offset: float = 0.0) -> None:
        self.col, self.row = col, row
        spec = config.TRAP_SPIKE
        self.period = spec["rest"] + spec["warn"] + spec["up"] + spec["retract"]
        self.time = offset % self.period  # 주기 안의 시각
        self.has_hit = False  # 이번에 솟은 동안 이미 맞혔는지

    @property
    def tile(self) -> Tile:
        return self.col, self.row

    @property
    def phase(self) -> tuple[str, float]:
        """(단계, 그 단계 진행도 0~1)."""
        spec = config.TRAP_SPIKE
        t = self.time
        for name, length in ((REST, spec["rest"]), (WARN, spec["warn"]), (UP, spec["up"]), (RETRACT, spec["retract"])):
            if t < length:
                return name, t / length
            t -= length
        return RETRACT, 1.0

    @property
    def dangerous(self) -> bool:
        return self.phase[0] == UP

    def update(self, dt: float) -> None:
        before = self.phase[0]
        self.time = (self.time + dt) % self.period
        if self.phase[0] == UP and before != UP:
            self.has_hit = False  # 새로 솟음

    def attack(self) -> EnemyAttack | None:
        """지금 위험하면 그 칸을 치는 공격 (아직 이번에 맞히지 않았을 때만)."""
        if not self.dangerous or self.has_hit:
            return None
        return EnemyAttack(frozenset({self.tile}), config.TRAP_SPIKE["damage"], parryable=False, dodgeable=True,
                           jumpable=True, perfect_dodgeable=False)

    @property
    def frame(self) -> int:
        """그림 장: 0 들어감 · 1 끝이 삐죽 (예고) · 2 반쯤 · 3 다 솟음."""
        name, p = self.phase
        if name == REST:
            return 0
        if name == WARN:
            return 1 if p > 0.25 and int(p * 8) % 2 == 0 else 0  # 덜컹덜컹 끝이 삐죽였다 들어감
        if name == UP:
            return 2 if p < 0.08 else 3  # 순식간에 솟음
        return 2 if p < 0.5 else 0


class AxeTrap:
    def __init__(self, col: int, row: int, offset: float = 0.0) -> None:
        self.col, self.row = col, row  # 축 칸 (날이 지나가는 줄의 가운데)
        self.time = offset
        self.hit_tile: Tile | None = None  # 날이 이 칸을 지나는 동안 이미 맞힘

    @property
    def swing(self) -> float:
        """날의 가로 자리 (칸, 축 칸 가운데에서). -reach ~ +reach, 진자처럼 양 끝에서 느려짐."""
        spec = config.TRAP_AXE
        return spec["reach"] * math.sin(2 * math.pi * self.time / spec["period"])

    @property
    def angle(self) -> float:
        """그림의 기울기 (라디안, 오른쪽으로 기울면 +): 축에서 날까지 TRAP_AXE_BLADE_LENGTH 칸 진자가 swing 만큼 옆에 오는 각."""
        return math.asin(max(-1.0, min(1.0, self.swing / config.TRAP_AXE_BLADE_LENGTH)))

    @property
    def moving_dir(self) -> int:
        """날이 가는 쪽 (+1 오른쪽, -1 왼쪽)."""
        spec = config.TRAP_AXE
        return 1 if math.cos(2 * math.pi * self.time / spec["period"]) >= 0 else -1

    @property
    def blade_tile(self) -> Tile:
        return self.col + round(self.swing), self.row

    @property
    def tiles(self) -> frozenset[Tile]:
        reach = config.TRAP_AXE["reach"]
        return frozenset((self.col + dx, self.row) for dx in range(-reach, reach + 1))

    def update(self, dt: float, player_tile: Tile | None = None) -> None:
        self.time += dt
        if self.hit_tile is not None and (self.blade_tile != self.hit_tile or player_tile != self.hit_tile):
            self.hit_tile = None  # 날이 지나갔거나 주인공이 비켜남: 다음에 다시 맞을 수 있음

    def attack(self) -> EnemyAttack | None:
        tile = self.blade_tile
        if self.hit_tile == tile:
            return None
        spec = config.TRAP_AXE
        return EnemyAttack(frozenset({tile}), spec["damage"], parryable=False, dodgeable=True, jumpable=False,
                           direction=(self.moving_dir, 0), knockback=spec["knock"], side_push=(self.moving_dir, 0),
                           perfect_dodgeable=False)

    def on_hit(self) -> None:
        self.hit_tile = self.blade_tile
