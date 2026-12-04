"""함정 3차 (2026-12-04 사용자 결정: 맵 크기에 비해 함정 종류·배치가 적음 → 내려찍는 천장 블록·돌아다니는 톱날·무너지는 바닥).

모두 주인공만 맞고, 테슬라를 뺀 다른 함정처럼 패링·회피 무적·점프로 피하지 못한다 (UNAVOIDABLE) — 타이밍·자리로 피함.
- Crusher (맵 글자 `X`, 바닥 1칸): 천장에 매달린 돌 블록. 쉼 → 예고(블록이 덜컹이며 바닥 그림자가 짙어지고 커짐) → 순식간에 내려찍음
  → 바닥에 잠깐 머묾 → 천천히 올라감. 내려찍는 순간부터 짧게(hit_window) 그 칸에 있으면 맞음 (한 번 내려올 때 한 번).
- SawBlade (`Z`, 바닥 1칸): 바닥 홈을 따라 곧게 왕복하는 회전 톱날. 홈은 `Z` 칸을 지나는 가로·세로 바닥 줄 중 긴 쪽 (벽까지).
  톱날이 지나는 칸에 있으면 맞고 홈 옆으로 튕겨 남 (그 칸을 지나는 동안 한 번).
- CrumbleFloor (`V`, 바닥 1칸): 밟으면 금이 가며 crack 초 뒤 무너져 구멍이 됨. 구멍에 있으면 떨어짐(피해) → 장면이 무너지는 바닥 밖
  마지막으로 섰던 칸으로 되돌림. hole 초 뒤 다시 메워짐. 멈추지 않고 건너면 안전, 망설이거나 되돌아가면 떨어짐.
시간은 dt(초), 판정은 칸 좌표. 수치는 config 의 TRAP_CRUSHER·TRAP_SAW·TRAP_CRUMBLE ([제안]). pico2d 를 import 하지 않는다.
"""
from __future__ import annotations

from game import config
from game.combat.enemy_attack import EnemyAttack
from game.combat.traps import UNAVOIDABLE

Tile = tuple[int, int]

UP, WARN, DROP, DOWN, RISE = "up", "warn", "drop", "down", "rise"


class Crusher:
    def __init__(self, col: int, row: int, offset: float = 0.0) -> None:
        self.col, self.row = col, row
        spec = config.TRAP_CRUSHER
        self.lengths = ((UP, spec["rest"]), (WARN, spec["warn"]), (DROP, spec["drop"]), (DOWN, spec["hold"]),
                        (RISE, spec["rise"]))
        self.period = sum(length for _, length in self.lengths)
        self.time = offset % self.period
        self.has_hit = False
        self.slammed = False  # 이번 프레임에 바닥에 닿음 (장면: 소리·흔들림·먼지)
        self._since_slam = 99.0

    @property
    def tile(self) -> Tile:
        return self.col, self.row

    @property
    def phase(self) -> tuple[str, float]:
        t = self.time
        for name, length in self.lengths:
            if t < length:
                return name, t / length if length > 0 else 1.0
            t -= length
        return RISE, 1.0

    @property
    def height(self) -> float:
        """블록 높이 0(바닥) ~ 1(천장 쪽)."""
        name, p = self.phase
        if name in (UP, WARN):
            return 1.0
        if name == DROP:
            return 1.0 - p * p  # 가속하며 떨어짐
        if name == DOWN:
            return 0.0
        return p * p * (3 - 2 * p)  # 천천히 올라갔다 멈춤

    @property
    def warn_level(self) -> float:
        """예고 진행도 0~1 (그림자가 짙어짐·덜컹임). 떨어지는 중이면 1."""
        name, p = self.phase
        return p if name == WARN else (1.0 if name == DROP else 0.0)

    def update(self, dt: float) -> None:
        before = self.phase[0]
        self.time = (self.time + dt) % self.period
        now = self.phase[0]
        self.slammed = now in (DOWN, RISE) and before in (UP, WARN, DROP)
        if self.slammed:
            self._since_slam = 0.0
            self.has_hit = False
        else:
            self._since_slam += dt

    def attack(self) -> EnemyAttack | None:
        """내려찍은 순간부터 hit_window 초 동안 그 칸을 침 (한 번)."""
        spec = config.TRAP_CRUSHER
        if self.has_hit or self._since_slam > spec["hit_window"]:
            return None
        return EnemyAttack(frozenset({self.tile}), spec["damage"], **UNAVOIDABLE)


