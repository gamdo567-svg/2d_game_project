"""골렘: 첫 일반 몬스터 (몬스터형: 패링당하거나 맞아도 경직 없음). 2026-11-17 사용자 결정, 수치는 임시값.

- 1×2칸(발 칸과 그 위 한 칸)을 차지한다 (2026-11-17 사용자 요청으로 2×2 → 3×3 → 1×2). 주인공이 멀면 천천히 다가오고, 거리에 따라 패턴을 고른다.
    가까우면(GOLEM_NEAR) ① 두 손 내려찍기·② 앞차기·③ 한 발 내려찍기 중 하나, 중간(GOLEM_MID)이면 ② 앞차기 또는 다가감.
    ①·②·③ 은 주인공 칸이 실제 범위에 들 때만 고르고, 닿는 것이 없으면 다가간다 (2026-11-18 사용자 지적),
    더 멀면 다가감. 걸을 때는 쉬지 않고 이어서 걷는다.
    ④ 코어 레이저는 레이저 스택(막지 못한 빨강·노랑 공격 수)이 GOLEM_LASER_STACKS 만큼 쌓였거나
    주인공이 GOLEM_LASER_FAR 칸보다 멀면 쓴다 (2026-11-18 사용자 결정). 쏘면 스택은 0.
- 패턴마다 예고(windup) → 터짐(EnemyAttack 을 attacks 에 넣음) → 자세 되돌림(recover) → 쉼(rest).
    ① 앞 3×3, 패링 가능  ② 앞 가로 3 × 앞으로 4, 패링 불가·회피 무적 가능  ③ 중심 7×7, 점프로만 피함
    범위의 기준은 발 칸(몸 맨 아래 줄 가운데)이고, 그 칸 바로 앞부터 늘린다 (2026-11-17 사용자 결정). ①·② 가로 3 은 대칭,
    짝수 너비(③ 8)는 남는 한 줄을 아래(왼쪽)에, 주인공이 위(오른쪽)에 있으면 그쪽에 붙인다.
    ④ 4초 동안 조준점이 주인공을 그대로 따라오다(발사 순간까지) 조준점에서 4×4 폭발 (벽 칸 제외), 회피 무적으로 피함.
    레이저는 벽을 통과하지 않는다: 코어에서 주인공으로 쏜 줄이 벽에 막히면 그 앞 칸이 조준점 (2026-11-18 사용자 요청)
- 패링당하면 패링 게이지가 25% 차고(경직 없음), 가득 차면 2초 기절한다 (PostureGauge). 몬스터형이라 게이지는 저절로 줄지 않는다.
- 체력이 다하면 코어가 꺼지고 돌덩이가 무너져 사라진 뒤(죽음 동작), GOLEM_RESPAWN_TIME 뒤 처음 자리에 다시 나타난다.
게임 로직은 칸 좌표로 하고, 모든 시간은 dt(초). 그리기는 draw(renderer, grid) 에서 한다: 바라보는 방향(상하좌우)의
그림(assets/images/golem, 원본 96×96 을 2배)을 발 밑이 발 칸 바닥 가운데에 오게 그리고, 그림을 못 읽으면 부위별 임시 도형.
"""
from __future__ import annotations

import math
import random
from collections.abc import Callable

from game import config
from game.enemies.pathfind import next_step, sees
from game.combat.enemy_attack import HIT, PARRIED, EnemyAttack
from game.physics.raycast import first_open_stop
from game.combat.posture import PostureGauge
from game.combat.burn import Burn, BurnFlames, draw_burn
from game.combat.charge import BLACK, WHITE, Charge, StaticField, draw_charge_bar, draw_charge_glow, draw_static
from game.combat.training_dummy import DamagePopup
from game.effects.effect import SpriteEffect, draw_stun_stars
from game.world.grid import Grid

SLAM, KICK, STOMP, LASER = "slam", "kick", "stomp", "laser"
REST, WALK, WINDUP, RECOVER, STUNNED, DEAD = "rest", "walk", "windup", "recover", "stunned", "dead"
DORMANT, WAKING = "dormant", "waking"  # 휴면(코어 꺼짐, 고개 숙임) → 깨어남 (2026-11-20 어그로 시스템)
PATTERNS = {SLAM: config.GOLEM_SLAM, KICK: config.GOLEM_KICK, STOMP: config.GOLEM_STOMP, LASER: config.GOLEM_LASER}
# 패턴별로 피하는 방법: 패링 가능 / 회피 무적으로 피함 / 점프(공중)로 피함
PATTERN_RULES = {
    SLAM: {"parryable": True, "dodgeable": True, "jumpable": False},
    KICK: {"parryable": False, "dodgeable": True, "jumpable": False},
    STOMP: {"parryable": False, "dodgeable": False, "jumpable": True},
    LASER: {"parryable": False, "dodgeable": True, "jumpable": False},
}


def warning_kind(pattern: str) -> str:
    """예고 칸 색 종류: 패링 가능(빨강) / 패링 불가(노랑) / 점프로만 피함(하늘색)."""
    rules = PATTERN_RULES[pattern]
    if rules["parryable"]:
        return "parryable"
    if rules["jumpable"] and not rules["dodgeable"]:
        return "jump_only"
    return "unparryable"

Tile = tuple[int, int]


def aggro_mark_pose(age: float) -> dict:
    """붉은 ! 의 모습 (2026-11-20 사용자: ! 애니메이션이 부족함 → 더 살아 있게).

    - 0 ~ 0.10초: 머리 위로 쭉 늘어나며 솟구침 (가로 0.5→0.8, 세로 0→1.5, 8 픽셀 위로)
    - 0.10 ~ 0.22초: 떨어져 내려앉으며 납작하게 눌림 (가로 1.4, 세로 0.65)
    - 그 뒤: 용수철처럼 출렁이다 제 크기, 좌우로 흔들림(최대 12°, 점점 줄어듦)
    - 처음 0.15초 하얗게 번쩍, 0.08 ~ 0.35초 둘레로 강조선이 퍼지며 사라짐
    - 끝 AGGRO_MARK_FADE_TIME 초: 살짝 떠오르며 옅어짐
    돌려주는 값: sx, sy (크기 배율), lift (원본 픽셀, 위로), angle (도, 반시계 +), opacity, flash (0~1), burst (0~1 또는 None).
    """
    up, land = 0.10, 0.22
    if age < up:
        t = age / up
        sx, sy, lift = 0.5 + 0.3 * t, 1.5 * math.sin(t * math.pi / 2), 8 * t
    elif age < land:
        t = (age - up) / (land - up)
        sx, sy, lift = 0.8 + 0.6 * t, 1.5 - 0.85 * t, 8 * (1 - t * t)
    else:
        t = age - land  # 눌린 자세(1.4, 0.65)에서 감쇠 진동하며 1 로
        decay = math.exp(-t * 9)
        wave = math.cos(t * 26)
        sx, sy, lift = 1 + 0.4 * decay * wave, 1 - 0.35 * decay * wave, 0.0
    angle = 0.0
    if age >= land:
        t = age - land
        angle = 12 * math.exp(-t * 7) * math.sin(t * 34)
    fade_start = config.AGGRO_MARK_TIME - config.AGGRO_MARK_FADE_TIME
    opacity = 1.0
    if age > fade_start:
        k = min(1.0, (age - fade_start) / config.AGGRO_MARK_FADE_TIME)
        opacity, lift = 1 - k, lift + 6 * k
    flash = max(0.0, 1 - age / 0.15)
    burst = (age - 0.08) / 0.27 if 0.08 <= age <= 0.35 else None
    return {"sx": sx, "sy": sy, "lift": lift, "angle": angle, "opacity": opacity, "flash": flash, "burst": burst}


