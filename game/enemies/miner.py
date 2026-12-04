"""녹슨 곡괭이꾼 (2026-11-30 사용자 결정, 수치는 config 의 MINER_* 시험용 제안값).

지하 미궁의 작은 광부. 공격이 세지만 준비 동작이 크고, 바닥을 찍으면 박힌 곡괭이를 뽑느라 한참 끙끙댄다 (확실한 반격 빈틈).
몸은 1×1 칸. 어그로 규칙은 다른 몬스터와 같다 (한 번에 한 마리).
몬스터형처럼 평타에는 경직이 없고 패링 게이지도 저절로 줄지 않지만, **패링당하면 공격이 끊기고 경직**된다 (사용자 결정).

전투 흐름: 접근 → 큰 준비 동작 → 강한 공격 → 바닥에 박힘 → 곡괭이 뽑기 → 복귀.

행동 고르기 (쉼이 끝날 때, 위에서부터 먼저 맞는 것):
1. 주인공이 몸 앞 한 줄(내려찍기 범위)에 들거나 앞 가로 3칸(휘두르기 범위)에 들면, 쓸 수 있는 근접 기술 중
   가중치로 고름: ① 힘껏 내려찍기 (곧은 줄) / ③ 크게 가로 휘두르기 (옆으로 비껴 있으면 휘두르기만 닿음)
2. 거리 min~max 이고 옆으로 lateral 칸 안이면 → ② 달려 찍기
3. 그 밖에는 주인공 쪽으로 한 칸 걸어감 (막히면 다른 축으로)
준비를 시작한 뒤에는 다른 기술로 바꾸지 않는다.

① 힘껏 내려찍기: 준비 앞부분(track 초)에는 주인공 쪽으로 돌고, 그 뒤 방향 고정. 찍으면 명중과 상관없이 박힘.
② 달려 찍기: 준비 뒤 방향을 고정하고 달림 (몸에는 판정 없음). 앞 reach 칸 안에 주인공이 있거나 다음 칸이 막히면 멈춰
   그 자리에서 짧은 예고 뒤 찍음 (벽 앞에서 멈추므로 벽을 넘지 않고, 범위도 벽 너머를 뺌).
③ 크게 가로 휘두르기: 몸 앞 1칸 × 가로 3칸. 박히지 않고 후딜.
④ 곡괭이 뽑기 (STUCK): pull 초 동안 이동·방향 전환·공격 없음, 모든 방향에서 맞음, 맞아도 시간이 늘거나 줄지 않음.
   뽑히면 반동 (RELEASE) 뒤 쉼. 기절·감전해도 남은 뽑기 시간을 기억했다가 끝나면 마저 뽑는다 (곡괭이가 손에 순간 이동하지 않게).

찍는 순간: 공격을 내고 IMPACT 상태가 된다. 장면이 같은 프레임에 패링 결과를 알려 주므로 (on_parried → 경직),
다음 프레임에도 IMPACT 이면 그때 곡괭이가 박힌다 (패링당한 공격은 박히지 않음).
기절·감전·죽음 때 예고 칸과 판정은 바로 지운다.

게임 로직은 칸 좌표, 시간은 dt(초). pico2d 를 import 하지 않는다 (그리기는 renderer 로만).
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable

from game import config
from game.combat.burn import Burn, BurnFlames, draw_burn
from game.combat.charge import BLACK, WHITE, Charge, StaticField, draw_charge_bar, draw_static
from game.combat.enemy_attack import EnemyAttack
from game.combat.posture import PostureGauge
from game.combat.training_dummy import DamagePopup
from game.effects.effect import SpriteEffect, draw_stun_stars
from game.enemies.pathfind import next_step, sees
from game.enemies.golem import _lerp_color, draw_aggro_mark
from game.enemies.sentinel import segment_frame
from game.world.grid import Grid

Tile = tuple[int, int]

SLAM, RUN, SWEEP = "slam", "run", "sweep"
(DORMANT, WAKING, REST, WALK, WINDUP, RUNNING, STRIKE, IMPACT, RECOVER, STUCK, RELEASE, STAGGER, STUNNED,
 DEAD) = ("dormant", "waking", "rest", "walk", "windup", "running", "strike", "impact", "recover", "stuck", "release",
          "stagger", "stunned", "dead")
PATTERN_RULES = {
    SLAM: {"parryable": False, "dodgeable": True, "jumpable": False},  # 노랑 (퍼펙트 회피 적용)
    RUN: {"parryable": True, "dodgeable": True, "jumpable": False},  # 빨강
    SWEEP: {"parryable": True, "dodgeable": True, "jumpable": False},  # 빨강
}
WARN_KIND = {SLAM: "unparryable", RUN: "parryable", SWEEP: "parryable"}
EMBEDS = (SLAM, RUN)  # 바닥을 찍어 곡괭이가 박히는 기술


class Miner:
    kind = "miner"

    def __init__(self, col: int, row: int, is_wall: Callable[[int, int], bool],
                 rng: random.Random | None = None, dormant: bool = False) -> None:
        self.spawn = (col, row)
        self.respawns = True  # 스테이지 방에서는 False: 죽으면 다시 나타나지 않음 (2026-11-30)
        self.calm = False  # True 면 하던 공격만 마치고 새 행동 없이 쉼 (주인공이 쓰러짐, 2026-12-04 사용자)
        self.starts_dormant = dormant
        self.width, self.height = config.MINER_BODY
        self.is_wall = is_wall
        self.rng = rng or random.Random()
        self.attacks: list[EnemyAttack] = []
        self.effects: list[SpriteEffect] = []
        self.popups: list[DamagePopup] = []
        self.flames = BurnFlames(config.BURN_BODY_MINER)
        self.static = StaticField(config.BURN_BODY_MINER)
        self.burst_now = False
        self.time = 0.0
        self._respawn()

    def _respawn(self) -> None:
        self.col, self.row = self.spawn
        self.homing = False  # 어그로가 풀려 제자리로 돌아가는 중 (2026-12-04)
        self.hp = config.MINER_MAX_HP
        self.burn = Burn()
        self.charge = Charge()
        self.posture = PostureGauge(decays=False)
        self.state = DORMANT if self.starts_dormant else REST
        self.state_left = config.MINER_REST_TIME
        self.pattern: str | None = None
        self.facing: Tile = (0, -1)
        self.aggro_mark_age = -1.0
        self.target_tiles: frozenset[Tile] = frozenset()
        self.flash_left = 0.0
        self.stun_time = 0.0
        self.last_hit_dir: Tile = (0, -1)
        self._move_from = (float(self.col), float(self.row))
        self._move_t = 1.0
        self._move_speed = config.MINER_MOVE_SPEED
        self.walk_distance = 0.0
        self.windup_total = 0.0
        self.locked = False  # 준비 중 방향이 고정됐는지
        self.run_left = 0
        self.slam_cooldown = 0.0
        self.run_cooldown = 0.0
        self.sweep_cooldown = 0.0
        self.stuck_left = 0.0  # 남은 뽑기 시간 (> 0 이면 곡괭이가 박혀 있음, 기절 중에도 남음)
        self.stuck_point: tuple[float, float] | None = None  # 곡괭이 끝이 박힌 자리 (칸 좌표, 그리기용)
        self.squash_left = 0.0
        self.hitstop_left = 0.0  # 맞는 순간 잠깐 멈춤 (휘두르기·찍기)
        self.idle_since = 0.0  # 쉼에 들어선 때 (대기 숨쉬기를 첫 장부터 — 동작이 끝나고 넘어갈 때 튀지 않게)

    # ----- 조회 -----
    @property
    def alive(self) -> bool:
        return self.state != DEAD

    @property
    def dormant(self) -> bool:
        return self.state == DORMANT

    def wake(self) -> None:
        if self.state != DORMANT:
            return
        self.state = WAKING
        self.state_left = config.MINER_WAKE_TIME
        self.aggro_mark_age = 0.0

    @property
    def wake_progress(self) -> float:
        if self.state != WAKING:
            return 1.0
        return 1.0 - max(0.0, self.state_left) / config.MINER_WAKE_TIME

    @property
    def tiles(self) -> frozenset[Tile]:
        if not self.alive:
            return frozenset()
        return frozenset({(self.col, self.row)})

    @property
    def center(self) -> tuple[float, float]:
        return self.col + 0.5, self.row + 0.5

    @property
    def feet_tile(self) -> Tile:
        return self.col, self.row

    @property
    def visual_position(self) -> tuple[float, float]:
        t = self._move_t
        return (self._move_from[0] + (self.col - self._move_from[0]) * t,
                self._move_from[1] + (self.row - self._move_from[1]) * t)

    @property
    def view(self) -> str:
        return {(0, -1): "south", (0, 1): "north", (1, 0): "east", (-1, 0): "west"}[self.facing]

    def distance_to(self, tile: Tile) -> int:
        return max(abs(tile[0] - self.col), abs(tile[1] - self.row))

    @property
    def embedded(self) -> bool:
        """곡괭이가 바닥에 박혀 있는지 (뽑는 중·박힌 채 기절)."""
        return self.stuck_left > 0.0 and self.alive

    # ----- 맞기 -----
    def take_hit(self, damage: int, direction: Tile) -> bool:
        """맞는다. 평타에는 경직이 없고, 뽑는 중이어도 뽑기 시간은 그대로다."""
        if not self.alive:
            return False
        if direction != (0, 0):
            self.last_hit_dir = direction
        self.flash_left = config.MINER_HIT_FLASH_TIME
        self._lose_hp(damage, DamagePopup(damage))
        return True

    def _lose_hp(self, damage: int, popup: DamagePopup) -> None:
        self.hp = max(0, self.hp - damage)
        self.popups.append(popup)
        if self.hp == 0:
            self._die()

    def ignite(self, dark: bool = False) -> None:
        if self.alive:
            self.burn.ignite(dark)

    def add_charge(self, dark: bool = False) -> None:
        if self.alive:
            self.charge.add(dark)

    def discharge(self) -> bool:
        if not self.alive or not self.charge.discharge():
            return False
        if self.state in (WINDUP, RUNNING, STRIKE, IMPACT, RECOVER):
            self._rest()  # 하던 준비·달리기가 끊김 (박힌 곡괭이는 그대로)
        return True

    def _die(self) -> None:
        self.flash_left = 0.0
        self.state = DEAD
        self.state_left = config.MINER_RESPAWN_TIME
        self.pattern = None
        self.target_tiles = frozenset()
        self.stuck_left = 0.0
        self.attacks = []
        self.burn.extinguish()
        self.charge.clear()

    def on_attack_result(self, attack: EnemyAttack, result: str, perfect_dodged: bool) -> None:
        """골렘과 같은 자리에서 장면이 부른다 (쌓는 것이 없음)."""

    def on_perfect_dodged(self, scale: float = 1.0) -> None:
        self._add_posture(config.POSTURE_PERFECT_DODGE_GAIN * scale)  # scale: 패링의 룬 (2026-12-04)

    def on_parried(self, scale: float = 1.0) -> None:
        """달려 찍기·휘두르기가 패링당했다: 공격이 끊기고 경직 (박히지 않음), 게이지 25%, 가득 차면 기절."""
        if not self.alive:
            return
        if self.state in (IMPACT, RECOVER, STRIKE):
            self.state = STAGGER
            self.state_left = config.MINER_PARRY_STAGGER
            self.pattern = None
            self.target_tiles = frozenset()
            self.stuck_left = 0.0
        self._add_posture(config.POSTURE_PARRIED_GAIN * scale)

    def _add_posture(self, amount: float) -> None:
        if self.posture.add(amount) and self.alive:
            if self.state == IMPACT:
                self._embed()  # 박히는 순간에 기절: 곡괭이는 박힌 채로 (기절이 끝나면 마저 뽑음)
            self.state = STUNNED
            self.stun_time = 0.0
            self.pattern = None
            self.target_tiles = frozenset()

    # ----- 로직 -----
    def update(self, dt: float, player_tile: Tile, can_place: Callable[[int, int], bool]) -> None:
        """can_place(col, row): 몸을 그 칸에 둘 수 있는지 (벽·허수아비·주인공·다른 몬스터가 없음)."""
        self.time += dt
        self.attacks, self.effects = [], []
        self.flash_left = max(0.0, self.flash_left - dt)
        self.squash_left = max(0.0, self.squash_left - dt)
        self.slam_cooldown = max(0.0, self.slam_cooldown - dt)
        self.run_cooldown = max(0.0, self.run_cooldown - dt)
        self.sweep_cooldown = max(0.0, self.sweep_cooldown - dt)
        for popup in self.popups:
            popup.age += dt
        self.popups = [p for p in self.popups if p.age < config.DAMAGE_POPUP_TIME]
        burn_damage = self.burn.update(dt)
        if burn_damage and self.alive:
            self._lose_hp(burn_damage, DamagePopup(burn_damage, color=self.burn.text_color))
        self.flames.update(dt, self.burn.visual_time, self.burn.dark)
        self.burst_now = False
        damage = self.charge.update(dt)
        if self.charge.just_burst and self.alive:
            self.burst_now = True
            self.static.burst(self.charge.shock_power)
        if damage and self.alive:
            self._lose_hp(damage, DamagePopup(damage, color=self.charge.text_color,
                                    size=config.PLASMA_STRIKE_TEXT_SIZE if self.charge.just_struck else None))
        self.static.update(dt, self.charge.static_level, self.charge.shocked, self.charge.gather_progress, self.charge.release)
        if self.aggro_mark_age >= 0.0:
            self.aggro_mark_age += dt
            if self.aggro_mark_age > config.AGGRO_MARK_TIME:
                self.aggro_mark_age = -1.0
        self._think(dt, player_tile, can_place)

    def _think(self, dt: float, player_tile: Tile, can_place) -> None:
        if self.charge.frozen and self.alive:
            return  # 전기가 모이는 동안·감전: 굳음 (뽑기 시간도 멈춤)
        if self.hitstop_left > 0.0 and self.alive:
            self.hitstop_left = max(0.0, self.hitstop_left - dt)  # 맞는 순간 잠깐 멈춤 (무게감)
            return
        if self._move_t < 1.0:
            before = self._move_t
            self._move_t = min(1.0, self._move_t + dt * self._move_speed)
            if self.state == WALK:
                self.walk_distance += self._move_t - before
        if self.state == DEAD:
            self.state_left -= dt
            if not self.respawns:
                self.state_left = max(self.state_left, -1.0)  # 죽은 채 남음 (죽음 동작이 끝난 모습)
            elif self.state_left <= 0.0 and can_place(*self.spawn):
                self._respawn()
            return
        if self.state == DORMANT:
            return
        if self.state == WAKING:
            self.state_left -= dt
            if self.state_left <= 0.0:
                self._rest(config.MINER_AFTER_WAKE_REST)
            return
        self.posture.update(dt)
        if self.state == STUNNED:
            self.stun_time += dt
            if not self.posture.is_stunned:
                if self.stuck_left > 0.0:
                    self.state = STUCK  # 박힌 곡괭이를 마저 뽑음
                    self.state_left = self.stuck_left
                else:
                    self._rest()
            return
        if self.state == IMPACT:
            self._embed()  # 패링당하지 않았음: 곡괭이가 바닥에 박힘
            return
        if self.state == STUCK:
            self.stuck_left = max(0.0, self.stuck_left - dt)
            self.state_left = self.stuck_left
            if self.stuck_left <= 0.0:
                self.state = RELEASE
                self.state_left = config.MINER_STUCK["release"]
                self.effects.append(SpriteEffect(config.MINER_DUST_EFFECT, *self._tip_point()))
            return
        self.state_left -= dt
        if self.state == WINDUP:
            if self.pattern == SLAM and not self.locked:
                if self.windup_total - self.state_left >= config.MINER_SLAM["track"]:
                    self.locked = True  # 이제 방향 고정
                else:
                    self.facing = self.desired_facing(player_tile)
                self.target_tiles = self.line_area(self.facing, config.MINER_SLAM["depth"])
            if self.state_left <= 0.0:
                self._release(player_tile)
            return
        if self.state == RUNNING:
            self._update_run(player_tile, can_place)
            return
        if self.state_left > 0.0:
            return
        if self.state == STRIKE:
            self._hit(RUN, config.MINER_RUN["damage"])
        elif self.state in (RECOVER, RELEASE, STAGGER):
            self._rest()
        elif self.state in (REST, WALK) and self._move_t >= 1.0:
            self._decide(player_tile, can_place)

    def _rest(self, seconds: float = config.MINER_REST_TIME) -> None:
        if self.state not in (REST, WALK):
            self.idle_since = self.time
        self.state = REST
        self.state_left = seconds
        self.pattern = None
        self.target_tiles = frozenset()
        self._move_speed = config.MINER_MOVE_SPEED

    def desired_facing(self, player_tile: Tile) -> Tile:
        """주인공 쪽 (차이가 큰 축). 같으면 지금 바라보는 축을 유지."""
        dx = player_tile[0] - self.col
        dy = player_tile[1] - self.row
        horizontal = (1 if dx > 0 else -1, 0)
        vertical = (0, 1 if dy > 0 else -1)
        if dx == 0 and dy == 0:
            return self.facing
        if abs(dx) == abs(dy):
            return self.facing if self.facing in (horizontal, vertical) else horizontal
        return horizontal if abs(dx) > abs(dy) else vertical

    # ----- 범위 -----
    def line_area(self, facing: Tile, depth: int, origin: Tile | None = None) -> frozenset[Tile]:
        """몸 앞 depth 칸 × 1줄 (벽을 만나면 그 너머는 뺌). 몸 칸(origin)도 넣는다
        (2026-12-01 사용자: 주인공이 몬스터와 겹칠 수 있어 몬스터가 자기가 선 칸까지 때리게)."""
        fx, fy = facing
        c, r = origin or (self.col, self.row)
        tiles = [(c, r)]
        for k in range(1, depth + 1):
            tile = (c + fx * k, r + fy * k)
            if self.is_wall(*tile):
                break
            tiles.append(tile)
        return frozenset(tiles)

    def sweep_area(self, facing: Tile) -> frozenset[Tile]:
        """몸 앞 1칸과 몸이 선 줄 × 가로 width 칸 (벽 칸 제외) (2026-12-01 사용자: 범위 너비 그대로 자기가 선 줄까지)."""
        fx, fy = facing
        half = config.MINER_SWEEP["width"] // 2
        front = (self.col + fx, self.row + fy)
        side = (1, 0) if fx == 0 else (0, 1)  # 바라보는 쪽의 옆 방향
        tiles = [(front[0] + side[0] * k, front[1] + side[1] * k) for k in range(-half, half + 1)]
        tiles += [(self.col + side[0] * k, self.row + side[1] * k) for k in range(-half, half + 1)]  # 몸이 선 줄도 가로 width
        return frozenset(t for t in tiles if not self.is_wall(*t))

    # ----- 고르기 -----
    def disengage(self) -> None:
        """어그로가 풀림 (주인공이 너무 멀어짐, 2026-12-04 사용자): 하던 동작을 마친 뒤 제자리로 돌아가 체력을 채우고 휴면."""
        if self.alive and not self.dormant:
            self.homing = True

    def _go_home(self, can_place) -> None:
        """제자리로 한 걸음 (길찾기). 다 왔거나 길이 없으면 제자리에서 처음 상태로 (체력 가득·휴면)."""
        if next_step((self.col, self.row), (self.width, self.height), self.spawn, can_place) is None:
            self._respawn()
            return
        self._walk_toward(self.spawn, can_place)

    def _decide(self, player_tile: Tile, can_place) -> None:
        if self.calm:  # 주인공이 쓰러짐: 새로 다가가거나 공격하지 않고 그 자리에서 쉼
            self._rest()
            return
        if self.homing:  # 어그로가 풀림: 제자리로 돌아감
            self._go_home(can_place)
            return
        if not sees(self, player_tile):  # 벽 너머: 공격하지 않고 길을 돌아 다가감 (2026-12-04 큰 미로)
            self._walk_toward(player_tile, can_place)
            return
        facing = self.desired_facing(player_tile)
        options = []
        if self.slam_cooldown <= 0.0 and player_tile in self.line_area(facing, config.MINER_SLAM["depth"]):
            options.append((SLAM, config.MINER_SLAM["weight"]))
        if self.sweep_cooldown <= 0.0 and player_tile in self.sweep_area(facing):
            options.append((SWEEP, config.MINER_SWEEP["weight"]))
        if options:
            self.facing = facing
            self._start(self._pick(options))
            return
        if self.can_run(player_tile, facing):
            self.facing = facing
            self._start(RUN)
            return
        self._walk_toward(player_tile, can_place)

    def _pick(self, options: list[tuple[str, float]]) -> str:
        total = sum(w for _, w in options)
        x = self.rng.random() * total
        for name, w in options:
            x -= w
            if x <= 0.0:
                return name
        return options[-1][0]

    def can_run(self, player_tile: Tile, facing: Tile) -> bool:
        spec = config.MINER_RUN
        if self.run_cooldown > 0.0:
            return False
        if not spec["min"] <= self.distance_to(player_tile) <= spec["max"]:
            return False
        fx, fy = facing
        dx, dy = player_tile[0] - self.col, player_tile[1] - self.row
        along = dx * fx + dy * fy  # 바라보는 쪽으로 얼마나
        lateral = abs(dx if fx == 0 else dy)  # 옆으로 얼마나
        if along <= 0 or lateral > spec["lateral"]:
            return False
        return not self.is_wall(self.col + fx, self.row + fy)

    def _walk_toward(self, player_tile: Tile, can_place) -> None:
        facing = self.desired_facing(player_tile)
        dx, dy = player_tile[0] - self.col, player_tile[1] - self.row
        other = (0, 1 if dy > 0 else -1) if facing[1] == 0 else (1 if dx > 0 else -1, 0)
        path = next_step((self.col, self.row), (1, 1), player_tile, can_place)  # 벽을 돌아감 (2026-12-04 큰 미로)
        if path is not None and can_place(self.col + path[0], self.row + path[1]):
            self.facing = path
            self._step(*path)
            return
        for step in (facing, other):
            if step == other and (dx if step[0] else dy) == 0:
                continue
            if can_place(self.col + step[0], self.row + step[1]):
                self.facing = step
                self._step(*step)
                return
        self.facing = facing
        self._rest(0.4)

    def _step(self, dx: int, dy: int, speed: float = config.MINER_MOVE_SPEED) -> None:
        self._move_from = (float(self.col), float(self.row))
        self.col += dx
        self.row += dy
        self._move_t = 0.0
        self._move_speed = speed
        if self.state != RUNNING:
            self.state = WALK
            self.state_left = 1.0 / speed

    # ----- 기술 -----
    def _start(self, pattern: str) -> None:
        self.pattern = pattern
        self.state = WINDUP
        self.locked = pattern != SLAM  # 내려찍기만 준비 앞부분에 주인공을 따라 돎
        spec = {SLAM: config.MINER_SLAM, RUN: config.MINER_RUN, SWEEP: config.MINER_SWEEP}[pattern]
        self.windup_total = self.state_left = spec["windup"]
        if pattern == SLAM:
            self.target_tiles = self.line_area(self.facing, spec["depth"])
        elif pattern == SWEEP:
            self.target_tiles = self.sweep_area(self.facing)
        else:  # 달려 찍기: 준비 동안은 달려갈 길을 옅게 보여 줌
            self.target_tiles = self.line_area(self.facing, spec["tiles"] + spec["depth"])

    def _release(self, player_tile: Tile) -> None:
        if self.pattern == SLAM:
            self.slam_cooldown = config.MINER_SLAM["cooldown"]
            self._hit(SLAM, config.MINER_SLAM["damage"])
        elif self.pattern == SWEEP:
            spec = config.MINER_SWEEP
            self.sweep_cooldown = spec["cooldown"]
            self.attacks.append(EnemyAttack(self.target_tiles, spec["damage"], direction=self.facing,
                                            **PATTERN_RULES[SWEEP]))
            self.effects.append(SpriteEffect(config.MINER_SWEEP_ARC[self.view], self.col + 0.5,
                                             self.row + config.MINER_SWEEP_ARC_Y))
            self.hitstop_left = config.MINER_IMPACT["hitstop"]
            self.state = RECOVER
            self.state_left = spec["recover"]
            self.target_tiles = frozenset()
        elif self.pattern == RUN:
            self.run_cooldown = config.MINER_RUN["cooldown"]
            self.state = RUNNING
            self.state_left = 99.0
            self.run_left = config.MINER_RUN["tiles"]
            self.target_tiles = frozenset()

    def _update_run(self, player_tile: Tile, can_place) -> None:
        """한 칸씩 달림 (방향 고정, 몸에는 판정 없음). 찍을 자리에 오면 멈춰 짧은 예고 뒤 찍음."""
        if self._move_t < 1.0:
            return
        spec = config.MINER_RUN
        fx, fy = self.facing
        nxt = (self.col + fx, self.row + fy)
        reach = self.line_area(self.facing, spec["depth"])
        if self.run_left <= 0 or player_tile in reach or not can_place(*nxt):
            self.state = STRIKE  # 벽·몬스터·주인공 앞에서 멈춤: 그 자리에서 찍음 (범위는 벽 앞까지만)
            self.state_left = spec["strike"]
            self.target_tiles = reach
            return
        self.run_left -= 1
        self.effects.append(SpriteEffect(config.MINER_DUST_EFFECT, self.col + 0.5 - fx * 0.3, self.row + 0.15))
        self._step(fx, fy, spec["speed"])

    def _hit(self, pattern: str, damage: int) -> None:
        """곡괭이로 바닥을 찍음: 공격을 내고 IMPACT (다음 프레임에 패링당하지 않았으면 박힘)."""
        tiles = self.target_tiles or self.line_area(self.facing, config.MINER_SLAM["depth"])
        self.attacks.append(EnemyAttack(tiles, damage, direction=self.facing, **PATTERN_RULES[pattern]))
        self.state = IMPACT
        self.state_left = 0.0
        self.target_tiles = frozenset()

    def _embed(self) -> None:
        """곡괭이가 바닥에 박힘: 찍은 자리에 먼지·흔들림, 뽑기 시작."""
        effect = config.MINER_SLAM_EFFECT if self.pattern == SLAM else config.MINER_RUN_SLAM_EFFECT
        self.stuck_point = self._tip_point()
        self.effects.append(SpriteEffect(effect, *self.stuck_point))
        self.squash_left = 0.18
        self.hitstop_left = config.MINER_IMPACT["hitstop"]
        self.stuck_left = config.MINER_STUCK["pull"]
        self.state = STUCK
        self.state_left = self.stuck_left
        self.target_tiles = frozenset()

    def _tip_point(self) -> tuple[float, float]:
        tip = config.MINER_PICK_TIP[self.view]
        return self.col + 0.5 + tip[0], self.row + 0.5 + tip[1]

    @property
    def dead_time(self) -> float:
        return config.MINER_RESPAWN_TIME - self.state_left if self.state == DEAD else 0.0

    # ----- 동작 (그림 고르기) -----
    def _phase(self, total: float) -> float:
        return 1.0 - max(0.0, self.state_left) / total if total > 0 else 1.0

    @property
    def windup_progress(self) -> float:
        if self.state != WINDUP or self.windup_total <= 0.0:
            return 0.0
        return self._phase(self.windup_total)

    @property
    def pose(self) -> tuple[str, float]:
        """지금 그릴 동작 (이름, 진행도 0~1). 그림이 없으면 임시 도형이 같은 값을 쓴다.

        이름: dormant, wake, idle, walk, slam_in, slam_hit, run_in, run, run_hit, sweep_in, sweep_out,
        stuck (반복 당기기), release, stagger, stun, death.
        """
        s = self.state
        if s == DEAD:
            return "death", min(1.0, self.dead_time / config.MINER_DEATH_ANIM_TIME)
        if s == DORMANT:
            return "dormant", 0.0
        if s == WAKING:
            return "wake", self.wake_progress
        if s == STUNNED:
            return ("stuck_stun" if self.stuck_left > 0.0 else "stun"), (self.stun_time / 1.0) % 1.0
        if s == STAGGER:
            return "stagger", self._phase(config.MINER_PARRY_STAGGER)
        if s == STUCK:
            pull = config.MINER_STUCK["pull"]
            elapsed = pull - self.stuck_left
            return "stuck", (elapsed / config.MINER_STUCK["tug_cycle"]) % 1.0
        if s == RELEASE:
            return "release", self._phase(config.MINER_STUCK["release"])
        if s == IMPACT:
            return ("slam_hit" if self.pattern == SLAM else "run_hit"), 1.0
        if self.pattern == SLAM and s == WINDUP:
            return "slam_in", self.windup_progress
        if self.pattern == RUN:
            if s == WINDUP:
                return "run_in", self.windup_progress
            if s == RUNNING:
                return "run", (self.time / 0.4) % 1.0
            if s == STRIKE:
                return "run_hit", self._phase(config.MINER_RUN["strike"]) * 0.9
        if self.pattern == SWEEP:
            if s == WINDUP:
                return "sweep_in", self.windup_progress
            if s == RECOVER:
                return "sweep_out", self._phase(config.MINER_SWEEP["recover"])
        if s == WALK and self._move_t < 1.0:
            return "walk", (self.walk_distance / 2.0) % 1.0
        return "idle", ((self.time - self.idle_since) / 1.6) % 1.0

    # ----- 그리기 -----
    def warning_color(self) -> tuple[int, int, int]:
        faint, strong = config.COLOR_WARN[WARN_KIND[self.pattern]]
        if self.state == STRIKE:
            return strong
        color = _lerp_color(faint, strong, self.windup_progress)
        if self.pattern == RUN and self.state == WINDUP:  # 달려갈 길은 옅게 (실제 판정은 멈춘 자리 앞)
            color = _lerp_color(config.COLOR_BACKGROUND, color, 0.55)
        return color

    def draw_warning(self, renderer, grid: Grid) -> None:
        """바닥: 예고 칸 (내려찍기 노랑, 달려 찍기·휘두르기 빨강)."""
        if self.state in (WINDUP, STRIKE) and self.target_tiles and self.pattern:
            color = self.warning_color()
            for col, row in self.target_tiles:
                renderer.fill_tile(grid, col, row, color, inset=2)

    def draw(self, renderer, grid: Grid) -> None:
        s = config.RENDER_SCALE
        tile = grid.tile_size
        vcol, vrow = self.visual_position
        left, bottom, _, _ = grid.tile_to_pixel_rect(vcol, vrow)
        cx = left + tile / 2
        if not self.alive and self.dead_time > config.MINER_DEATH_TIME:
            return
        jx, jy = (self.charge.shock_jitter if self.alive else (0, 0))
        renderer.fill_shade(cx - 11 * s, bottom + 1 * s, cx + 11 * s, bottom + 5 * s, 0.35)  # 발밑 그림자
        if self.alive:
            draw_burn(renderer, self.flames, cx, bottom, behind=True)
        top = self._draw_body(renderer, cx + jx * s, bottom + jy * s)
        if not self.alive:
            return
        draw_burn(renderer, self.flames, cx, bottom, behind=False)
        draw_static(renderer, self.static, cx, bottom, self.charge.dark_look, self.charge.plasma_look)
        bar_top = top + 6 * s
        if self.state == STUNNED:
            draw_stun_stars(renderer, cx, top + 2 * s, s, self.stun_time)
            bar_top += config.STUN_BAR_LIFT * s
        if self.aggro_mark_age >= 0.0:
            draw_aggro_mark(renderer, self.aggro_mark_age, cx, bar_top + 12 * s)
        if self.state != DORMANT:
            renderer.fill_rect(cx - 16 * s, bar_top, cx + 16 * s, bar_top + 3 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(cx - 16 * s, bar_top, cx - 16 * s + 32 * s * self.hp / config.MINER_MAX_HP,
                               bar_top + 3 * s, config.COLOR_DUMMY_HP)
            renderer.fill_rect(cx - 16 * s, bar_top - 3 * s, cx + 16 * s, bar_top - 1 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(cx - 16 * s, bar_top - 3 * s, cx - 16 * s + 32 * s * self.posture.value,
                               bar_top - 1 * s, config.COLOR_POSTURE)
            draw_charge_bar(renderer, self.charge.bar_value, cx, bar_top - 6 * s, 16 * s, dark=self.charge.dark_look, plasma=self.charge.plasma_look)
        for popup in self.popups:
            rise = popup.age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * tile
            renderer.draw_text(cx - 10 * s, bar_top + 18 * s + rise, str(popup.amount), popup.color, popup.size)

    def _draw_body(self, renderer, cx: float, bottom: float) -> float:
        top = self._draw_sprite(renderer, cx, bottom)
        if top is not None:
            return top
        return self._draw_shapes(renderer, cx, bottom)

    def sprite_frame(self) -> tuple[str, int, bool] | None:
        """(시트 경로, 프레임 번호, 좌우 뒤집기). 그 동작 그림 설정이 없으면 None."""
        name, p = self.pose
        anim = config.MINER_ANIMS.get(name)
        if anim is None:
            return None
        view, flip = self.view, False
        if view == "west":
            view, flip = "east", True
        return str(config.MINER_IMAGE_DIR / f"{anim['sheet']}_{view}.png"), segment_frame(anim["segments"], p), flip

    def _draw_sprite(self, renderer, cx: float, bottom: float) -> float | None:
        picked = self.sprite_frame()
        if picked is None:
            return None
        path, index, flip = picked
        s = config.RENDER_SCALE
        size = config.MINER_SPRITE_SIZE
        foot = bottom - config.MINER_SPRITE_FOOT_MARGIN * s
        head = bottom + config.MINER_SPRITE_HEAD * s
        if self.flash_left > 0.0 and int(self.flash_left / 0.03) % 2 == 0:
            return head
        opacity = 1.0
        if self.state == DEAD:
            opacity = 1.0 - max(0.0, min(1.0, (self.dead_time - 1.4) / 0.6))
        look = self.charge.shock_look if self.alive and self.charge.frozen else None
        if look in (BLACK, WHITE):
            path = path.replace(".png", f"_{'black' if look == BLACK else 'white'}.png")
        squash = 0.1 * self.squash_left / 0.18 if self.squash_left > 0.0 else 0.0
        ox, oy = self.body_offset()
        w, h = round(size * s * (1 + squash)), round(size * s * (1 - squash))
        foot += config.MINER_SPRITE_FOOT_MARGIN * s * squash
        if not renderer.draw_sprite_frame(path, index, size, size, cx + ox * s, foot + oy * s, w, h, flip, opacity):
            return None
        return head

    def body_offset(self) -> tuple[float, float]:
        """그림을 옮기는 만큼 (원본 픽셀). 휘두른 뒤 곡괭이 무게에 몸이 앞으로 끌려갔다 돌아옴,
        힘을 모으는 순간(내려찍기 머리 위·휘두르기 직전)과 박힌 곡괭이를 당기며 버티는 순간에 부르르 떪."""
        imp = config.MINER_IMPACT
        fx, fy = self.facing
        ox = oy = 0.0
        name, p = self.pose
        if self.state == RECOVER and self.pattern == SWEEP:
            t = config.MINER_SWEEP["recover"] - max(0.0, self.state_left)
            if t < imp["drag_time"]:
                push = imp["drag_px"] * math.sin(math.pi * t / imp["drag_time"])
                ox, oy = fx * push, fy * push * 0.5
        shake = (1 if int(self.time * 36) % 2 else -1) * imp["tremble_px"]
        if (name == "slam_in" and 0.5 <= p < 0.86) or (name == "sweep_in" and 0.7 <= p < 0.88):
            ox += shake
        elif name == "stuck" and 0.22 <= p < 0.5:  # 체중을 실어 버팀
            ox += shake * 0.7
        return ox, oy

    def _draw_shapes(self, renderer, cx: float, bottom: float) -> float:
        """그림이 없을 때의 임시 도형 (작업모·몸·곡괭이). 방향과 동작이 읽히게만."""
        s = config.RENDER_SCALE
        col = config.COLOR_MINER
        white = self.flash_left > 0.0 or (self.charge.shock_look == WHITE and self.alive)
        name, p = self.pose
        cloth = config.COLOR_WHITE if white else col["cloth"]
        crouch = {"stuck": 4.0 + 3.0 * math.sin(p * 2 * math.pi), "dormant": 6.0, "death": 12.0 * p}.get(name, 0.0)
        top = bottom + (30 - crouch) * s
        renderer.fill_rect(cx - 7 * s, bottom + 2 * s, cx + 7 * s, top - 6 * s, col["edge"])
        renderer.fill_rect(cx - 6 * s, bottom + 3 * s, cx + 6 * s, top - 7 * s, cloth)
        renderer.fill_rect(cx - 8 * s, top - 8 * s, cx + 8 * s, top, col["edge"])
        renderer.fill_rect(cx - 7 * s, top - 7 * s, cx + 7 * s, top - 1 * s, col["helmet"])
        fx, fy = self.facing
        if fy <= 0:
            renderer.fill_rect(cx - 3 * s + fx * 2 * s, top - 6 * s, cx - 2 * s + fx * 2 * s, top - 5 * s, col["eye"])
            renderer.fill_rect(cx + 2 * s + fx * 2 * s, top - 6 * s, cx + 3 * s + fx * 2 * s, top - 5 * s, col["eye"])
        # 곡괭이: 준비 중 들어 올림, 찍거나 박히면 앞 바닥에
        lift = 0.0
        if name in ("slam_in", "run_in", "sweep_in"):
            lift = 18.0 * min(1.0, p * 1.4)
        down = name in ("stuck", "slam_hit", "run_hit", "stuck_stun", "release")
        hx = cx + (fx * 12 if fx else 9) * s
        if down:
            tip_x, tip_y = cx + fx * 18 * s, bottom + (2 + fy * 6) * s
            renderer.draw_line(cx, bottom + 14 * s, tip_x, tip_y + 6 * s, col["handle"])
            renderer.fill_rect(tip_x - 5 * s, tip_y + 4 * s, tip_x + 5 * s, tip_y + 7 * s, col["iron"])
            renderer.fill_rect(tip_x - 1 * s, tip_y, tip_x + 1 * s, tip_y + 5 * s, col["rust"])
        else:
            y0 = bottom + (6 + lift) * s
            renderer.fill_rect(hx - 1 * s, y0, hx + 1 * s, y0 + 26 * s, col["handle"])
            renderer.fill_rect(hx - 8 * s, y0 + 24 * s, hx + 8 * s, y0 + 28 * s, col["iron"])
            renderer.fill_rect(hx - 9 * s, y0 + 21 * s, hx - 7 * s, y0 + 25 * s, col["rust"])
        return top
