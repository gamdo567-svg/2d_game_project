"""무너진 방패병 (2026-11-21 사용자 결정, 수치는 config 의 SENTINEL_* 시험용 제안값).

지하 미궁의 돌가면 방패병. 몬스터형 (패링당하거나 맞아도 경직 없음, 패링 게이지는 저절로 줄지 않음).
몸은 골렘처럼 1×2 칸: (col, row) 가 발 칸, 그 위 칸까지. 어그로 규칙은 골렘·거미와 같다 (한 번에 한 마리).

- 정면 방어: 공격한 칸이 몸 앞 가장자리보다 앞(바라보는 쪽 반평면)이면 막는다 (blocks). 판정 방향은 그림이 바라보는 방향(facing)과 같다.
  기절(패링 게이지)·벽 충돌 기절·방패를 다시 세우는 동안은 막지 않는다.
- 방향 전환이 느리다: 90° 도는 데 SENTINEL_TURN_TIME 초 (반대쪽은 옆을 거쳐 두 번). 도는 동안은 걷지도 공격하지도 않는다.
  걷기는 바라보는 쪽으로만 한다 (방패를 세운 채 밀고 들어옴).

행동 고르기 (쉼이 끝날 때, 위에서부터 먼저 맞는 것):
1. 바라보는 쪽 찌르기 범위(몸 앞 2칸, 주인공이 있는 몸 줄)에 주인공이 있으면 → ① 짧은 찌르기 (빨강, 패링 가능)
2. 내려찍기 대기가 끝났고 range 칸 안이면 chance 확률로 → ③ 방패 내려찍기 (세 번, 찍을 때마다 충격파 고리. 등 뒤에 붙어도 씀)
3. 돌진 조건(거리 min~max, 주인공이 몸 앞 반평면·옆으로 lateral 칸 안, 앞 min_path 칸이 비어 있음) → ② 방패 돌진 (노랑)
4. 주인공 쪽(큰 축)을 보고 있지 않으면 → 돈다 (90° 씩)
5. 앞 칸이 비어 있으면 → 한 칸 전진. 막혔으면 다른 축으로 돌아 한두 칸 비켜 감 (그래도 막히면 잠깐 쉼)

② 방패 돌진: 출발할 때 방향을 고정한다 (벽으로 유도하는 공략이 되게). 다음 몸 자리에
  - 벽이 있으면 → 즉시 멈추고 벽 충돌 기절 (방패가 옆으로 기울고 몸이 드러남, 정면도 맞음) → 방패를 다시 세움 → 쉼
  - 주인공이 있으면 → 공격 (돌진 길의 옆으로 튕겨 냄: side_push). 한 번 맞힌 뒤에도 주인공이 길에 남아 있으면(회피 무적 등) 멈춤
  - 다른 몬스터·허수아비가 있으면 → 기절 없이 멈춤
  벽 충돌 기절은 돌진에만 쓴다 (기본 전진이 벽에 닿아도 기절하지 않음). 기절이 끝나면 돌진 대기가 다시 걸리고,
  바로 앞이 막혀 있으면 돌진하지 않으므로 같은 벽에 연달아 부딪히지 않는다.
③ 충격파 고리(Shockwave)는 방패병이 갖고 있다가 매 프레임 지나간 칸을 EnemyAttack(패링·회피 불가, 점프로만)으로 낸다.
  이미 나간 고리는 방패병이 기절·감전·죽어도 끝까지 퍼지고, 아직 안 찍은 찍기는 취소된다.
기절·벽 충돌·감전·죽음 때 예고 칸·찌르기·돌진 판정은 바로 지운다 (남은 판정 없음).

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
from game.combat.shockwave import Shockwave
from game.combat.training_dummy import DamagePopup
from game.effects.effect import SpriteEffect, draw_stun_stars
from game.enemies.pathfind import next_step, sees
from game.enemies.golem import _lerp_color, draw_aggro_mark
from game.world.grid import Grid

Tile = tuple[int, int]

THRUST, CHARGE, SLAM = "thrust", "charge", "slam"
DORMANT, WAKING, REST, WALK, TURN, WINDUP, CHARGING, SLAMMING, RECOVER, WALL_STUN, REGAIN, STUNNED, DEAD = (
    "dormant", "waking", "rest", "walk", "turn", "windup", "charging", "slamming", "recover", "wall_stun", "regain",
    "stunned", "dead")
PATTERN_RULES = {
    THRUST: {"parryable": True, "dodgeable": True, "jumpable": False},  # 빨강
    CHARGE: {"parryable": False, "dodgeable": True, "jumpable": False},  # 노랑 (퍼펙트 회피 적용)
    SLAM: {"parryable": False, "dodgeable": False, "jumpable": True},  # 하늘색: 점프로만 넘음
}
WARN_KIND = {THRUST: "parryable", CHARGE: "unparryable", SLAM: "jump_only"}
GUARD_DOWN = (WALL_STUN, REGAIN, STUNNED, DEAD)  # 방패가 기울어 정면도 맞는 상태


def segment_frame(segments, p: float) -> int:
    """구간 (진행도 시작, 끝, 첫 장, 끝 장) 들에서 진행도 p 의 장 번호 (첫 장에서 끝 장으로 고르게, 거꾸로도)."""
    p = max(0.0, min(1.0, p))
    for p0, p1, f0, f1 in segments:
        if p <= p1 or (p0, p1, f0, f1) == segments[-1]:
            u = (p - p0) / (p1 - p0) if p1 > p0 else 1.0
            u = max(0.0, min(1.0, u))
            k = abs(f1 - f0)
            i = min(k, int(u * (k + 1)))
            return f0 + (i if f1 >= f0 else -i)
    return segments[-1][3]


def rotate_toward(facing: Tile, desired: Tile, lateral: float = 0.0) -> Tile:
    """facing 에서 desired 쪽으로 90° 한 번 돈 방향. 반대쪽이면 lateral(주인공이 왼쪽 +)의 부호 쪽으로, 0 이면 왼쪽으로."""
    fx, fy = facing
    left, right = (-fy, fx), (fy, -fx)
    if desired in (left, right):
        return desired
    if desired == facing:
        return facing
    return right if lateral < 0 else left


class Sentinel:
    def __init__(self, col: int, row: int, is_wall: Callable[[int, int], bool],
                 rng: random.Random | None = None, dormant: bool = False) -> None:
        self.spawn = (col, row)
        self.respawns = True  # 스테이지 방에서는 False: 죽으면 다시 나타나지 않음 (2026-11-30)
        self.calm = False  # True 면 하던 공격만 마치고 새 행동 없이 쉼 (주인공이 쓰러짐, 2026-12-04 사용자)
        self.starts_dormant = dormant
        self.width, self.height = config.SENTINEL_BODY
        self.is_wall = is_wall
        self.rng = rng or random.Random()
        self.attacks: list[EnemyAttack] = []
        self.effects: list[SpriteEffect] = []
        self.popups: list[DamagePopup] = []
        self.shockwaves: list[Shockwave] = []
        self.flames = BurnFlames(config.BURN_BODY_SENTINEL)
        self.static = StaticField(config.BURN_BODY_SENTINEL)
        self.burst_now = False
        self.time = 0.0
        self._respawn()

    def _respawn(self) -> None:
        self.col, self.row = self.spawn
        self.homing = False  # 어그로가 풀려 제자리로 돌아가는 중 (2026-12-04)
        self.hp = config.SENTINEL_MAX_HP
        self.burn = Burn()
        self.charge = Charge()
        self.posture = PostureGauge(decays=False)  # 몬스터형
        self.state = DORMANT if self.starts_dormant else REST
        self.state_left = config.SENTINEL_REST_TIME
        self.pattern: str | None = None
        self.facing: Tile = (0, -1)
        self.turn_to: Tile = self.facing
        self.aggro_mark_age = -1.0
        self.target_tiles: frozenset[Tile] = frozenset()
        self.flash_left = 0.0
        self.guard_flash_left = 0.0  # 막은 직후 방패가 번쩍임
        self.stun_time = 0.0
        self.last_hit_dir: Tile = (0, -1)
        self._move_from = (float(self.col), float(self.row))
        self._move_t = 1.0
        self._move_speed = config.SENTINEL_MOVE_SPEED
        self.walk_distance = 0.0
        self.detour: Tile | None = None  # 앞이 막혀 비켜 가는 방향
        self.detour_steps = 0
        # 찌르기
        self.thrust_lane = 0
        # 돌진
        self.charge_cooldown = 0.0
        self.charge_dir: Tile = self.facing
        self.charge_left = 0  # 남은 돌진 칸 수
        self.charge_hit = False  # 이번 돌진에서 이미 주인공을 맞혔는지
        self.crash_point: tuple[float, float] | None = None
        # 내려찍기
        self.slam_cooldown = 0.0
        self.slams_done = 0
        # 임팩트 연출 (2026-11-21 사용자: 임팩트가 없음): 찌른 순간 몸이 앞으로 실림, 찍은 순간 몸이 눌림, 돌진 잔상
        self.lunge_left = 0.0
        self.squash_left = 0.0
        self.trail: list[tuple[float, float, str, int, bool, float]] = []  # 돌진 잔상 (칸 x, y, 시트, 장, 뒤집기, 나이)
        self._trail_clock = 0.0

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
        self.state_left = config.SENTINEL_WAKE_TIME
        self.aggro_mark_age = 0.0

    @property
    def wake_progress(self) -> float:
        if self.state != WAKING:
            return 1.0
        return 1.0 - max(0.0, self.state_left) / config.SENTINEL_WAKE_TIME

    @property
    def tiles(self) -> frozenset[Tile]:
        if not self.alive:
            return frozenset()
        return self.body_tiles(self.col, self.row)

    def body_tiles(self, col: int, row: int) -> frozenset[Tile]:
        return frozenset((col + dx, row + dy) for dx in range(self.width) for dy in range(self.height))

    @property
    def center(self) -> tuple[float, float]:
        return self.col + self.width / 2, self.row + self.height / 2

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
        c, r = tile
        dx = max(self.col - c, 0, c - (self.col + self.width - 1))
        dy = max(self.row - r, 0, r - (self.row + self.height - 1))
        return max(dx, dy)

    @property
    def guard_up(self) -> bool:
        """방패를 세워 정면을 막고 있는지."""
        return self.state not in GUARD_DOWN

    def in_front(self, tile: Tile, facing: Tile | None = None) -> bool:
        """칸이 몸 앞 가장자리보다 앞(바라보는 쪽 반평면)에 있는지."""
        fx, fy = facing or self.facing
        c, r = tile
        if fx > 0:
            return c > self.col + self.width - 1
        if fx < 0:
            return c < self.col
        if fy > 0:
            return r > self.row + self.height - 1
        return r < self.row

    def blocks(self, source: Tile) -> bool:
        """source 칸에서 온 공격을 방패로 막는지 (정면 방어). 칸 단위라 옆·뒤에서 친 공격은 들어간다."""
        return self.alive and self.guard_up and self.in_front(source)

    # ----- 맞기 -----
    def on_blocked(self, direction: Tile) -> None:
        """정면 공격을 막았다: 피해 없음, 방패가 번쩍이고 불꽃·GUARD 글자 (장면이 이펙트를 받아 그림)."""
        self.guard_flash_left = config.SENTINEL_HIT_FLASH_TIME * 1.5
        self.popups.append(DamagePopup(config.SENTINEL_GUARD_POPUP, color=config.COLOR_TEXT_DIM))
        x, y = self.shield_point
        self.effects.append(SpriteEffect(config.SENTINEL_BLOCK_EFFECT, x, y))

    @property
    def shield_point(self) -> tuple[float, float]:
        """방패 앞면 가운데 (칸 좌표, 이펙트 자리)."""
        cx, cy = self.center
        fx, fy = self.facing
        return cx + fx * 0.6, self.row + 1.0 + fy * 0.4

    def take_hit(self, damage: int, direction: Tile) -> bool:
        """맞는다 (막을지는 장면이 blocks 로 먼저 본다). 몬스터형이라 경직은 없다."""
        if not self.alive:
            return False
        if direction != (0, 0):
            self.last_hit_dir = direction
        self.flash_left = config.SENTINEL_HIT_FLASH_TIME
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
        if self.state in (WINDUP, RECOVER, CHARGING, SLAMMING, TURN):
            self._rest()  # 하던 예고·돌진·찍기가 끊김 (이미 나간 충격파는 그대로)
        return True

    def _die(self) -> None:
        self.flash_left = 0.0
        self.state = DEAD
        self.state_left = config.SENTINEL_RESPAWN_TIME
        self.pattern = None
        self.target_tiles = frozenset()
        self.burn.extinguish()
        self.charge.clear()

    def on_attack_result(self, attack: EnemyAttack, result: str, perfect_dodged: bool) -> None:
        """골렘과 같은 자리에서 장면이 부른다 (쌓는 것이 없음)."""

    def on_perfect_dodged(self, scale: float = 1.0) -> None:
        self._add_posture(config.POSTURE_PERFECT_DODGE_GAIN * scale)  # scale: 패링의 룬 (2026-12-04)

    def on_parried(self, scale: float = 1.0) -> None:
        """찌르기가 패링당했다: 게이지 25% (경직 없음), 가득 차면 기절."""
        self._add_posture(config.POSTURE_PARRIED_GAIN * scale)

    def _add_posture(self, amount: float) -> None:
        if self.posture.add(amount) and self.alive:
            self.state = STUNNED
            self.stun_time = 0.0
            self.pattern = None
            self.target_tiles = frozenset()

    # ----- 로직 -----
    def update(self, dt: float, player_tile: Tile, can_place: Callable[[int, int], bool]) -> None:
        """can_place(col, row): 몸(발 칸)을 그 자리에 둘 수 있는지 (벽·허수아비·주인공·다른 몬스터가 없음)."""
        self.time += dt
        self.attacks, self.effects = [], []
        self.flash_left = max(0.0, self.flash_left - dt)
        self.guard_flash_left = max(0.0, self.guard_flash_left - dt)
        self.lunge_left = max(0.0, self.lunge_left - dt)
        self.squash_left = max(0.0, self.squash_left - dt)
        self._update_trail(dt)
        self.charge_cooldown = max(0.0, self.charge_cooldown - dt)
        self.slam_cooldown = max(0.0, self.slam_cooldown - dt)
        for popup in self.popups:
            popup.age += dt
        self.popups = [p for p in self.popups if p.age < config.DAMAGE_POPUP_TIME]
        self._update_shockwaves(dt)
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

    def _update_shockwaves(self, dt: float) -> None:
        """나간 충격파 고리를 퍼뜨리고, 이번에 고리가 지나간 칸을 공격으로 낸다 (방패병이 어떤 상태든 끝까지)."""
        spec = config.SENTINEL_SHOCKWAVE
        for wave in self.shockwaves:
            crossed = wave.update(dt)
            if crossed:
                self.attacks.append(EnemyAttack(crossed, spec["damage"], **PATTERN_RULES[SLAM]))
        self.shockwaves = [w for w in self.shockwaves if not w.finished]

    def _think(self, dt: float, player_tile: Tile, can_place) -> None:
        if self.charge.frozen and self.alive:
            return  # 전기가 모이는 동안·감전: 굳음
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
                self._rest(config.SENTINEL_AFTER_WAKE_REST)
            return
        self.posture.update(dt)
        if self.state == STUNNED:
            self.stun_time += dt
            if not self.posture.is_stunned:
                self._start_regain()
            return
        self.state_left -= dt
        if self.state == CHARGING:
            self._update_charge(player_tile, can_place)
            return
        if self.state == WALL_STUN:
            self.stun_time += dt
            if self.state_left <= 0.0:
                self._start_regain()
            return
        if self.state_left > 0.0:
            return
        if self.state == WINDUP:
            self._release(player_tile)
        elif self.state == SLAMMING:
            self._slam_impact()
        elif self.state == TURN:
            self.facing = self.turn_to
            self._rest(0.0)
            self._decide(player_tile, can_place)
        elif self.state in (RECOVER, REGAIN):
            self._rest()
        elif self.state in (REST, WALK) and self._move_t >= 1.0:
            self._decide(player_tile, can_place)

    def _rest(self, seconds: float = config.SENTINEL_REST_TIME) -> None:
        self.state = REST
        self.state_left = seconds
        self.pattern = None
        self.target_tiles = frozenset()
        self._move_speed = config.SENTINEL_MOVE_SPEED

    def _start_regain(self) -> None:
        """기절이 끝남: 기울었던 방패를 다시 세움 (그동안은 정면도 맞음)."""
        self.state = REGAIN
        self.state_left = config.SENTINEL_WALL_STUN["regain"]
        self.pattern = None
        self.target_tiles = frozenset()

    def desired_facing(self, player_tile: Tile) -> Tile:
        """주인공 쪽 (차이가 큰 축). 같으면 지금 바라보는 축을 유지."""
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        horizontal = (1 if dx > 0 else -1, 0)
        vertical = (0, 1 if dy > 0 else -1)
        if abs(abs(dx) - abs(dy)) < 1e-6:
            return self.facing if self.facing in (horizontal, vertical) else horizontal
        return horizontal if abs(dx) > abs(dy) else vertical

    def _lateral(self, player_tile: Tile, facing: Tile | None = None) -> float:
        """주인공이 바라보는 쪽의 왼쪽으로 얼마나 (몸 가운데 기준, 칸)."""
        fx, fy = facing or self.facing
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        return dx * -fy + dy * fx

    def disengage(self) -> None:
        """어그로가 풀림 (주인공이 너무 멀어짐, 2026-12-04 사용자): 하던 동작을 마친 뒤 제자리로 돌아가 체력을 채우고 휴면."""
        if self.alive and not self.dormant:
            self.homing = True

    def _go_home(self, can_place) -> None:
        """제자리로 한 걸음 (길찾기). 다 왔거나 길이 없으면 제자리에서 처음 상태로 (체력 가득·휴면)."""
        if next_step((self.col, self.row), (self.width, self.height), self.spawn, can_place) is None:
            self._respawn()
            return
        path = next_step((self.col, self.row), (self.width, self.height), self.spawn, can_place)
        if path != self.facing:
            self._start_turn(path, self.spawn)
        elif can_place(self.col + path[0], self.row + path[1]):
            self._step(*path)
        else:
            self._rest(0.5)

    def _decide(self, player_tile: Tile, can_place) -> None:
        if self.calm:  # 주인공이 쓰러짐: 새로 다가가거나 공격하지 않고 그 자리에서 쉼
            self._rest()
            return
        if self.homing:  # 어그로가 풀림: 제자리로 돌아감
            self._go_home(can_place)
            return
        dist = self.distance_to(player_tile)
        seen = sees(self, player_tile)  # 벽 너머면 공격하지 않고 길을 돌아 다가감 (2026-12-04 큰 미로)
        if seen and self.reaches_thrust(player_tile):
            self._start_thrust(player_tile)
            return
        slam = config.SENTINEL_SLAM
        if seen and self.slam_cooldown <= 0.0 and dist <= slam["range"] and self.rng.random() < slam["chance"]:
            self._start_slam()
            return
        if seen and self.can_charge(player_tile):
            self._start_charge()
            return
        desired = self.desired_facing(player_tile)
        path = next_step((self.col, self.row), (self.width, self.height), player_tile, can_place)
        if path is not None:  # 벽을 돌아가는 길 (2026-12-04 큰 미로): 그쪽으로 돌아 걸음 (도는 시간은 그대로)
            self.detour = None
            desired = path
        elif self.detour is not None and self.detour_steps > 0:
            desired = self.detour
        if desired != self.facing:
            self._start_turn(desired, player_tile)
            return
        fx, fy = self.facing
        if can_place(self.col + fx, self.row + fy):
            self._step(fx, fy)
            if self.detour is not None:
                self.detour_steps -= 1
                if self.detour_steps <= 0:
                    self.detour = None
            return
        # 앞이 막힘: 다른 축으로 비켜 간다 (주인공 쪽, 없으면 열린 쪽). 비켜 가는 중에 또 막히면 쉼
        if self.detour is None:
            lateral = self._lateral(player_tile)
            left, right = (-fy, fx), (fy, -fx)
            order = (left, right) if lateral >= 0 else (right, left)
            for side in order:
                if can_place(self.col + side[0], self.row + side[1]):
                    self.detour, self.detour_steps = side, 2
                    self._start_turn(side, player_tile)
                    return
        self.detour = None
        self._rest(0.5)

    def _start_turn(self, desired: Tile, player_tile: Tile) -> None:
        self.state = TURN
        self.state_left = config.SENTINEL_TURN_TIME
        self.turn_to = rotate_toward(self.facing, desired, self._lateral(player_tile))

    def _step(self, dx: int, dy: int, speed: float = config.SENTINEL_MOVE_SPEED) -> None:
        self._move_from = (float(self.col), float(self.row))
        self.col += dx
        self.row += dy
        self._move_t = 0.0
        self._move_speed = speed
        if self.state != CHARGING:
            self.state = WALK
            self.state_left = 1.0 / speed

    # ----- ① 짧은 찌르기 -----
    def lanes(self, facing: Tile | None = None) -> range:
        """몸이 차지한 줄 (바라보는 쪽의 옆 방향 좌표). 옆을 보면 행, 위·아래를 보면 열."""
        fx, _ = facing or self.facing
        if fx != 0:
            return range(self.row, self.row + self.height)
        return range(self.col, self.col + self.width)

    def front_edge(self, facing: Tile | None = None) -> int:
        fx, fy = facing or self.facing
        if fx > 0:
            return self.col + self.width - 1
        if fx < 0:
            return self.col
        if fy > 0:
            return self.row + self.height - 1
        return self.row

    def _front_tile(self, lane: int, k: int, facing: Tile | None = None) -> Tile:
        fx, fy = facing or self.facing
        edge = self.front_edge(facing)
        return (edge + fx * k, lane) if fx != 0 else (lane, edge + fy * k)

    def body_depth(self, facing: Tile | None = None) -> int:
        """바라보는 쪽으로 몸이 몇 칸인지 (앞 가장자리 줄 k=0 부터 뒤로 k=1-깊이 까지가 몸이 선 줄)."""
        fx, _ = facing or self.facing
        return self.width if fx != 0 else self.height

    def thrust_area(self, lane: int) -> frozenset[Tile]:
        """몸 앞 depth 칸 × 발 칸 줄 + 그 줄에서 몸이 선 칸 (2026-12-01 사용자: 겹쳐 선 주인공도 맞게 →
        창은 1 × n 이라 몸 두 칸이 아니라 발 칸 줄 위의 몸 칸만. 옆을 볼 때 1칸, 위아래를 볼 때 몸 두 칸이 그 줄 위)."""
        tiles = {self._front_tile(lane, k) for k in range(1 - self.body_depth(), 1)}
        for k in range(1, config.SENTINEL_THRUST["depth"] + 1):
            tile = self._front_tile(lane, k)
            if self.is_wall(*tile):
                break
            tiles.add(tile)
        return frozenset(tiles)

    def feet_lane(self, facing: Tile | None = None) -> int:
        """발 칸의 줄 (바라보는 쪽의 옆 방향 좌표). 찌르기·돌진 범위의 가운데 줄 — 골렘처럼 발 칸 기준
        (2026-11-21 사용자: 위로 가면 찌르기 히트박스가 달라짐 → 주인공이 있는 몸 줄을 고르던 것을 없앰)."""
        fx, _ = facing or self.facing
        return self.row if fx != 0 else self.col

    def reaches_thrust(self, player_tile: Tile) -> bool:
        """지금 바라보는 쪽 그대로 찌르면 닿는지 (돌지 않는다)."""
        return player_tile in self.thrust_area(self.feet_lane())

    def _start_thrust(self, player_tile: Tile) -> None:
        self.pattern = THRUST
        self.state = WINDUP
        self.state_left = config.SENTINEL_THRUST["windup"]
        self.thrust_lane = self.feet_lane()
        self.target_tiles = self.thrust_area(self.thrust_lane)

    # ----- ② 방패 돌진 -----
    def charge_path(self, facing: Tile | None = None) -> list[frozenset[Tile]]:
        """출발 자리에서 바라보는 쪽으로 한 칸씩 갈 때의 몸 칸들 (벽을 만나기 전까지, 최대 tiles 칸)."""
        fx, fy = facing or self.facing
        path = []
        for k in range(1, config.SENTINEL_CHARGE["tiles"] + 1):
            body = self.body_tiles(self.col + fx * k, self.row + fy * k)
            if any(self.is_wall(*t) for t in body):
                break
            path.append(body)
        return path

    def charge_lanes(self, facing: Tile | None = None) -> range:
        """돌진 범위의 줄: 발 칸 줄을 가운데로 width 칸 (2026-11-21 사용자: 3칸으로 대칭)."""
        half = config.SENTINEL_CHARGE["width"] // 2
        lane = self.feet_lane(facing)
        return range(lane - half, lane + half + 1)

    def charge_front(self, k: int, facing: Tile | None = None) -> frozenset[Tile]:
        """지금 자리에서 k 칸 갔을 때 몸 앞 가장자리 줄 (가로 width 칸, 벽 칸 제외). 돌진이 그 칸에 들어서는 순간 판정."""
        facing = facing or self.charge_dir
        tiles = (self._front_tile(lane, k, facing) for lane in self.charge_lanes(facing))
        return frozenset(t for t in tiles if not self.is_wall(*t))

    def charge_start_area(self, facing: Tile | None = None) -> frozenset[Tile]:
        """출발 자리에서 몸이 선 줄들 (가로 width 칸, 벽 칸 제외) + 몸 칸 (2026-12-01 사용자: 범위 너비 그대로 자기가 선 줄까지)."""
        facing = facing or self.facing
        tiles = {self._front_tile(lane, k, facing) for lane in self.charge_lanes(facing)
                 for k in range(1 - self.body_depth(facing), 1)}
        return frozenset(t for t in tiles if not self.is_wall(*t)) | self.tiles

    def charge_area(self, facing: Tile | None = None) -> frozenset[Tile]:
        """예고 칸: 돌진 길 전체 (줄마다 벽을 만나면 그 너머는 뺌)."""
        facing = facing or self.facing
        tiles = set(self.charge_start_area(facing))
        for lane in self.charge_lanes(facing):
            for k in range(1, len(self.charge_path(facing)) + 1):
                tile = self._front_tile(lane, k, facing)
                if self.is_wall(*tile):
                    break
                tiles.add(tile)
        return frozenset(tiles)

    def can_charge(self, player_tile: Tile) -> bool:
        spec = config.SENTINEL_CHARGE
        if self.charge_cooldown > 0.0:
            return False
        if not spec["min"] <= self.distance_to(player_tile) <= spec["max"]:
            return False
        if not self.in_front(player_tile):
            return False
        lanes = self.charge_lanes()
        fx, _ = self.facing
        value = player_tile[1] if fx != 0 else player_tile[0]
        if not lanes[0] <= value <= lanes[-1]:
            return False
        return len(self.charge_path()) >= spec["min_path"]

    def _start_charge(self) -> None:
        self.pattern = CHARGE
        self.state = WINDUP
        self.state_left = config.SENTINEL_CHARGE["windup"]
        self.charge_dir = self.facing  # 출발할 때 방향 고정
        self.target_tiles = self.charge_area(self.charge_dir)

    def side_push(self, player_tile: Tile) -> Tile:
        """돌진에 맞은 주인공을 튕길 옆 방향: 발 칸 줄 기준 주인공이 있던 쪽. 가운데 줄이면 방패를 든 쪽(왼손 = 왼쪽).
        그쪽이 막혀 있으면 장면이 반대쪽으로 튕긴다."""
        fx, fy = self.charge_dir
        left = (-fy, fx)
        lateral = (player_tile[0] - self.col) * left[0] + (player_tile[1] - self.row) * left[1]
        if lateral == 0:
            return left
        return left if lateral > 0 else (-left[0], -left[1])

    def _update_charge(self, player_tile: Tile, can_place) -> None:
        if self._move_t < 1.0:
            return
        spec = config.SENTINEL_CHARGE
        fx, fy = self.charge_dir
        if self.charge_left <= 0:
            self._recover(spec["recover"])
            return
        nxt = (self.col + fx, self.row + fy)
        body = self.body_tiles(*nxt)
        if any(self.is_wall(*t) for t in body):
            self._crash()
            return
        hit = self.charge_front(1) | body  # 들어설 앞 줄 가로 3칸 + 몸
        if self.charge_left == spec["tiles"]:
            hit |= self.charge_start_area(self.charge_dir)  # 첫 칸: 출발 자리에 겹쳐 선 주인공도 (가로 3칸)
        if player_tile in hit and not self.charge_hit:
            self.charge_hit = True
            self.attacks.append(EnemyAttack(hit, spec["damage"], direction=self.charge_dir, knockback=spec["knock"],
                                            side_push=self.side_push(player_tile), **PATTERN_RULES[CHARGE]))
            return  # 장면이 주인공을 옆으로 튕긴 뒤 다음 프레임에 다시 본다
        if player_tile in body:
            self._recover(spec["recover"])  # 맞힌 뒤에도 길에 남음 (회피 무적·튕길 자리가 없음): 멈춤
            return
        if not can_place(*nxt):
            self._recover(spec["recover"])  # 다른 몬스터·허수아비: 기절 없이 멈춤
            return
        self.charge_left -= 1
        self.effects.append(SpriteEffect(config.SENTINEL_DUST_EFFECT, self.col + 0.5 - fx * 0.3, self.row + 0.15))
        self._step(fx, fy, spec["speed"])

    def _crash(self) -> None:
        """벽 충돌: 즉시 멈추고 방패가 옆으로 기울며 기절 (정면도 맞음). 돌진 대기가 다시 걸린다."""
        fx, fy = self.charge_dir
        cx, cy = self.center
        self.crash_point = (cx + fx * 0.5, self.row + 0.9 + fy * 0.5)
        self.effects.append(SpriteEffect(config.SENTINEL_CRASH_EFFECT, *self.crash_point))
        self.state = WALL_STUN
        self.state_left = config.SENTINEL_WALL_STUN["stun"]
        self.stun_time = 0.0
        self.pattern = None
        self.target_tiles = frozenset()
        self.charge_cooldown = config.SENTINEL_CHARGE["cooldown"]

    # ----- ③ 방패 내려찍기 -----
    def slam_area(self) -> frozenset[Tile]:
        """충격파가 닿을 칸 (예고용): 발 칸 가운데에서 반지름 안, 벽 너머 제외."""
        spec = config.SENTINEL_SHOCKWAVE
        wave = Shockwave(self._slam_center, self.is_wall, spec["speed"], spec["radius"], spec["start"])
        return wave.tiles_ahead(spec["radius"] / spec["speed"])

    @property
    def _slam_center(self) -> tuple[float, float]:
        return self.col + 0.5, self.row + 0.5

    def _start_slam(self) -> None:
        self.pattern = SLAM
        self.state = WINDUP
        self.state_left = config.SENTINEL_SLAM["windup"]
        self.slam_cooldown = config.SENTINEL_SLAM["cooldown"]
        self.slams_done = 0
        self.target_tiles = self.slam_area()

    def _slam_impact(self) -> None:
        """방패 밑단으로 바닥을 찍음: 충격파 고리 하나. 세 번 찍으면 자세를 되돌림."""
        spec, wave = config.SENTINEL_SLAM, config.SENTINEL_SHOCKWAVE
        self.shockwaves.append(Shockwave(self._slam_center, self.is_wall, wave["speed"], wave["radius"], wave["start"]))
        fx, fy = self.facing
        x, y = self.col + 0.5 + fx * 0.55, self.row + 0.35 + fy * 0.45  # 방패 밑단이 닿는 자리
        self.effects.append(SpriteEffect(config.SENTINEL_SLAM_CRACK_EFFECT, x, y))  # 바닥이 갈라지고 판이 솟음
        self.effects.append(SpriteEffect(config.SENTINEL_SLAM_EFFECT, x, y))  # 돌 파편·먼지, 큰 흔들림
        self.squash_left = config.SENTINEL_IMPACT["squash_time"]
        self.slams_done += 1
        self.target_tiles = frozenset()
        if self.slams_done >= spec["count"]:
            self._recover(spec["recover"])
        else:
            self.state = SLAMMING
            self.state_left = spec["interval"]

    # ----- 터짐 -----
    def _release(self, player_tile: Tile) -> None:
        if self.pattern == THRUST:
            spec = config.SENTINEL_THRUST
            self.attacks.append(EnemyAttack(self.target_tiles, spec["damage"], direction=self.facing,
                                            **PATTERN_RULES[THRUST]))
            self.lunge_left = config.SENTINEL_IMPACT["lunge_time"]
            tip = config.SENTINEL_THRUST_TIP[self.view]  # 창끝 자리 (칸, 발 칸 가운데에서)
            self.effects.append(SpriteEffect(config.SENTINEL_THRUST_FLASH[self.view],
                                             self.col + 0.5 + tip[0], self.row + tip[1]))
            self._recover(spec["recover"])
        elif self.pattern == CHARGE:
            self.state = CHARGING
            self.state_left = 99.0
            self.charge_left = config.SENTINEL_CHARGE["tiles"]
            self.charge_hit = False
            self.target_tiles = frozenset()
        elif self.pattern == SLAM:
            self._slam_impact()

    def _recover(self, seconds: float) -> None:
        self.state = RECOVER
        self.state_left = seconds
        self.target_tiles = frozenset()
        self._move_speed = config.SENTINEL_MOVE_SPEED

    @property
    def dead_time(self) -> float:
        return config.SENTINEL_RESPAWN_TIME - self.state_left if self.state == DEAD else 0.0

    # ----- 동작 (그림 고르기) -----
    def _phase(self, total: float) -> float:
        return 1.0 - max(0.0, self.state_left) / total if total > 0 else 1.0

    @property
    def windup_progress(self) -> float:
        if self.state != WINDUP or self.pattern is None:
            return 0.0
        total = {THRUST: config.SENTINEL_THRUST["windup"], CHARGE: config.SENTINEL_CHARGE["windup"],
                 SLAM: config.SENTINEL_SLAM["windup"]}[self.pattern]
        return self._phase(total)

    @property
    def pose(self) -> tuple[str, float]:
        """지금 그릴 동작 (이름, 진행도 0~1). 그림이 없으면 임시 도형이 같은 값을 쓴다.

        이름: dormant, wake, idle, walk, thrust, charge, slam, crash, regain, death.
        thrust: 0~0.5 예고(창을 당김), 0.5~1 찌름·복귀. charge: 0~0.4 준비, 0.4~0.8 돌진(반복), 0.8~1 멈춤.
        slam: 찍기마다 0~1 (들어 올림 → 찍음), 자세 되돌림은 1 에 머묾. crash: 벽 충돌·패링 게이지 기절 (방패가 기욺).
        """
        s = self.state
        if s == DEAD:
            return "death", min(1.0, self.dead_time / config.SENTINEL_DEATH_ANIM_TIME)
        if s == DORMANT:
            return "dormant", 0.0
        if s == WAKING:
            return "wake", self.wake_progress
        if s in (WALL_STUN, STUNNED):
            return "crash", min(1.0, self.stun_time / config.SENTINEL_CRASH_ANIM_TIME)
        if s == REGAIN:
            return "regain", self._phase(config.SENTINEL_WALL_STUN["regain"])
        if self.pattern == THRUST:
            if s == WINDUP:
                return "thrust_in", self.windup_progress
            if s == RECOVER:
                return "thrust_out", self._phase(config.SENTINEL_THRUST["recover"])
        if self.pattern == CHARGE:
            if s == WINDUP:
                return "charge_in", self.windup_progress
            if s == CHARGING:
                return "charge_run", (self.time / config.SENTINEL_IMPACT["run_cycle"]) % 1.0
            if s == RECOVER:
                return "charge_out", self._phase(config.SENTINEL_CHARGE["recover"])
        if self.pattern == SLAM:
            if s == WINDUP:
                return "slam_up", self.windup_progress
            if s == SLAMMING:
                return "slam_again", self._phase(config.SENTINEL_SLAM["interval"])
            if s == RECOVER:
                return "slam_end", 1.0
        if s == WALK and self._move_t < 1.0:
            return "walk", (self.walk_distance / 2.0) % 1.0
        return "idle", (self.time / 1.6) % 1.0

    # ----- 그리기 -----
    def warning_color(self) -> tuple[int, int, int]:
        faint, strong = config.COLOR_WARN[WARN_KIND[self.pattern]]
        return _lerp_color(faint, strong, self.windup_progress)

    def draw_warning(self, renderer, grid: Grid) -> None:
        """바닥: 예고 칸 (찌르기 빨강, 돌진 노랑, 내려찍기 하늘색은 옅게), 충격파 고리와 곧 지나갈 칸."""
        if self.state == WINDUP and self.target_tiles:
            color = self.warning_color()
            if self.pattern == SLAM:  # 넓은 범위라 옅게만 (고리가 실제 판정)
                color = _lerp_color(config.COLOR_BACKGROUND, color, 0.55)
            for col, row in self.target_tiles:
                renderer.fill_tile(grid, col, row, color, inset=2)
        spec = config.SENTINEL_SHOCKWAVE
        faint, strong = config.COLOR_WARN["jump_only"]
        ahead = _lerp_color(faint, strong, 0.45)
        for wave in self.shockwaves:
            for col, row in wave.tiles_ahead(spec["warn_ahead"]):  # 곧 고리가 지나갈 칸 (옅게): 점프할 때
                renderer.fill_tile(grid, col, row, ahead, inset=10)
            self._draw_ring(renderer, grid, wave)

    def _draw_ring(self, renderer, grid: Grid, wave: Shockwave) -> None:
        """퍼지는 고리 그림 (반지름별로 미리 그린 장, assets/concepts/sentinel/build_shockwave.py). 없으면 점으로."""
        spec = config.SENTINEL_RING
        x = grid.origin_x + wave.center[0] * grid.tile_size
        y = grid.origin_y + wave.center[1] * grid.tile_size
        frame = min(spec["frames"] - 1, max(0, round((wave.radius - spec["r0"]) / spec["step"])))
        path = str(spec["dir"] / f"ring_{frame:02d}.png")
        opacity = 1.0 - max(0.0, wave.progress - 0.8) / 0.2 * 0.7  # 끝에서 옅어짐
        if renderer.draw_image_centered(path, x, y, opacity=opacity):
            return
        s = config.RENDER_SCALE
        radius = wave.radius * grid.tile_size
        steps = max(12, int(radius / (3 * s)))
        for k in range(steps):
            a = 2 * math.pi * k / steps
            px, py = x + math.cos(a) * radius, y + math.sin(a) * radius
            renderer.fill_rect(px - s, py - s, px + s, py + s, config.COLOR_SHOCKWAVE[1])

    def draw(self, renderer, grid: Grid) -> None:
        s = config.RENDER_SCALE
        tile = grid.tile_size
        vcol, vrow = self.visual_position
        left, bottom, _, _ = grid.tile_to_pixel_rect(vcol, vrow)
        cx = left + self.width * tile / 2
        if not self.alive and self.dead_time > config.SENTINEL_DEATH_TIME:
            return
        jx, jy = (self.charge.shock_jitter if self.alive else (0, 0))
        renderer.fill_shade(cx - 14 * s, bottom + 1 * s, cx + 14 * s, bottom + 5 * s, 0.35)  # 발밑 그림자
        if self.alive:
            draw_burn(renderer, self.flames, cx, bottom, behind=True)
        self.draw_trail(renderer, grid)
        top = self._draw_body(renderer, cx + jx * s, bottom + jy * s)
        if not self.alive:
            return
        draw_burn(renderer, self.flames, cx, bottom, behind=False)
        draw_static(renderer, self.static, cx, bottom, self.charge.dark_look, self.charge.plasma_look)
        bar_top = top + 6 * s
        if self.state in (STUNNED, WALL_STUN):
            draw_stun_stars(renderer, cx, top + 2 * s, s, self.stun_time)
            bar_top += config.STUN_BAR_LIFT * s
        if self.aggro_mark_age >= 0.0:
            draw_aggro_mark(renderer, self.aggro_mark_age, cx, bar_top + 12 * s)
        if self.state != DORMANT:
            renderer.fill_rect(cx - 20 * s, bar_top, cx + 20 * s, bar_top + 3 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(cx - 20 * s, bar_top, cx - 20 * s + 40 * s * self.hp / config.SENTINEL_MAX_HP,
                               bar_top + 3 * s, config.COLOR_DUMMY_HP)
            renderer.fill_rect(cx - 20 * s, bar_top - 3 * s, cx + 20 * s, bar_top - 1 * s, config.COLOR_BAR_BACK)
            renderer.fill_rect(cx - 20 * s, bar_top - 3 * s, cx - 20 * s + 40 * s * self.posture.value,
                               bar_top - 1 * s, config.COLOR_POSTURE)
            draw_charge_bar(renderer, self.charge.bar_value, cx, bar_top - 6 * s, 20 * s, dark=self.charge.dark_look, plasma=self.charge.plasma_look)
        for popup in self.popups:
            rise = popup.age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * tile
            renderer.draw_text(cx - 10 * s, bar_top + 18 * s + rise, str(popup.amount), popup.color, popup.size)

    def _draw_body(self, renderer, cx: float, bottom: float) -> float:
        """몸 그림 (방향·동작별 시트). 못 읽으면 임시 도형. 머리 꼭대기 높이(화면)를 돌려준다."""
        top = self._draw_sprite(renderer, cx, bottom)
        if top is not None:
            return top
        return self._draw_shapes(renderer, cx, bottom)

    def sprite_frame(self) -> tuple[str, int, bool] | None:
        """(시트 경로, 프레임 번호, 좌우 뒤집기). 그 동작 그림 설정이 없으면 None."""
        name, p = self.pose
        anim = config.SENTINEL_ANIMS.get(name)
        if anim is None:
            return None
        view, flip = self.view, False
        if view == "west":  # 왼쪽은 오른쪽을 뒤집음 (왼손 방패라 east 그림이 방패를 몸 앞 가장자리에 세움)
            view, flip = "east", True
        return str(config.SENTINEL_IMAGE_DIR / f"{anim['sheet']}_{view}.png"), segment_frame(anim["segments"], p), flip

    def _draw_sprite(self, renderer, cx: float, bottom: float) -> float | None:
        picked = self.sprite_frame()
        if picked is None:
            return None
        path, index, flip = picked
        s = config.RENDER_SCALE
        size = config.SENTINEL_SPRITE_SIZE
        foot = bottom - config.SENTINEL_SPRITE_FOOT_MARGIN * s
        ox, oy, squash = self.body_offset(index)
        cx, foot = cx + ox * s, foot + oy * s
        head = bottom + config.SENTINEL_SPRITE_HEAD * s  # 머리 꼭대기 (발 칸 바닥에서)
        if self.flash_left > 0.0 and int(self.flash_left / 0.03) % 2 == 0:
            return head
        opacity = 1.0
        if self.state == DEAD:
            opacity = 1.0 - max(0.0, min(1.0, (self.dead_time - 1.4) / 0.6))
        look = self.charge.shock_look if self.alive and self.charge.frozen else None
        if look in (BLACK, WHITE):
            path = path.replace(".png", f"_{'black' if look == BLACK else 'white'}.png")
        w, h = round(size * s * (1 + squash)), round(size * s * (1 - squash))  # 눌리면 옆으로 퍼지고 낮아짐 (발 밑 기준)
        foot += config.SENTINEL_SPRITE_FOOT_MARGIN * s * squash
        if not renderer.draw_sprite_frame(path, index, size, size, cx, foot, w, h, flip, opacity):
            return None
        return head

    def body_offset(self, index: int) -> tuple[float, float, float]:
        """그림을 옮기는 만큼 (원본 픽셀 x, y)과 눌림 정도 (2026-11-21 사용자: 임팩트가 없음).
        찌른 순간 앞으로 확 실렸다 돌아옴 / 찍은 순간 몸이 눌렸다 펴짐 / 방패를 머리 위로 든 채·돌진 준비 끝에 부들부들 떪 /
        돌진 중 쿵쿵 위아래."""
        imp = config.SENTINEL_IMPACT
        fx, fy = self.facing
        ox = oy = squash = 0.0
        if self.lunge_left > 0.0:
            push = imp["lunge_px"] * math.sin(math.pi * 0.5 * self.lunge_left / imp["lunge_time"])
            ox, oy = fx * push, fy * push * 0.6
        if self.squash_left > 0.0:
            squash = imp["squash"] * self.squash_left / imp["squash_time"]
        if (self.pose[0].split("_")[0], index) in imp["tremble_frames"]:  # 버티며 떪
            ox += (1 if int(self.time * 40) % 2 else -1) * imp["tremble_px"]
        if self.state == CHARGING:
            oy += round(abs(math.sin(self.time * 2 * math.pi / imp["run_cycle"] * 2)) * 2)
        return ox, oy, squash

    def _update_trail(self, dt: float) -> None:
        """돌진하는 동안 지나온 자리에 잔상을 남긴다 (그리기 전용)."""
        imp = config.SENTINEL_IMPACT
        self.trail = [(x, y, p, i, f, a + dt) for x, y, p, i, f, a in self.trail if a + dt < imp["trail_life"]]
        if self.state != CHARGING:
            return
        self._trail_clock -= dt
        if self._trail_clock > 0.0:
            return
        self._trail_clock = imp["trail_every"]
        picked = self.sprite_frame()
        if picked:
            x, y = self.visual_position
            self.trail.append((x, y, picked[0], picked[1], picked[2], 0.0))

    def draw_trail(self, renderer, grid: Grid) -> None:
        """돌진 잔상: 지나온 자리에 검은 그림자가 옅어지며 남음."""
        s, size = config.RENDER_SCALE, config.SENTINEL_SPRITE_SIZE
        life = config.SENTINEL_IMPACT["trail_life"]
        for x, y, path, index, flip, age in self.trail:
            left, bottom, _, _ = grid.tile_to_pixel_rect(x, y)
            cx = left + self.width * grid.tile_size / 2
            foot = bottom - config.SENTINEL_SPRITE_FOOT_MARGIN * s
            renderer.draw_sprite_frame(path.replace(".png", "_black.png"), index, size, size, cx, foot,
                                       size * s, size * s, flip, 0.35 * (1.0 - age / life))

    def _draw_shapes(self, renderer, cx: float, bottom: float) -> float:
        """그림이 없을 때의 임시 도형 (방패·몸·가면·창). 방향과 동작이 읽히게만."""
        s = config.RENDER_SCALE
        col = config.COLOR_SENTINEL
        white = self.flash_left > 0.0 or (self.charge.shock_look == WHITE and self.alive)
        name, p = self.pose
        armor = config.COLOR_WHITE if white else col["armor"]
        crouch = 0.0
        tilt = 0.0  # 방패가 옆으로 기운 정도 (0~1)
        shield_lift = 0.0
        spear_out = 0.0
        if name == "charge":
            crouch = 4.0 * min(1.0, p / 0.4)
        elif name == "slam":
            shield_lift = 14.0 * math.sin(math.pi * min(1.0, p / 0.85) / 2) if p < 0.85 else 14.0 * (1 - (p - 0.85) / 0.15)
        elif name == "thrust":  # 창을 당겼다(예고) 찌르고 천천히 거둠
            spear_out = -4.0 * (p / 0.5) if p < 0.5 else 14.0 * (1.0 - max(0.0, (p - 0.6) / 0.4))
        elif name == "crash":
            tilt = p
        elif name == "regain":
            tilt = 1.0 - p
        elif name in ("dormant", "wake"):
            crouch = 8.0 * (1.0 - (p if name == "wake" else 0.0))
        elif name == "death":
            crouch = 12.0 * p
        top = bottom + (44 - crouch) * s
        fx, fy = self.facing
        # 몸
        renderer.fill_rect(cx - 9 * s, bottom + 2 * s, cx + 9 * s, top - 8 * s, col["edge"])
        renderer.fill_rect(cx - 8 * s, bottom + 3 * s, cx + 8 * s, top - 9 * s, armor)
        renderer.fill_rect(cx - 8 * s, bottom + 10 * s, cx + 8 * s, bottom + 16 * s, col["cloth"])
        # 가면 (뒤를 보면 투구 뒤)
        renderer.fill_rect(cx - 6 * s, top - 10 * s, cx + 6 * s, top, col["edge"])
        renderer.fill_rect(cx - 5 * s, top - 9 * s, cx + 5 * s, top - 1 * s, col["mask"])
        if fy <= 0:
            ex = fx * 2 * s
            renderer.fill_rect(cx - 3 * s + ex, top - 5 * s, cx - 1 * s + ex, top - 4 * s, col["eye"])
            renderer.fill_rect(cx + 1 * s + ex, top - 5 * s, cx + 3 * s + ex, top - 4 * s, col["eye"])
        # 창 (오른손: 정면이면 화면 왼쪽, 옆이면 몸 뒤쪽 높이)
        if fx != 0:
            sx = cx + fx * (4 + spear_out) * s
            renderer.fill_rect(min(cx, sx + fx * 10 * s), bottom + 16 * s, max(cx, sx + fx * 10 * s), bottom + 18 * s,
                               col["shaft"])
            tip = sx + fx * 10 * s
            renderer.fill_rect(tip - 2 * s, bottom + 15 * s, tip + 2 * s, bottom + 19 * s, col["spear"])
        else:
            side = -1 if fy < 0 else 1
            sx = cx + side * 11 * s
            renderer.fill_rect(sx - 1 * s, bottom + 2 * s, sx + 1 * s, top + (4 + spear_out) * s, col["shaft"])
            renderer.fill_rect(sx - 2 * s, top + (4 + spear_out) * s, sx + 2 * s, top + (9 + spear_out) * s, col["spear"])
        # 방패 (바라보는 쪽 앞. 기울면 옆으로 눕고 몸이 드러남)
        shield = config.COLOR_WHITE if self.guard_flash_left > 0.0 else col["shield"]
        if fy == 0:
            x0 = cx + fx * (9 + 6 * tilt) * s
            x1 = x0 + fx * 5 * s
            h = (34 - 16 * tilt) * s
        elif fy < 0:
            x0, x1 = cx - (10 - 14 * tilt) * s, cx + (10 + 6 * tilt) * s
            h = (34 - 18 * tilt) * s
        else:
            x0, x1 = cx - 10 * s, cx + 10 * s
            h = 30 * s
        lo, hi = min(x0, x1), max(x0, x1)
        y0 = bottom + (1 + shield_lift) * s
        if fy > 0:  # 뒤를 보면 방패는 몸 너머 (몸 위에 다시 몸을 그림)
            renderer.fill_rect(lo - 1 * s, y0, hi + 1 * s, y0 + h, col["edge"])
            renderer.fill_rect(lo, y0 + 1 * s, hi, y0 + h - 1 * s, shield)
            renderer.fill_rect(cx - 8 * s, bottom + 3 * s, cx + 8 * s, top - 9 * s, armor)
            renderer.fill_rect(cx - 8 * s, bottom + 10 * s, cx + 8 * s, bottom + 16 * s, col["cloth"])
        else:
            renderer.fill_rect(lo - 1 * s, y0, hi + 1 * s, y0 + h, col["edge"])
            renderer.fill_rect(lo, y0 + 1 * s, hi, y0 + h - 1 * s, shield)
            renderer.fill_rect(lo, y0 + h - 4 * s, hi, y0 + h - 2 * s, col["rim"])
        return top