def _spread(low: int, high: int, total: int, toward: int) -> tuple[int, int]:
    """[low, high] 를 total 칸으로 넓힐 때 양쪽(작은 쪽, 큰 쪽)에 붙일 칸 수. 똑같이 나누고, 남는 1칸은
    기본으로 작은 쪽(아래·왼쪽)에, 주인공(toward)이 범위보다 큰 쪽(위·오른쪽)에 있을 때만 큰 쪽에 붙인다.
    (2026-11-17 사용자 요청: 주인공이 골렘과 같은 줄일 때 남는 줄이 위로 붙어 범위가 한 칸 올라가 보였음)"""
    extra = total - (high - low + 1)
    before = after = extra // 2
    if extra % 2:
        if toward > high:
            after += 1
        else:
            before += 1
    return before, after


def _lerp_color(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Golem:
    def __init__(self, col: int, row: int, is_wall: Callable[[int, int], bool],
                 rng: random.Random | None = None, dormant: bool = False) -> None:
        self.spawn = (col, row)
        self.respawns = True  # 스테이지 방에서는 False: 죽으면 다시 나타나지 않음 (2026-11-30)
        self.calm = False  # True 면 하던 공격만 마치고 새 행동 없이 쉼 (주인공이 쓰러짐, 2026-12-04 사용자)
        self.starts_dormant = dormant  # True 면 휴면으로 시작하고, 죽었다 다시 나타날 때도 휴면 (어그로 시스템)
        self.aggro_mark_age = -1.0  # 붉은 ! 가 뜬 뒤 흐른 시간 (음수면 없음)
        self.width, self.height = config.GOLEM_BODY  # 몸 칸 수 (가로, 세로). (col, row) 가 왼쪽 아래 = 발 칸
        self.is_wall = is_wall
        self.rng = rng or random.Random()
        self.attacks: list[EnemyAttack] = []  # 이번 프레임에 터진 공격 (장면이 주인공에게 전달)
        self.effects: list[SpriteEffect] = []  # 이번 프레임에 시작한 이펙트 (장면이 받아서 재생)
        self.popups: list[DamagePopup] = []
        self.flames = BurnFlames(config.BURN_BODY_GOLEM)
        self.static = StaticField(config.BURN_BODY_GOLEM)  # 정전기·감전 번개
        self.burst_now = False  # 이번 프레임에 모인 전기가 터졌는지 (장면이 화면을 흔듦)
        self._respawn()

    def _respawn(self) -> None:
        self.col, self.row = self.spawn
        self.homing = False  # 어그로가 풀려 제자리로 돌아가는 중 (2026-12-04)
        self.hp = config.GOLEM_MAX_HP
        self.burn = Burn()  # 불 속성 칼에 맞으면 불이 붙음 (몬스터형, 회피가 없어 다 탈 때까지 탐)
        self.charge = Charge()  # 전기 속성 칼에 맞으면 파란 게이지가 참 (방전하면 감전)
        self.posture = PostureGauge(decays=False)  # 몬스터형: 패링 게이지가 저절로 줄지 않음
        self.state = DORMANT if self.starts_dormant else REST
        self.state_left = config.GOLEM_REST_TIME
        self.pattern: str | None = None
        self.facing: Tile = (-1, 0)
        self.aggro_mark_age = -1.0
        self.target_tiles: frozenset[Tile] = frozenset()  # 예고 중인 공격 범위
        self.aim = (float(self.col), float(self.row))  # 레이저 조준점 (칸 좌표, 실수)
        self.beam_tiles: frozenset[Tile] = frozenset()
        self.beam_left = 0.0
        self.flash_left = 0.0
        self.stun_time = 0.0  # 기절한 뒤 지난 시간 (기절 별 이펙트 재생용)
        self.laser_stacks = 0  # 막지 못한 빨강·노랑 공격 수 (GOLEM_LASER_STACKS 면 다음은 레이저)
        self._move_from = (float(self.col), float(self.row))
        self._move_t = 1.0
        self.walk_distance = 0.0

    # ----- 조회 -----
    @property
    def alive(self) -> bool:
        return self.state != DEAD

    @property
    def dormant(self) -> bool:
        """휴면 중 (어그로가 끌리지 않음)."""
        return self.state == DORMANT

    @property
    def wake_progress(self) -> float:
        """깨어나는 진행도 0~1 (깨어나는 중이 아니면 1)."""
        if self.state != WAKING:
            return 1.0
        return 1.0 - max(0.0, self.state_left) / config.GOLEM_WAKE_TIME

    def wake(self) -> None:
        """어그로가 끌림: 휴면이면 코어가 켜지며 깨어나고 머리 위에 붉은 ! 가 뜬다."""
        if self.state != DORMANT:
            return
        self.state = WAKING
        self.state_left = config.GOLEM_WAKE_TIME
        self.aggro_mark_age = 0.0

    @property
    def tiles(self) -> frozenset[Tile]:
        """차지한 칸 (죽어 있으면 없음)."""
        if not self.alive:
            return frozenset()
        return frozenset((self.col + dx, self.row + dy) for dx in range(self.width) for dy in range(self.height))

    @property
    def center(self) -> tuple[float, float]:
        """몸 가운데 (칸 좌표, 실수: 칸 (c, r) 의 가운데가 (c + 0.5, r + 0.5))."""
        return self.col + self.width / 2, self.row + self.height / 2

    @property
    def visual_position(self) -> tuple[float, float]:
        t = self._move_t
        return (self._move_from[0] + (self.col - self._move_from[0]) * t,
                self._move_from[1] + (self.row - self._move_from[1]) * t)

    @property
    def recover_progress(self) -> float:
        """공격이 터진 뒤 자세 되돌림 진행도 (0~1). 되돌림 중이 아니면 0."""
        if self.state != RECOVER:
            return 0.0
        return 1.0 - max(0.0, self.state_left) / config.GOLEM_RECOVER_TIME

    @property
    def attack_anim(self) -> tuple[str, dict] | None:
        """지금 패턴의 동작 그림 (그림 이름, 설정). 그림이 있는 패턴(①·②·③)만, 없으면 None."""
        if self.pattern == STOMP:
            return "stomp", config.GOLEM_STOMP_ANIM
        if self.pattern == SLAM:
            return "slam", config.GOLEM_SLAM_ANIM
        if self.pattern == KICK:
            return "kick", config.GOLEM_KICK_ANIM
        return None

    @property
    def attack_frame(self) -> int | None:
        """공격 동작 그림 번호 (①·②·③ 의 예고·자세 되돌림 중에만). 다른 때는 None (서 있는 그림)."""
        if self.attack_anim is None:
            return None
        anim = self.attack_anim[1]
        if self.state == WINDUP:
            frames, ends, p = anim["windup_frames"], anim["windup_ends"], self.windup_progress
        elif self.state == RECOVER:
            frames, ends, p = anim["recover_frames"], anim["recover_ends"], self.recover_progress
        else:
            return None
        return frames[next(i for i, end in enumerate(ends) if p < end or end == 1.0)]

    @property
    def walk_frame(self) -> int | None:
        """걷기 그림 번호 (한 칸 옮겨 가는 중에만). 걸은 거리로 고르므로 발이 바닥에서 미끄러지지 않는다."""
        if self._move_t >= 1.0 or not self.alive:
            return None
        anim = config.GOLEM_WALK_ANIM
        return int(self.walk_distance / anim["tiles_per_cycle"] * anim["frames"]) % anim["frames"]

    @property
    def death_frame(self) -> int | None:
        """죽음 동작 그림 번호 (죽은 뒤 동작을 다 보여 줄 때까지). 다 보여 줬거나 살아 있으면 None."""
        if self.state != DEAD:
            return None
        anim = config.GOLEM_DEATH_ANIM
        index = int((config.GOLEM_RESPAWN_TIME - self.state_left) * anim["fps"])
        return index if index < anim["frames"] else None

    @property
    def stun_frame(self) -> int | None:
        """기절 동작 그림 번호 (기절 중에만): 휘청 → 무릎 → (풀리기 직전) 일어섬. 다른 때는 None."""
        if self.state != STUNNED:
            return None
        anim = config.GOLEM_STUN_ANIM
        left = self.posture.stun_left
        if left <= anim["exit_time"]:
            frames, p = anim["exit_frames"], 1.0 - left / anim["exit_time"]
        elif self.stun_time < anim["enter_time"]:
            frames, p = anim["enter_frames"], self.stun_time / anim["enter_time"]
        else:
            return anim["kneel_frame"]
        return frames[min(len(frames) - 1, int(p * len(frames)))]

    @property
    def stomp_frame(self) -> int | None:
        """③ 발 구르기 동작 그림 번호 (attack_frame 중 ③ 만)."""
        return self.attack_frame if self.pattern == STOMP else None

    @property
    def attack_squash(self) -> float:
        """착지 순간 눌림 정도 (0 = 없음). 그림을 옆으로 넓히고 위아래로 줄이는 비율."""
        if self.attack_anim is None or self.state != RECOVER:
            return 0.0
        anim = self.attack_anim[1]
        return anim["squash"] if self.recover_progress < anim["squash_until"] else 0.0

    @property
    def stomp_squash(self) -> float:
        return self.attack_squash if self.pattern == STOMP else 0.0

    @property
    def windup_progress(self) -> float:
        if self.state != WINDUP or self.pattern is None:
            return 0.0
        total = PATTERNS[self.pattern]["windup"]
        return 1.0 - self.state_left / total

    def distance_to(self, tile: Tile) -> int:
        """몸에서 칸까지의 거리 (몸에 붙은 칸 = 1). 가로·세로 중 큰 쪽."""
        c, r = tile
        dx = max(self.col - c, 0, c - (self.col + self.width - 1))
        dy = max(self.row - r, 0, r - (self.row + self.height - 1))
        return max(dx, dy)

    # ----- 맞기 -----
    def take_hit(self, damage: int, direction: Tile) -> bool:
        """주인공의 공격을 맞는다. 몬스터형이라 경직은 없다."""
        if not self.alive:
            return False
        self.hp = max(0, self.hp - damage)
        self.flash_left = config.GOLEM_HIT_FLASH_TIME
        self.popups.append(DamagePopup(damage))
        if self.hp == 0:
            self._die()
        return True

    def ignite(self, dark: bool = False) -> None:
        """불 속성 공격에 맞음 (take_hit 다음에 부름). 죽었으면 붙지 않는다."""
        if self.alive:
            self.burn.ignite(dark)

    def add_charge(self, dark: bool = False) -> None:
        """전기 속성 공격에 맞음 (take_hit 다음에 부름): 파란 게이지가 찬다. 죽었으면 차지 않는다."""
        if self.alive:
            self.charge.add(dark)

    def discharge(self) -> bool:
        """주인공이 검의 번개를 껐다: 쌓인 전기가 모이기 시작한다 (굳음, 하던 공격 예고는 끊김).
        모임이 끝나면 update 에서 터지며 피해를 받고 감전된다. 게이지가 있었으면 True."""
        if not self.alive or not self.charge.discharge():
            return False
        if self.state in (WINDUP, RECOVER):
            self._rest()  # 예고·자세 되돌림이 끊김 (감전이 끝나면 쉬었다가 다시 고름)
            self.beam_tiles = frozenset()
        return True

    def _shock_burst(self) -> None:
        """모인 전기가 터짐: 흰 섬광·사방으로 터지는 번개·불티 (장면이 burst_now 를 보고 화면을 흔듦). 피해는 감전 동안 나눠서."""
        self.burst_now = True
        self.static.burst(self.charge.shock_power)

    def _shock_damage(self, damage: int) -> None:
        """감전 동안 빠르게 나눠 깎이는 피해 (하늘색 숫자가 연달아 튐)."""
        self.hp = max(0, self.hp - damage)
        self.popups.append(DamagePopup(damage, color=self.charge.text_color,
                                    size=config.PLASMA_STRIKE_TEXT_SIZE if self.charge.just_struck else None))
        if self.hp == 0:
            self._die()

    def _die(self) -> None:
        self.state = DEAD
        self.state_left = config.GOLEM_RESPAWN_TIME
        self.target_tiles = frozenset()
        self.beam_tiles = frozenset()
        self.burn.extinguish()
        self.charge.clear()

    def on_attack_result(self, attack: EnemyAttack, result: str, perfect_dodged: bool) -> None:
        """방금 터진 공격의 결과(HIT/PARRIED/AVOIDED/MISSED)로 레이저 스택을 쌓는다 (2026-11-18 사용자 결정).

        빨강(패링 가능)은 패링으로, 노랑(패링 불가·회피 가능)은 퍼펙트 회피로 막아야 한다. 걸어서 범위 밖으로 피했거나
        그냥 회피했으면 한 스택. 맞았으면(HIT) 이미 피해를 받았으니 쌓지 않는다 (2026-11-18 사용자 요청).
        하늘색(점프로만 피함)과 레이저 자신은 세지 않는다.
        """
        if self.pattern == LASER or attack.jumpable or result == HIT:
            return
        blocked = result == PARRIED if attack.parryable else perfect_dodged
        if not blocked:
            self.laser_stacks = min(config.GOLEM_LASER_STACKS, self.laser_stacks + 1)

    @property
    def laser_charged(self) -> bool:
        return self.laser_stacks >= config.GOLEM_LASER_STACKS

    def on_perfect_dodged(self, scale: float = 1.0) -> None:
        """공격이 퍼펙트 회피당했다 (2026-11-18 사용자 요청): 패링당한 것처럼 게이지가 차고, 가득 차면 기절."""
        self._add_posture(config.POSTURE_PERFECT_DODGE_GAIN * scale)  # scale: 패링의 룬 (2026-12-04)

    def on_parried(self, scale: float = 1.0) -> None:
        """① 내려찍기가 패링당했다: 게이지 25%, 가득 차면 기절 (경직은 없음)."""
        self._add_posture(config.POSTURE_PARRIED_GAIN * scale)

    def _add_posture(self, amount: float) -> None:
        if self.posture.add(amount):
            self.state = STUNNED
            self.stun_time = 0.0
            self.target_tiles = frozenset()

    # ----- 로직 -----
    def update(self, dt: float, player_tile: Tile, can_place: Callable[[int, int], bool]) -> None:
        """can_place(col, row): 골렘의 왼쪽 아래 칸을 그 자리에 둘 수 있는지 (몸 칸이 모두 비어 있는지)."""
        self.attacks = []
        self.effects = []
        self.flash_left = max(0.0, self.flash_left - dt)
        self.beam_left = max(0.0, self.beam_left - dt)
        if self.beam_left == 0.0:
            self.beam_tiles = frozenset()
        for popup in self.popups:
            popup.age += dt
        self.popups = [p for p in self.popups if p.age < config.DAMAGE_POPUP_TIME]
        burn_damage = self.burn.update(dt)
        if burn_damage and self.alive:  # 불 피해: 체력만 깎임 (숫자는 주황)
            self.hp = max(0, self.hp - burn_damage)
            self.popups.append(DamagePopup(burn_damage, color=self.burn.text_color))
            if self.hp == 0:
                self._die()
        self.flames.update(dt, self.burn.visual_time, self.burn.dark)
        self.burst_now = False
        damage = self.charge.update(dt)
        if self.charge.just_burst and self.alive:
            self._shock_burst()
        if damage and self.alive:
            self._shock_damage(damage)
        self.static.update(dt, self.charge.static_level, self.charge.shocked, self.charge.gather_progress, self.charge.release)
        if self.charge.frozen and self.alive:
            return  # 전기가 모이는 동안·감전: 그 자리에 굳어 아무것도 하지 않음 (걷던 칸도 멈춤)
        if self._move_t < 1.0:
            before = self._move_t
            self._move_t = min(1.0, self._move_t + dt * config.GOLEM_MOVE_SPEED)
            self.walk_distance += self._move_t - before  # 걸은 칸 수 (걷기 그림 고르기용)

        if self.aggro_mark_age >= 0.0:
            self.aggro_mark_age += dt
            if self.aggro_mark_age > config.AGGRO_MARK_TIME:
                self.aggro_mark_age = -1.0
        if self.state == DEAD:
            self.state_left -= dt
            if not self.respawns:
                self.state_left = max(self.state_left, -1.0)  # 죽은 채 남음 (죽음 동작이 끝난 모습)
            elif self.state_left <= 0.0 and can_place(*self.spawn):
                self._respawn()
            return
        if self.state == DORMANT:
            return  # 휴면: 가만히 서 있음 (맞거나 다가가면 장면이 어그로를 정해 깨운다)
        if self.state == WAKING:
            self.state_left -= dt
            if self.state_left <= 0.0:
                self._rest(config.GOLEM_AFTER_WAKE_REST)
            return
        self.posture.update(dt)
        if self.state == STUNNED:
            self.stun_time += dt
            if not self.posture.is_stunned:
                self._rest()
            return

        self.state_left -= dt
        if self.state == WINDUP and self.pattern == LASER:
            self._follow_aim(dt, player_tile)
            self.target_tiles = self.laser_tiles()  # 터질 범위가 조준점을 따라다니며 예고된다
        if self.state_left > 0.0:
            return
        if self.state == WINDUP:
            self._release()
        elif self.state == RECOVER:
            self._rest()
        elif self.state in (REST, WALK) and self._move_t >= 1.0:
            self._decide(player_tile, can_place)

    def _rest(self, seconds: float = config.GOLEM_REST_TIME) -> None:
        self.state = REST
        self.state_left = seconds
        self.pattern = None
        self.target_tiles = frozenset()

    def disengage(self) -> None:
        """어그로가 풀림 (주인공이 너무 멀어짐, 2026-12-04 사용자): 하던 동작을 마친 뒤 제자리로 돌아가 체력을 채우고 휴면."""
        if self.alive and not self.dormant:
            self.homing = True

    def _go_home(self, can_place) -> None:
        """제자리로 한 걸음 (길찾기). 다 왔거나 길이 없으면 제자리에서 처음 상태로 (체력 가득·휴면)."""
        if next_step((self.col, self.row), (self.width, self.height), self.spawn, can_place) is None:
            self._respawn()
            return
        if not self._step_toward(self.spawn, can_place):
            self._rest(0.5)

    def _decide(self, player_tile: Tile, can_place: Callable[[int, int], bool]) -> None:
        if self.calm:  # 주인공이 쓰러짐: 새로 다가가거나 공격하지 않고 그 자리에서 쉼
            self._rest()
            return
        if self.homing:  # 어그로가 풀림: 제자리로 돌아감
            self._go_home(can_place)
            return
        dist = self.distance_to(player_tile)
        seen = sees(self, player_tile)
        # 스택이 찬 레이저는 벽 너머로도 쏨 (벽에 막혀 그 앞에서 터짐, 2026-11-18). 멀어서 쏘는 레이저는 보일 때만 (2026-12-04 큰 미로:
        # 벽 너머 멀리 있으면 쏘지 않고 길을 돌아 다가감)
        if config.GOLEM_LASER_ENABLED and (self.laser_charged or (seen and dist > config.GOLEM_LASER_FAR)):
            self._windup(LASER, player_tile)
        elif not seen:  # 벽 너머: 공격하지 않고 길을 돌아 다가감
            if not self._step_toward(player_tile, can_place):
                self._rest(0.5)
        elif dist <= config.GOLEM_NEAR and (near := [p for p in (SLAM, KICK, STOMP) if self.reaches(p, player_tile)]):
            self._windup(self.rng.choice(near), player_tile)
        elif (dist <= config.GOLEM_MID and self.reaches(KICK, player_tile)
              and self.rng.random() < config.GOLEM_KICK_CHANCE):
            self._windup(KICK, player_tile)
        elif not self._step_toward(player_tile, can_place):
            if self.reaches(KICK, player_tile):
                self._windup(KICK, player_tile)  # 길이 막혔지만 차기는 닿는다
            else:
                self._rest(0.5)  # 길이 막혀 있으면 잠깐 쉬고 다시 판단

    def reaches(self, pattern: str, player_tile: Tile) -> bool:
        """지금 이 패턴을 쓰면 주인공 칸이 범위 안에 드는지 (2026-11-18 사용자 지적: 닿지도 않는 거리에서 차기를 함).
        거리만 보지 않고 실제 범위(①·② 바라볼 쪽 앞, ③ 발 칸 둘레)를 계산해 본다."""
        facing = self.facing
        self._face(player_tile)
        if pattern == STOMP:
            tiles = self.stomp_area(player_tile)
        else:
            spec = PATTERNS[pattern]
            tiles = self.front_area(spec["width"], spec["depth"], player_tile)
        self.facing = facing
        return player_tile in tiles

    def _step_toward(self, player_tile: Tile, can_place: Callable[[int, int], bool]) -> bool:
        """주인공 쪽으로 한 칸 걷는다: 길찾기(BFS)로 벽을 돌아가는 첫걸음 (2026-12-04 큰 미로), 길이 없으면 차이가 큰 축 먼저.
        못 가면 False."""
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        steps = [(int(math.copysign(1, dx)), 0), (0, int(math.copysign(1, dy)))]
        if abs(dy) > abs(dx):
            steps.reverse()
        path = next_step((self.col, self.row), (self.width, self.height), player_tile, can_place)
        if path is not None:
            steps.insert(0, path)
        for sx, sy in steps:
            if (sx, sy) != (0, 0) and can_place(self.col + sx, self.row + sy):
                self._move_from = (float(self.col), float(self.row))
                self.col += sx
                self.row += sy
                self._move_t = 0.0
                self.facing = (sx, sy)
                self.state = WALK
                self.state_left = 1.0 / config.GOLEM_MOVE_SPEED
                return True
        return False

    def _face(self, player_tile: Tile) -> None:
        cx, cy = self.center
        dx = player_tile[0] + 0.5 - cx
        dy = player_tile[1] + 0.5 - cy
        if abs(dx) >= abs(dy):
            self.facing = (1 if dx > 0 else -1, 0)
        else:
            self.facing = (0, 1 if dy > 0 else -1)

    def _windup(self, pattern: str, player_tile: Tile) -> None:
        self.pattern = pattern
        self.state = WINDUP
        self.state_left = PATTERNS[pattern]["windup"]
        self._face(player_tile)
        if pattern in (SLAM, KICK):
            spec = PATTERNS[pattern]
            self.target_tiles = self.front_area(spec["width"], spec["depth"], player_tile)
        elif pattern == STOMP:
            self.target_tiles = self.stomp_area(player_tile)
        else:
            self.aim = self._laser_aim(player_tile)
            self.target_tiles = self.laser_tiles()

    @property
    def feet_tile(self) -> Tile:
        """공격 기준 칸: 몸 맨 아래 줄 가운데 (그림의 발 밑). 2026-11-17 사용자 결정: 범위는 이 칸 바로 앞부터."""
        return self.col + self.width // 2, self.row

    def front_area(self, width: int, depth: int, player_tile: Tile) -> frozenset[Tile]:
        """발 칸(feet_tile) 바로 앞부터 바라보는 쪽으로 (가로 width × 앞으로 depth) 칸. 가로는 발 칸을 가운데로
        양옆에 똑같이 늘리고, 짝수라 남는 한 줄은 아래(왼쪽)에, 주인공이 위(오른쪽)에 있으면 그쪽에 붙인다 (_spread).
        측면 그림이 몸 3칸보다 좁아 범위가 몸 칸과 겹칠 수 있다 (사용자 결정). 몸 칸도 넣는다 (2026-12-01 사용자: 주인공이 몬스터와 겹칠 수 있어 몬스터가 자기가 선 칸까지 때리게)."""
        fx, fy = self.facing
        foot_col, foot_row = self.feet_tile
        if fx != 0:
            first, toward = foot_row, player_tile[1]
        else:
            first, toward = foot_col, player_tile[0]
        before, after = _spread(first, first, width, toward)
        lanes = range(first - before, first + 1 + after)
        tiles = set()
        for lane in lanes:
            for k in range(-1, depth):  # k=-1 은 발 칸 줄 (2026-12-01 사용자: 범위 너비 그대로 자기가 선 줄까지). 줄마다 벽을 만나면 그 너머는 맞지 않는다
                if fx > 0:
                    tile = (foot_col + 1 + k, lane)
                elif fx < 0:
                    tile = (foot_col - 1 - k, lane)
                elif fy > 0:
                    tile = (lane, foot_row + 1 + k)
                else:
                    tile = (lane, foot_row - 1 - k)
                if self.is_wall(*tile):
                    break
                tiles.add(tile)
        return frozenset(tiles) | self.tiles

    def stomp_area(self, player_tile: Tile) -> frozenset[Tile]:
        """발 칸(feet_tile)을 가운데에 둔 정사각형 (GOLEM_STOMP size × size). 남는 한 줄은 아래(왼쪽),
        주인공이 위(오른쪽)이면 그쪽에 붙인다 (_spread). 벽 칸 제외."""
        n = config.GOLEM_STOMP["size"]
        fc, fr = self.feet_tile
        left, right = _spread(fc, fc, n, player_tile[0])
        down, up = _spread(fr, fr, n, player_tile[1])
        return frozenset((c, r) for c in range(fc - left, fc + 1 + right)
                         for r in range(fr - down, fr + 1 + up) if not self.is_wall(c, r))

    def _follow_aim(self, dt: float, player_tile: Tile) -> None:
        """레이저 조준점이 발사 순간까지 주인공을 그대로 따라온다 (걸어서는 못 피하고 회피 무적으로 피한다)."""
        self.aim = self._laser_aim(player_tile)
        self._face(player_tile)

    def _laser_aim(self, player_tile: Tile) -> tuple[float, float]:
        """레이저 조준점: 몸 가운데(코어)에서 주인공 칸 가운데로 쏜 줄이 벽에 막히면 그 앞 칸 가운데
        (2026-11-18 사용자 요청: 벽을 통과하지 않게, 레이캐스트). 막히지 않으면 주인공 칸 가운데."""
        target = (player_tile[0] + 0.5, player_tile[1] + 0.5)
        return first_open_stop(self.center, target, self.is_wall)[0]

    def laser_tiles(self) -> frozenset[Tile]:
        """조준점을 가운데로 한 size × size 폭발 칸. 벽 칸과, 조준점에서 보아 벽 너머인 칸은 뺀다
        (2026-11-18 사용자 요청: 레이저가 벽을 통과하지 않게. 폭발도 벽을 넘지 않는다)."""
        n = config.GOLEM_LASER["size"]
        left = math.floor(self.aim[0] - n / 2)
        bottom = math.floor(self.aim[1] - n / 2)
        return frozenset((c, r) for c in range(left, left + n) for r in range(bottom, bottom + n)
                         if not self.is_wall(c, r)
                         and not first_open_stop(self.aim, (c + 0.5, r + 0.5), self.is_wall)[1])

    def _release(self) -> None:
        spec = PATTERNS[self.pattern]
        tiles = self.target_tiles
        if self.pattern == LASER:
            tiles = self.beam_tiles = self.laser_tiles()  # 폭발 칸 (잠깐 보여 줌)
            self.beam_left = spec["beam_time"]
            self.laser_stacks = 0
            # 조준점 폭발 (흰 섬광·충격 고리·불꽃, 화면 흔들림)
            self.effects.append(SpriteEffect(config.GOLEM_LASER_BLAST_EFFECT, self.aim[0], self.aim[1]))
        self.attacks.append(EnemyAttack(tiles, spec["damage"], direction=self.facing, **PATTERN_RULES[self.pattern]))
        if self.pattern == STOMP:
            # 발 구르기: 발 칸 가운데에서 바닥이 갈라지는 이펙트 + 화면 흔들림
            fc, fr = self.feet_tile
            self.effects.append(SpriteEffect(config.GOLEM_STOMP_EFFECT, fc + 0.5, fr + 0.5))
        elif self.pattern == SLAM and tiles:
            # 두 손 내려찍기: 앞 범위 칸들의 가운데에서 금·돌 파편·먼지 + 약한 흔들림
            cx = sum(c for c, _ in tiles) / len(tiles) + 0.5
            cy = sum(r for _, r in tiles) / len(tiles) + 0.5
            self.effects.append(SpriteEffect(config.GOLEM_SLAM_EFFECT, cx, cy))
        self.state = RECOVER
        self.state_left = config.GOLEM_RECOVER_TIME
        self.target_tiles = frozenset()

    # ----- 그리기 (임시 도형: 팔·다리·몸통·코어를 나눠 그림) -----
    def draw_warning(self, renderer, grid: Grid) -> None:
        """공격 예고 칸과 레이저 (주인공·골렘보다 먼저, 바닥에 그린다)."""
        if self.state == WINDUP and self.target_tiles:
            color = self.warning_color()
            for col, row in self.target_tiles:
                renderer.fill_tile(grid, col, row, color, inset=2)
        if self.beam_tiles:
            beam = config.COLOR_WARN[warning_kind(LASER)][1]
            for col, row in self.beam_tiles:
                renderer.fill_tile(grid, col, row, beam, inset=8)

    def warning_color(self) -> tuple[int, int, int]:
        """지금 예고 중인 공격의 색 (종류별 색, 터지기 직전일수록 진하게)."""
        faint, strong = config.COLOR_WARN[warning_kind(self.pattern)]
        return _lerp_color(faint, strong, self.windup_progress)

    @property
    def view(self) -> str:
        """바라보는 방향의 그림 이름 (상하좌우만, 대각선 그림은 쓰지 않음)."""
        return {(0, -1): "south", (0, 1): "north", (1, 0): "east", (-1, 0): "west"}[self.facing]

    def sprite_path(self) -> str:
        return str(config.GOLEM_IMAGE_DIR / f"{self.view}.png")

    def dormant_sprite_path(self) -> str:
        return str(config.GOLEM_IMAGE_DIR / f"dormant_{self.view}.png")

    def wake_sprite_path(self) -> str:
        return str(config.GOLEM_IMAGE_DIR / f"wake_{self.view}.png")

    def draw(self, renderer, grid: Grid) -> None:
        """그림(방향별 서 있는 그림)을 그리고, 못 읽으면 부위별 임시 도형을 그린다. 그 위에 조준선·막대·글자.

        ③ 발 구르기만 동작 그림이 있다 (무릎 들기 → 쾅 → 반동). 나머지 공격은 아직 서 있는 그림을 쓰고,
        예고 칸·조준선 같은 효과만 보여 준다.
        """
        s = config.RENDER_SCALE
        tile = grid.tile_size
        vcol, vrow = self.visual_position
        left, bottom, _, _ = grid.tile_to_pixel_rect(vcol, vrow)
        cx = left + self.width * tile / 2
        if not self.alive:
            # 죽음: 코어가 꺼지고 돌덩이가 무너져 사라지는 그림만 (막대·글자 없음)
            frame = self.death_frame
            if frame is not None:
                self._draw_anim(renderer, self.attack_sprite_path("death"), config.GOLEM_DEATH_ANIM, frame, cx, bottom)
            return
        draw_burn(renderer, self.flames, cx, bottom, behind=True)
        if self._draw_sprite(renderer, cx, bottom):
            core_y = bottom + 40 * s
            bar_top = bottom + (config.GOLEM_SPRITE_SIZE - config.GOLEM_SPRITE_FOOT_MARGIN[self.view]
                                - config.GOLEM_SPRITE_HEAD_ROW + 4) * s
        else:
            core_y = self._draw_shapes(renderer, cx, bottom)
            bar_top = bottom + 66 * s
        draw_burn(renderer, self.flames, cx, bottom, behind=False)  # 타는 불꽃·불티·연기
        draw_static(renderer, self.static, cx, bottom, self.charge.dark_look, self.charge.plasma_look)  # 정전기·감전 번개
        if self._draw_laser(renderer, grid, cx, bottom):
            pass
        elif self.state == WINDUP and self.pattern == LASER:
            # 그림이 없을 때(임시 도형): 조준선만
            ax, ay = grid.tile_to_pixel(self.aim[0] - 0.5, self.aim[1] - 0.5)
            renderer.draw_line(cx, core_y, ax, ay, self.warning_color())
        if self.state == STUNNED:
            # 기절: 머리 꼭대기에서 별이 돈다 (공용 이펙트). 막대는 링 위로 올린다.
            # 무릎을 꿇으면 머리가 내려간 만큼 별·막대도 내린다
            frame = self.stun_frame
            bar_top -= config.GOLEM_STUN_ANIM["head_drop"][frame] * s if frame is not None else 0
            head_top = bar_top - 4 * s
            draw_stun_stars(renderer, cx, head_top + 2 * s, s, self.stun_time)
            bar_top += config.STUN_BAR_LIFT * s
        if self.aggro_mark_age >= 0.0:  # 어그로가 끌린 순간: 머리 위에 붉은 ! (aggro_mark_pose 참고)
            self._draw_aggro_mark(renderer, cx, bar_top + 12 * s)
        if self.state == DORMANT:
            for popup in self.popups:  # 휴면 중에는 막대 없이 피해 숫자만
                rise = popup.age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * tile
                renderer.draw_text(cx - 6 * s, bar_top + 18 * s + rise, str(popup.amount), popup.color, popup.size)
            return
        # 체력·패링 게이지 막대 (머리 위)
        renderer.fill_rect(cx - 26 * s, bar_top, cx + 26 * s, bar_top + 3 * s, config.COLOR_BAR_BACK)
        renderer.fill_rect(cx - 26 * s, bar_top, cx - 26 * s + 52 * s * self.hp / config.GOLEM_MAX_HP, bar_top + 3 * s,
                           config.COLOR_DUMMY_HP)
        renderer.fill_rect(cx - 26 * s, bar_top - 3 * s, cx + 26 * s, bar_top - 1 * s, config.COLOR_BAR_BACK)
        renderer.fill_rect(cx - 26 * s, bar_top - 3 * s, cx - 26 * s + 52 * s * self.posture.value, bar_top - 1 * s,
                           config.COLOR_POSTURE)
        draw_charge_bar(renderer, self.charge.bar_value, cx, bar_top - 6 * s, 26 * s, dark=self.charge.dark_look, plasma=self.charge.plasma_look)  # 파란 전기 게이지 (찼을 때만)
        for popup in self.popups:
            rise = popup.age / config.DAMAGE_POPUP_TIME * config.DAMAGE_POPUP_RISE * tile
            renderer.draw_text(cx - 6 * s, bar_top + 18 * s + rise, str(popup.amount), popup.color, popup.size)

    def _draw_aggro_mark(self, renderer, cx: float, base_y: float) -> None:
        draw_aggro_mark(renderer, self.aggro_mark_age, cx, base_y)

    def _draw_sprite(self, renderer, cx: float, bottom: float) -> bool:
        """방향별 그림을 발 밑이 발 칸 바닥 가운데에 오도록 그린다. 맞으면 깜빡인다. 그림을 못 읽으면 False.

        ①·②·③ 예고·자세 되돌림 중에는 그 공격 동작 그림, 한 칸 걸어가는 중에는 걷기 그림을 쓰고,
        그 그림을 못 읽으면 서 있는 그림을 쓴다.
        """
        size, s = config.GOLEM_SPRITE_SIZE, config.RENDER_SCALE
        if self.charge.frozen:
            # 모임: 서 있는 그림이 굳어 파르르 떨며 파랗게 달아오름 (안의 전기가 모임)
            # 감전: 서 있는 그림 · 검은 그림자(밝은 뼈) · 흰 그림(진한 뼈)을 번갈아, 몸을 감싼 전기 테두리, 파르르 떨림 (만화처럼)
            look = self.charge.shock_look
            base = str(config.GOLEM_IMAGE_DIR / f"shock_{self.view}")
            layers = {BLACK: [base + "_black.png", base + "_bones_light.png"],
                      WHITE: [base + "_white.png", base + "_bones_dark.png"]}.get(look, [self.sprite_path()])
            if self.charge.shock_rim:
                layers.insert(0, base + f"_rim{self.charge.rim_suffix}.png")  # 검은 번개 보라·플라즈마 분홍
            jx, jy = self.charge.shock_jitter
            foot = bottom - config.GOLEM_SPRITE_FOOT_MARGIN[self.view] * s + jy * s
            drawn = False
            for path in layers:
                drawn = bool(renderer.draw_sprite_frame(path, 0, size, size, cx + jx * s, foot, size * s, size * s)) or drawn
            glow = base + f"_charge{self.charge.rim_suffix}.png"
            draw_charge_glow(renderer, self.charge, glow, 0, (size, size), cx + jx * s, foot)
            return drawn
        if self.flash_left > 0.0 and int(self.flash_left / 0.03) % 2 == 0:
            return True  # 맞은 직후 깜빡임: 이 순간은 그리지 않음 (그림이 있다고 보고 임시 도형도 그리지 않음)
        foot = bottom - config.GOLEM_SPRITE_FOOT_MARGIN[self.view] * s
        if self.state == DORMANT:  # 휴면: 코어가 꺼지고 고개를 숙인 회색빛 그림
            return bool(renderer.draw_sprite_frame(self.dormant_sprite_path(), 0, size, size,
                                                   cx, foot, size * s, size * s))
        if self.state == WAKING:  # 깨어남: 코어가 켜지며 고개를 듦 (회색빛이 점점 빠짐)
            frame = min(config.GOLEM_WAKE_FRAMES - 1, int(self.wake_progress * config.GOLEM_WAKE_FRAMES))
            return bool(renderer.draw_sprite_frame(self.wake_sprite_path(), frame, size, size,
                                                   cx, foot, size * s, size * s))
        frame = self.stun_frame
        if frame is not None and self._draw_anim(renderer, self.attack_sprite_path("stun"), config.GOLEM_STUN_ANIM,
                                                 frame, cx, bottom):
            return True
        frame = self.attack_frame
        if frame is not None:
            name, anim = self.attack_anim
            if self._draw_anim(renderer, self.attack_sprite_path(name), anim, frame, cx, bottom, self.attack_squash):
                return True
        frame = self.walk_frame
        if frame is not None and self._draw_anim(renderer, self.walk_sprite_path(), config.GOLEM_WALK_ANIM,
                                                 frame, cx, bottom):
            return True
        return bool(renderer.draw_sprite_frame(
            self.sprite_path(), 0, size, size,
            cx, bottom - config.GOLEM_SPRITE_FOOT_MARGIN[self.view] * s, size * s, size * s,
        ))

    @property
    def laser_charge_frames(self) -> tuple[int, int] | None:
        """충전 그림 번호 (빛 알갱이, 구). ④ 예고 중에만. 빛 알갱이는 지난 시간으로 실제 속도로 돌고,
        구는 충전 진행도로 커진다 (2026-11-18 사용자 요청: 빛이 뚝뚝 끊기지 않고 자연스럽게 모이게)."""
        if not (self.state == WINDUP and self.pattern == LASER):
            return None
        spec = config.GOLEM_LASER_CHARGE
        elapsed = config.GOLEM_LASER["windup"] - max(0.0, self.state_left)
        motes = int(elapsed * spec["motes_fps"]) % spec["motes_frames"]
        orb = min(spec["orb_frames"] - 1, int(self.windup_progress * spec["orb_frames"]))
        return motes, orb

    def _draw_laser(self, renderer, grid: Grid, cx: float, bottom: float) -> bool:
        """④ 충전 구(코어)·조준선, 발사 직후 하얀 레이저 (코어 → 조준점). 그린 것이 있으면 True."""
        spec, s = config.GOLEM_LASER_CHARGE, config.RENDER_SCALE
        ox, oy = spec["core"][self.view]
        core_x, core_y = cx + ox * s, bottom + oy * s
        ax, ay = grid.tile_to_pixel(self.aim[0] - 0.5, self.aim[1] - 0.5)
        frames = self.laser_charge_frames
        if frames is not None:
            renderer.draw_line(core_x, core_y, ax, ay, self.warning_color())  # 조준선 (노랑, 발사가 가까울수록 진하게)
            motes, orb = frames
            m, o = spec["motes_size"], spec["orb_size"]
            drawn = renderer.draw_sheet_frame(str(spec["motes_path"]), motes, spec["motes_frames"], m, m,
                                              core_x, core_y, m * s, m * s)
            drawn = renderer.draw_sheet_frame(str(spec["orb_path"]), orb, spec["orb_frames"], o, o,
                                              core_x, core_y, o * s, o * s) or drawn
            return bool(drawn)
        if self.beam_left > 0.0:
            beam = config.GOLEM_LASER_BEAM
            thickness = max(2, round(beam["thickness"] * self.beam_left / config.GOLEM_LASER["beam_time"]))
            length = math.hypot(ax - core_x, ay - core_y)
            angle = math.degrees(math.atan2(ay - core_y, ax - core_x))
            renderer.draw_image_rotated(str(beam["path"]), (core_x + ax) / 2, (core_y + ay) / 2,
                                        round(length), thickness, angle)
            return True
        return False

    def attack_sprite_path(self, name: str) -> str:
        return str(config.GOLEM_IMAGE_DIR / f"{name}_{self.view}.png")

    def stomp_sprite_path(self) -> str:
        return self.attack_sprite_path("stomp")

    def walk_sprite_path(self) -> str:
        return str(config.GOLEM_IMAGE_DIR / f"walk_{self.view}.png")

    def _draw_anim(self, renderer, path: str, anim: dict, frame: int, cx: float, bottom: float,
                   k: float = 0.0) -> bool:
        """동작 그림 한 장을 발 밑 가운데(foot)가 발 칸 바닥 가운데에 오게 그린다. k 만큼 눌러 그린다 (착지 순간)."""
        s = config.RENDER_SCALE
        w, h = anim["frame_size"]
        fx, fy = anim["foot"]
        dw, dh = round(w * s * (1 + k)), round(h * s * (1 - k))
        below = (h - fy) * s * (1 - k)  # 그림 아래쪽 투명 줄 (발 밑 아래)
        left_of_foot = fx * s * (1 + k)
        # draw_sprite_frame 은 그림 아래 가운데 기준: 발 밑 가운데가 cx 에 오도록 가운데를 옮긴다
        center_x = cx - left_of_foot + dw / 2
        return bool(renderer.draw_sprite_frame(path, frame, w, h, center_x, bottom - below, dw, dh))

    def _draw_shapes(self, renderer, cx: float, bottom: float) -> float:
        """그림이 없을 때의 임시 도형 (다리·몸통·팔·코어). 코어 높이(조준선 출발점)를 돌려준다."""
        s = config.RENDER_SCALE
        white = self.flash_left > 0.0
        body = config.COLOR_WHITE if white else config.COLOR_GOLEM_BODY
        limb = config.COLOR_WHITE if white else config.COLOR_GOLEM_LIMB
        edge = config.COLOR_GOLEM_EDGE
        p = self.windup_progress
        raise_arms = 20 * s * p if self.pattern == SLAM and self.state == WINDUP else 0
        lift_leg = 14 * s * p if self.pattern in (KICK, STOMP) and self.state == WINDUP else 0
        crouch = 3 * s * p if self.pattern == STOMP and self.state == WINDUP else 0
        # 다리 두 개
        renderer.fill_rect(cx - 22 * s, bottom + 2 * s + lift_leg, cx - 6 * s, bottom + 24 * s + lift_leg, edge)
        renderer.fill_rect(cx - 21 * s, bottom + 3 * s + lift_leg, cx - 7 * s, bottom + 23 * s + lift_leg, limb)
        renderer.fill_rect(cx + 6 * s, bottom + 2 * s, cx + 22 * s, bottom + 24 * s, edge)
        renderer.fill_rect(cx + 7 * s, bottom + 3 * s, cx + 21 * s, bottom + 23 * s, limb)
        # 몸통
        top = bottom + 58 * s - crouch
        renderer.fill_rect(cx - 26 * s, bottom + 20 * s - crouch, cx + 26 * s, top, edge)
        renderer.fill_rect(cx - 25 * s, bottom + 21 * s - crouch, cx + 25 * s, top - 1 * s, body)
        # 팔 두 개 (내려찍기 예고 때 머리 위로 올라감)
        for side in (-1, 1):
            ax0 = cx + side * 26 * s
            ax1 = cx + side * 36 * s
            lo, hi = min(ax0, ax1), max(ax0, ax1)
            renderer.fill_rect(lo, bottom + 14 * s + raise_arms, hi, bottom + 50 * s + raise_arms, edge)
            renderer.fill_rect(lo + 1 * s, bottom + 15 * s + raise_arms, hi - 1 * s, bottom + 49 * s + raise_arms, limb)
        # 코어 (레이저 충전 중에는 점점 뜨거워짐)
        heat = p if self.pattern == LASER and self.state == WINDUP else 0.0
        core = _lerp_color(config.COLOR_GOLEM_CORE, config.COLOR_GOLEM_CORE_HOT, heat)
        renderer.fill_rect(cx - 7 * s, bottom + 34 * s - crouch, cx + 7 * s, bottom + 46 * s - crouch, core)
        return bottom + 40 * s - crouch


def draw_aggro_mark(renderer, age: float, cx: float, base_y: float) -> None:
    """붉은 ! 를 아래 가운데가 base_y 에 오도록 그린다 (늘어나고 눌리고 흔들리고, 번쩍임·강조선). 몬스터 공용."""
    pose = aggro_mark_pose(age)
    s = config.RENDER_SCALE * config.AGGRO_MARK_SCALE
    w, h = config.AGGRO_MARK_SIZE
    dw, dh = max(1, round(w * s * pose["sx"])), max(1, round(h * s * pose["sy"]))
    bottom = base_y + pose["lift"] * config.RENDER_SCALE
    a = math.radians(pose["angle"])
    cx_, cy_ = cx - math.sin(a) * dh / 2, bottom + math.cos(a) * dh / 2  # 아래 가운데를 축으로 기울임
    if pose["burst"] is not None:  # 강조선 6개: 가운데에서 밖으로 퍼지며 짧아짐
        b = pose["burst"]
        mid_y = bottom + h * s / 2
        for k in range(6):
            ang = math.radians(90 + 60 * k + 30)
            r0, r1 = (7 + 9 * b) * s, (11 + 9 * b - 6 * b) * s
            for ox, oy in ((0, 0), (1, 0), (0, 1), (1, 1)):  # 2×2 픽셀 굵기
                renderer.draw_line(cx + math.cos(ang) * r0 + ox, mid_y + math.sin(ang) * r0 + oy,
                                   cx + math.cos(ang) * r1 + ox, mid_y + math.sin(ang) * r1 + oy,
                                   config.COLOR_AGGRO_BURST)
    renderer.draw_image_rotated(config.AGGRO_MARK_IMAGE, cx_, cy_, dw, dh, pose["angle"], opacity=pose["opacity"])
    if pose["flash"] > 0.0:
        renderer.draw_image_rotated(config.AGGRO_MARK_WHITE, cx_, cy_, dw, dh, pose["angle"],
                                    opacity=pose["flash"] * pose["opacity"])
