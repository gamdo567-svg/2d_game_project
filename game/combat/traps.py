"""함정 (2026-11-29 사용자 결정, 수치는 config 의 TRAP_* 시험용 임시값). 순수 로직이라 pico2d 를 import 하지 않는다.

- SpikeTrap (맵 글자 `^`, 바닥 1칸): 일정 주기로 쉼 → 예고(가시 끝이 삐죽, 덜컹) → 솟음 → 들어감.
  솟아 있는 동안 그 칸의 주인공이 맞는다 (한 번 솟을 때 한 번만). 점프(공중)·회피 무적으로 피한다 (사용자 결정).
- AxeTrap (맵 글자 `A`, 축 칸): 천장에 매달린 진자 도끼가 축 칸을 가운데로 세로 7칸을 위아래로 왕복한다
  (2026-11-29 사용자: ~~가로 3칸 좌우~~ → 위아래로 원근감 있게, 범위 2배). 날이 지금 지나가는 칸의 주인공이 맞고 세로줄 밖(옆)으로
  튕겨 난다. 회피 무적으로만 피한다 (점프로는 못 넘음, 사용자 결정).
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
    """진자 도끼 (2026-11-29 사용자: 좌우가 아니라 위아래로 원근감 있게, 범위 2배): 축 칸을 가운데로 세로(행)로 왕복한다.
    날이 보는 사람 쪽(아래 행)으로 오면 가깝고 크게, 안쪽(위 행)으로 가면 멀고 작게 보인다 (그리기는 장면)."""

    def __init__(self, col: int, row: int, offset: float = 0.0, is_wall=None) -> None:
        self.col, self.row = col, row  # 축 칸 (날이 지나는 세로줄의 가운데)
        self.time = offset
        self.is_wall = is_wall or (lambda c, r: False)
        self.hit_tile: Tile | None = None  # 날이 이 칸을 지나는 동안 이미 맞힘

    @property
    def swing(self) -> float:
        """날의 세로 자리 (칸, 축 칸 가운데에서 위 +). -reach ~ +reach, 진자처럼 양 끝에서 느려짐."""
        spec = config.TRAP_AXE
        return spec["reach"] * math.sin(2 * math.pi * self.time / spec["period"])

    @property
    def moving_dir(self) -> int:
        """날이 가는 쪽 (+1 위, -1 아래)."""
        spec = config.TRAP_AXE
        return 1 if math.cos(2 * math.pi * self.time / spec["period"]) >= 0 else -1

    @property
    def blade_tile(self) -> Tile:
        return self.col, self.row + round(self.swing)

    @property
    def tiles(self) -> frozenset[Tile]:
        reach = config.TRAP_AXE["reach"]
        return frozenset((self.col, self.row + dy) for dy in range(-reach, reach + 1))

    def update(self, dt: float, player_tile: Tile | None = None) -> None:
        self.time += dt
        if self.hit_tile is not None and (self.blade_tile != self.hit_tile or player_tile != self.hit_tile):
            self.hit_tile = None  # 날이 지나갔거나 주인공이 비켜남: 다음에 다시 맞을 수 있음

    def attack(self) -> EnemyAttack | None:
        tile = self.blade_tile
        if self.hit_tile == tile or self.is_wall(*tile):
            return None
        spec = config.TRAP_AXE
        d = self.moving_dir
        # 날이 지나는 세로줄 밖(옆)으로 튕겨 냄 — 날이 가는 쪽으로 밀면 그 앞에서 또 맞음. 오른쪽이 막히면 장면이 왼쪽으로
        return EnemyAttack(frozenset({tile}), spec["damage"], parryable=False, dodgeable=True, jumpable=False,
                           direction=(0, d), knockback=spec["knock"], side_push=(1, 0), perfect_dodgeable=False)

    def on_hit(self) -> None:
        self.hit_tile = self.blade_tile

    # ----- 원근 (그리기용, 칸 단위) -----
    def swing_at(self, time: float) -> float:
        spec = config.TRAP_AXE
        return spec["reach"] * math.sin(2 * math.pi * time / spec["period"])

    @property
    def blade_height(self) -> float:
        """날의 바닥에서 높이 (칸): 바닥 근처를 스치다 양 끝에서 떠오름 (길이 LENGTH 진자)."""
        length = config.TRAP_AXE_LENGTH
        d = min(abs(self.swing), length * 0.95)
        return config.TRAP_AXE_SWEEP_HEIGHT + (length - math.sqrt(length * length - d * d))

    @property
    def depth_scale(self) -> float:
        """가까울수록(아래로 올수록) 크게: 1 ± TRAP_AXE_PERSPECTIVE."""
        return 1.0 - config.TRAP_AXE_PERSPECTIVE * self.swing / config.TRAP_AXE["reach"]


# ---------------------------------------------------------------------------
# 함정 2차 (2026-11-30 사용자 결정: 화살 발사 벽·굴러오는 바위·불길 분출구·전기 기둥, 모두 주인공만 맞음. 수치는 [제안] 시험값)
REST2, WARN2, ACTIVE = "rest", "warn", "active"


def open_direction(col: int, row: int, is_wall, reach: int = 12) -> Tile:
    """벽에 박힌 함정이 쏘는 쪽: 네 이웃 중 앞으로 가장 멀리 트인 쪽 (같으면 아래·오른쪽·위·왼쪽 순)."""
    best, best_len = (0, -1), -1
    for d in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        n = 0
        c, r = col + d[0], row + d[1]
        while n < reach and not is_wall(c, r):
            n += 1
            c, r = c + d[0], r + d[1]
        if n > best_len:
            best, best_len = d, n
    return best


def line_tiles(col: int, row: int, d: Tile, length: int, is_wall) -> list[Tile]:
    """(col, row) 바로 다음 칸부터 d 쪽으로 length 칸 (벽을 만나면 그 앞까지)."""
    tiles = []
    c, r = col + d[0], row + d[1]
    while len(tiles) < length and not is_wall(c, r):
        tiles.append((c, r))
        c, r = c + d[0], r + d[1]
    return tiles


class Cycle:
    """쉼 → 예고 → 작동을 되풀이하는 시계. phase = (단계, 진행도 0~1). 작동이 새로 시작되면 has_hit 를 지운다."""

    def __init__(self, rest: float, warn: float, active: float, offset: float = 0.0) -> None:
        self.lengths = ((REST2, rest), (WARN2, warn), (ACTIVE, active))
        self.period = rest + warn + active
        self.time = offset % self.period
        self.has_hit = False

    @property
    def phase(self) -> tuple[str, float]:
        t = self.time
        for name, length in self.lengths:
            if t < length:
                return name, t / length if length > 0 else 1.0
            t -= length
        return ACTIVE, 1.0

    def update(self, dt: float) -> tuple[str, str]:
        """돌린다. (전 단계, 지금 단계)를 돌려준다. 작동이 새로 시작되면 has_hit 를 지운다."""
        before = self.phase[0]
        self.time = (self.time + dt) % self.period
        now = self.phase[0]
        if now == ACTIVE and before != ACTIVE:
            self.has_hit = False
        return before, now


class Arrow:
    """날아가는 화살 하나 (칸 좌표 실수 위치)."""

    def __init__(self, x: float, y: float, d: Tile) -> None:
        self.x, self.y = x, y
        self.d = d
        self.done = False

    @property
    def tile(self) -> Tile:
        return math.floor(self.x), math.floor(self.y)


class ArrowTrap:
    """① 화살 발사 벽 (맵 글자 `L`, 벽 칸): 주기마다 구멍이 번쩍(예고, 앞길에 옅은 빨강)인 뒤 열린 쪽으로 화살을 쏜다.
    패링으로 쳐내면 부서지고(빨강), 회피 무적이면 그대로 지나간다. 맞히거나 벽·사거리 끝에 닿으면 부서진다."""

    def __init__(self, col: int, row: int, is_wall, offset: float = 0.0) -> None:
        spec = config.TRAP_ARROW
        self.col, self.row = col, row
        self.is_wall = is_wall
        self.d = open_direction(col, row, is_wall)
        self.cycle = Cycle(spec["period"] - spec["warn"], spec["warn"], 0.0, offset)
        self.arrows: list[Arrow] = []
        self.path = line_tiles(col, row, self.d, spec["range"], is_wall)
        self.broken: list[tuple[float, float, str]] = []  # 이번 프레임에 부서진 자리 (x, y, 까닭) — 장면이 이펙트를 냄

    @property
    def warning(self) -> bool:
        return self.cycle.phase[0] == WARN2

    @property
    def warn_progress(self) -> float:
        name, p = self.cycle.phase
        return p if name == WARN2 else 0.0

    def update(self, dt: float) -> None:
        spec = config.TRAP_ARROW
        self.broken = []
        before, now = self.cycle.update(dt)
        if before == WARN2 and now != WARN2:  # 예고가 끝난 순간 발사
            self.arrows.append(Arrow(self.col + 0.5 + self.d[0] * 0.6, self.row + 0.5 + self.d[1] * 0.6, self.d))
        for arrow in self.arrows:
            arrow.x += arrow.d[0] * spec["speed"] * dt
            arrow.y += arrow.d[1] * spec["speed"] * dt
            if arrow.tile != (self.col, self.row) and arrow.tile not in self.path:
                arrow.done = True  # 벽이나 사거리 끝
                self.broken.append((arrow.x - arrow.d[0] * 0.5, arrow.y - arrow.d[1] * 0.5, "wall"))
        self.arrows = [a for a in self.arrows if not a.done]

    def attacks(self) -> list[tuple[Arrow, EnemyAttack]]:
        spec = config.TRAP_ARROW
        return [(a, EnemyAttack(frozenset({a.tile}), spec["damage"], parryable=True, dodgeable=True, jumpable=False,
                                direction=self.d, perfect_dodgeable=False)) for a in self.arrows]

    def on_result(self, arrow: Arrow, result: str) -> None:
        """패링당하거나 맞히면 화살이 부서진다 (회피로 피하면 그대로 날아감)."""
        if result in ("parried", "hit"):
            arrow.done = True
            self.broken.append((arrow.x, arrow.y, result))
            self.arrows = [a for a in self.arrows if not a.done]


class FlameVent:
    """③ 불길 분출구 (맵 글자 `F`, 벽 칸): 연기·불티 예고 → 열린 쪽 length 칸에 불기둥. 회피로 피함(노랑).
    맞으면 피해와 함께 주인공에게 불이 붙는다 (회피하면 꺼짐). 한 번 뿜을 때 한 번만 맞는다."""

    def __init__(self, col: int, row: int, is_wall, offset: float = 0.0) -> None:
        spec = config.TRAP_FLAME
        self.col, self.row = col, row
        self.d = open_direction(col, row, is_wall)
        self.tiles = line_tiles(col, row, self.d, spec["length"], is_wall)
        self.cycle = Cycle(spec["rest"], spec["warn"], spec["burn"], offset)
        self.time = 0.0

    @property
    def phase(self) -> tuple[str, float]:
        return self.cycle.phase

    def update(self, dt: float) -> None:
        self.time += dt
        self.cycle.update(dt)

    def attack(self) -> EnemyAttack | None:
        if self.cycle.phase[0] != ACTIVE or self.cycle.has_hit:
            return None
        return EnemyAttack(frozenset(self.tiles), config.TRAP_FLAME["damage"], parryable=False, dodgeable=True,
                           jumpable=False, direction=self.d, perfect_dodgeable=False)


class TeslaPair:
    """④ 테슬라 코일 한 쌍 (2026-11-30 사용자 결정: 움직이는 코일로 교체). 맵 글자 `T` 두 개가 같은 줄(행 또는 열)에서 마주 보고,
    각 코일은 그 줄과 직각으로 뻗은 레일(`=`)에 올라 있다. 두 코일 사이에 번개가 **항상** 이어져 있고, 코일이 레일 끝에서 끝까지
    함께 왕복하며 번개 줄이 방을 쓸고 지나간다 (가로로 이어지면 위아래로, 세로로 이어지면 좌우로).
    번개는 바닥 가까이 흐르는 하단 공격이라 점프로만 넘는다(하늘색). 번개 줄이 지나갈 때마다 그 줄에서 한 번만 맞는다."""

    def __init__(self, a: Tile, b: Tile, rails=frozenset(), is_wall=lambda c, r: False, offset: float = 0.0) -> None:
        self.a, self.b = (a, b) if a <= b else (b, a)
        (ac, ar), (bc, br) = self.a, self.b
        self.horizontal = ar == br  # 번개가 가로로 이어짐 → 코일은 위아래로 움직임
        self.is_wall = is_wall
        # 코일이 움직이는 축 위의 범위: 두 레일이 함께 이어진 곳 (코일 칸 포함)
        track = set(rails) | {self.a, self.b}

        def extent(tile):
            c, r = tile
            lo = hi = r if self.horizontal else c
            step = (lambda k: (c, k)) if self.horizontal else (lambda k: (k, r))
            while step(lo - 1) in track:
                lo -= 1
            while step(hi + 1) in track:
                hi += 1
            return lo, hi

        (alo, ahi), (blo, bhi) = extent(self.a), extent(self.b)
        self.lo, self.hi = max(alo, blo), min(ahi, bhi)
        start = ar if self.horizontal else ac
        self.lo, self.hi = min(self.lo, start), max(self.hi, start)
        self.pos = float(start)  # 코일이 있는 축 위치 (칸, 실수)
        self.dir = 1 if start < self.hi else -1
        self.pause = 0.0
        self.time = offset
        self.hit_line: int | None = None  # 이번에 지나가며 이미 맞힌 줄

    @property
    def span(self) -> range:
        """번개가 이어지는 칸 (축과 직각 방향, 두 코일 사이)."""
        (ac, ar), (bc, br) = self.a, self.b
        return range(ac + 1, bc) if self.horizontal else range(ar + 1, br)

    def line(self) -> int | None:
        """번개가 지금 덮고 있는 줄 (가운데에서 half 칸 안). 칸 사이를 지나는 중이면 None."""
        k = round(self.pos)
        return k if abs(self.pos - k) <= config.TRAP_TESLA["half"] else None

    def line_tiles(self, k: int) -> list[Tile]:
        tiles = [(c, k) if self.horizontal else (k, c) for c in self.span]
        return [t for t in tiles if not self.is_wall(*t)]

    @property
    def coil_tiles(self) -> tuple[tuple[float, float], tuple[float, float]]:
        """두 코일의 지금 자리 (칸 좌표 실수, 칸 왼쪽 아래 기준)."""
        (ac, ar), (bc, br) = self.a, self.b
        if self.horizontal:
            return (ac, self.pos), (bc, self.pos)
        return (self.pos, ar), (self.pos, br)

    def update(self, dt: float) -> None:
        spec = config.TRAP_TESLA
        self.time += dt
        if self.pause > 0.0:
            self.pause -= dt
        elif self.hi > self.lo:
            self.pos += self.dir * spec["speed"] * dt
            if self.pos >= self.hi or self.pos <= self.lo:
                self.pos = max(self.lo, min(self.hi, self.pos))
                self.dir = -self.dir
                self.pause = spec["pause"]
        if self.line() != self.hit_line:
            self.hit_line = None

    def attack(self) -> EnemyAttack | None:
        k = self.line()
        if k is None or k == self.hit_line:
            return None
        return EnemyAttack(frozenset(self.line_tiles(k)), config.TRAP_TESLA["damage"], parryable=False,
                           dodgeable=False, jumpable=True, perfect_dodgeable=False)

    def on_hit(self) -> None:
        self.hit_line = self.line()


def pair_teslas(points: list[Tile], is_wall) -> list[tuple[Tile, Tile]]:
    """테슬라 코일을 짝지음: 같은 행·열에서 가장 가까운, 사이가 모두 바닥인 코일끼리 (한 코일은 한 짝에만)."""
    left = sorted(points)
    pairs = []
    while left:
        a = left.pop(0)
        best, best_n = None, 0
        for b in left:
            if a[0] != b[0] and a[1] != b[1]:
                continue
            dx = (b[0] > a[0]) - (b[0] < a[0])
            dy = (b[1] > a[1]) - (b[1] < a[1])
            n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
            if n < 2 or any(is_wall(a[0] + dx * k, a[1] + dy * k) for k in range(1, n)):
                continue
            if best is None or n < best_n:
                best, best_n = b, n
        if best is not None:
            left.remove(best)
            pairs.append((a, best))
    return pairs


IDLE, RUMBLE, ROLL, GONE = "idle", "rumble", "roll", "gone"


class Rock:
    """굴러가는 바위 하나 (BoulderTrap 이 여러 개를 굴림). 그리기는 예전 BoulderTrap 과 같은 이름(center·d·roll_angle·time·pos·state)을 씀."""

    state = ROLL

    def __init__(self, trap: "BoulderTrap") -> None:
        self.trap = trap
        self.pos = 0.0  # 구멍에서 굴러온 거리 (칸)
        self.roll_angle = 0.0
        self.has_hit = False

    @property
    def d(self) -> Tile:
        return self.trap.d

    @property
    def time(self) -> float:
        return self.trap.time

    @property
    def center(self) -> tuple[float, float]:
        """바위 가운데 (칸 좌표 실수)."""
        dx, dy = self.trap.d
        return self.trap.col + 0.5 + dx * (self.pos + 1.0), self.trap.row + 0.5 + dy * (self.pos + 1.0)


class BoulderTrap:
    """② 굴러오는 바위 (바위 구멍 `K` = 벽 칸): interval 초마다 구멍에서 바위가 rumble 초 덜컹이며 예고(앞길 노랑)한 뒤
    열린 쪽으로 굴러 나오고, 벽에 부딪히면 부서진다. 길이 길면 여러 바위가 동시에 굴러감.
    (2026-12-01 사용자: 압력판을 밟아 내려오게 하지 말고 3초마다 계속 내려오게 → 압력판을 없앰)
    바위는 가로 width 칸 (구멍 줄을 가운데로). 회피 무적으로 통과(노랑). 맞으면 피해와 함께 굴러가는 길 옆으로 튕겨 난다 (바위마다 한 번)."""

    def __init__(self, col: int, row: int, is_wall, offset: float = 0.0) -> None:
        self.col, self.row = col, row
        self.is_wall = is_wall
        self.d = open_direction(col, row, is_wall, reach=40)
        self.rocks: list[Rock] = []
        self.rumble_left = 0.0  # 덜컹이는 중 남은 시간 (0 이면 쉼)
        self.next_in = config.TRAP_BOULDER["interval"] - offset  # 다음 덜컹임까지
        self.crashed: list[tuple[float, float]] = []  # 이번 프레임에 부서진 자리 (장면이 이펙트를 냄)
        self.time = 0.0
        self.length = len(line_tiles(col, row, self.d, 40, is_wall))

    @property
    def state(self) -> str:
        """구멍 상태 (그리기): 덜컹이는 중이면 RUMBLE, 아니면 IDLE (구멍 안에 다음 바위가 보임)."""
        return RUMBLE if self.rumble_left > 0.0 else IDLE

    @property
    def state_left(self) -> float:
        return self.rumble_left

    def lanes(self) -> list[int]:
        """바위가 덮는 줄 (굴러가는 쪽의 옆 방향 좌표)."""
        half = config.TRAP_BOULDER["width"] // 2
        base = self.row if self.d[0] != 0 else self.col
        return list(range(base - half, base + half + 1))

    def _tile(self, lane: int, k: int) -> Tile:
        dx, dy = self.d
        return (self.col + dx * k, lane) if dx != 0 else (lane, self.row + dy * k)

    def path_area(self) -> frozenset[Tile]:
        """굴러갈 길 전체 (줄마다 벽을 만나면 그 너머는 뺌) — 예고 칸."""
        tiles = set()
        for lane in self.lanes():
            for k in range(1, self.length + 1):
                t = self._tile(lane, k)
                if self.is_wall(*t):
                    break
                tiles.add(t)
        return frozenset(tiles)

    def front(self, rock: Rock) -> frozenset[Tile]:
        """그 바위가 덮은 칸 (바위 가운데가 있는 줄 가로 width 칸, 벽 칸 제외)."""
        k = math.floor(rock.pos) + 1
        return frozenset(t for t in (self._tile(lane, k) for lane in self.lanes()) if not self.is_wall(*t))

    def update(self, dt: float) -> None:
        spec = config.TRAP_BOULDER
        self.time += dt
        self.crashed = []
        self.next_in -= dt
        if self.next_in <= 0.0:  # 덜컹이기 시작 (다음 바위)
            self.next_in += spec["interval"]
            self.rumble_left = spec["rumble"]
        elif self.rumble_left > 0.0:
            self.rumble_left -= dt
            if self.rumble_left <= 0.0:
                self.rumble_left = 0.0
                self.rocks.append(Rock(self))
        for rock in list(self.rocks):
            rock.pos += spec["speed"] * dt
            rock.roll_angle += spec["speed"] * dt * 360.0 / (math.pi * spec["width"])
            if rock.pos >= self.length - 1:  # 벽에 부딪혀 부서짐
                rock.pos = float(max(0, self.length - 1))
                self.crashed.append(rock.center)
                self.rocks.remove(rock)

    def attacks(self) -> list[tuple[Rock, EnemyAttack]]:
        """아직 아무도 맞히지 않은 바위마다 공격."""
        spec = config.TRAP_BOULDER
        side = (abs(self.d[1]), abs(self.d[0]))
        return [(rock, EnemyAttack(self.front(rock), spec["damage"], parryable=False, dodgeable=True, jumpable=False,
                                   direction=self.d, knockback=spec["knock"], side_push=side, perfect_dodgeable=False))
                for rock in self.rocks if not rock.has_hit]
