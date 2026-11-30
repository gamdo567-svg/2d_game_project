"""효과음 이벤트 (2026-12-01 사용자 결정: 효과음은 PixelLab 으로 생성, 몬스터·함정·주인공).

게임 로직은 어떤 소리를 어느 칸에서 냈는지만 SoundQueue 에 쌓는다 (pico2d 를 import 하지 않음).
실제 재생은 game/render/sound_player.py 가 주인공과의 거리로 볼륨을 정해 한다.
소리 이름은 assets/sounds/sfx/<이름>.wav (assets/sounds/sfx_prompts.json 에 만든 프롬프트).
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SoundEvent:
    name: str
    col: float | None = None  # 소리가 난 칸 (None 이면 거리와 상관없이 그대로, 예: 주인공 자신·화면 소리)
    row: float | None = None


class SoundQueue:
    """한 프레임 동안 난 소리를 모았다가 재생기가 가져간다."""

    def __init__(self) -> None:
        self.events: list[SoundEvent] = []

    def emit(self, name: str, col: float | None = None, row: float | None = None) -> None:
        self.events.append(SoundEvent(name, col, row))

    def take(self) -> list[SoundEvent]:
        events, self.events = self.events, []
        return events


# 몬스터 공격이 닿는 순간 (attacks 가 나온 프레임) 의 소리: (종류, 패턴) → 소리
IMPACT_SOUNDS = {
    ("golem", "slam"): "golem_slam", ("golem", "kick"): "golem_kick", ("golem", "stomp"): "golem_stomp",
    ("golem", "laser"): "golem_laser_fire",
    ("spider", "claw"): "spider_claw", ("spider", "leap"): "spider_land",
    ("sentinel", "thrust"): "sentinel_thrust",
    ("miner", "sweep"): "miner_sweep",
}
# 상태에 들어서는 순간의 소리: (종류, 상태, 패턴 또는 None=아무 패턴) → 소리
ENTER_SOUNDS = {
    ("golem", "windup", "laser"): "golem_laser_charge",
    ("spider", "air", None): "spider_leap",
    ("sentinel", "charging", None): "sentinel_charge",
    ("sentinel", "wall_stun", None): "sentinel_crash",
    ("miner", "running", None): "miner_run",
    ("miner", "impact", "slam"): "miner_slam",
    ("miner", "impact", "run"): "miner_slam",
    ("miner", "stuck", None): "miner_pull",
    ("miner", "release", None): "miner_release",
}


def monster_sounds(kind: str, before: tuple[str, str | None], after: tuple[str, str | None], attacking: bool,
                   impact_effect: bool, spat_web: bool) -> list[str]:
    """몬스터 한 마리가 이번 프레임에 낸 소리 이름들. before/after = (상태, 패턴).
    impact_effect: 이번 프레임에 바닥 이펙트(먼지·금)를 냄 (방패병 내려찍기 세 번), spat_web: 거미줄을 뱉음."""
    (s0, p0), (s1, p1) = before, after
    pattern = p1 or p0
    names = []
    if s1 != s0:
        if s1 == "waking":
            names.append(f"{kind}_wake")
        elif s1 == "dead":
            names.append(f"{kind}_death")
        name = ENTER_SOUNDS.get((kind, s1, pattern)) or ENTER_SOUNDS.get((kind, s1, None))
        if name:
            names.append(name)
    if attacking and (kind, pattern) in IMPACT_SOUNDS:
        names.append(IMPACT_SOUNDS[(kind, pattern)])
    if kind == "sentinel" and impact_effect and pattern == "slam":
        names.append("sentinel_slam")
    if spat_web:
        names.append("spider_web")
    return names