def saw_track(col: int, row: int, is_wall) -> tuple[bool, int, int]:
    """(가로인지, lo, hi): `Z` 칸을 지나는 가로·세로 바닥 줄 중 긴 쪽 (같으면 가로)."""

    def run(dx: int, dy: int) -> int:
        n = 0
        while not is_wall(col + dx * (n + 1), row + dy * (n + 1)):
            n += 1
        return n

    left, right, down, up = run(-1, 0), run(1, 0), run(0, -1), run(0, 1)
    if left + right >= down + up:
        return True, col - left, col + right
    return False, row - down, row + up


class SawBlade:
    def __init__(self, col: int, row: int, is_wall, offset: float = 0.0) -> None:
        self.col, self.row = col, row
        self.horizontal, self.lo, self.hi = saw_track(col, row, is_wall)
        self.pos = float(col if self.horizontal else row)
        self.dir = 1 if self.pos < self.hi else -1
        self.hit_tile: Tile | None = None  # 날이 이 칸을 지나는 동안 이미 맞힘
        self.spin = 0.0  # 회전 각 (도, 그리기)
        self.update(offset)  # 박자를 어긋나게

    @property
    def track(self) -> list[Tile]:
        return [(k, self.row) if self.horizontal else (self.col, k) for k in range(self.lo, self.hi + 1)]

    @property
    def blade_tile(self) -> Tile:
        k = round(self.pos)
        return (k, self.row) if self.horizontal else (self.col, k)

    @property
    def center(self) -> tuple[float, float]:
        """톱날 가운데 (칸 좌표, 칸 왼쪽 아래 기준 + 0.5)."""
        return (self.pos + 0.5, self.row + 0.5) if self.horizontal else (self.col + 0.5, self.pos + 0.5)

    def update(self, dt: float, player_tile: Tile | None = None) -> None:
        if self.hi <= self.lo:
            return
        speed = config.TRAP_SAW["speed"]
        self.spin = (self.spin + config.TRAP_SAW["spin"] * dt) % 360.0
        self.pos += self.dir * speed * dt
        while self.pos > self.hi or self.pos < self.lo:  # 홈 끝에서 되돌아옴
            if self.pos > self.hi:
                self.pos, self.dir = 2 * self.hi - self.pos, -1
            else:
                self.pos, self.dir = 2 * self.lo - self.pos, 1
        if self.hit_tile is not None and (self.blade_tile != self.hit_tile or player_tile != self.hit_tile):
            self.hit_tile = None  # 지나갔거나 비켜남: 다시 맞을 수 있음

    def attack(self) -> EnemyAttack | None:
        tile = self.blade_tile
        if self.hit_tile == tile:
            return None
        spec = config.TRAP_SAW
        side = (0, 1) if self.horizontal else (1, 0)  # 홈 옆으로 튕겨 냄 (막히면 장면이 반대쪽)
        return EnemyAttack(frozenset({tile}), spec["damage"], knockback=spec["knock"], side_push=side, **UNAVOIDABLE)

    def on_hit(self) -> None:
        self.hit_tile = self.blade_tile


INTACT, CRACKING, HOLE, MENDING = "intact", "cracking", "hole", "mending"


class CrumbleFloor:
    def __init__(self, col: int, row: int) -> None:
        self.col, self.row = col, row
        self.state = INTACT
        self.left = 0.0
        self.cracked = False  # 이번 프레임에 금이 가기 시작 (소리)
        self.collapsed = False  # 이번 프레임에 무너짐 (소리·먼지)

    @property
    def tile(self) -> Tile:
        return self.col, self.row

    @property
    def progress(self) -> float:
        """지금 단계 진행도 0~1 (금 가는 중: 금이 커짐, 메우는 중: 돌이 차오름)."""
        spec = config.TRAP_CRUMBLE
        total = {CRACKING: spec["crack"], HOLE: spec["hole"], MENDING: spec["mend"]}.get(self.state)
        return 1.0 - self.left / total if total else 0.0

    @property
    def is_hole(self) -> bool:
        return self.state == HOLE

    def update(self, dt: float, player_tile: Tile | None) -> None:
        spec = config.TRAP_CRUMBLE
        self.cracked = self.collapsed = False
        if self.state == INTACT:
            if player_tile == self.tile:
                self.state, self.left, self.cracked = CRACKING, spec["crack"], True
            return
        self.left -= dt
        if self.left > 0.0:
            return
        if self.state == CRACKING:
            self.state, self.left, self.collapsed = HOLE, spec["hole"], True
        elif self.state == HOLE:
            self.state, self.left = MENDING, spec["mend"]
        else:
            self.state, self.left = INTACT, 0.0

    def attack(self) -> EnemyAttack | None:
        """구멍이면 그 칸에 선 주인공이 떨어짐."""
        if self.state != HOLE:
            return None
        return EnemyAttack(frozenset({self.tile}), config.TRAP_CRUMBLE["damage"], **UNAVOIDABLE)

