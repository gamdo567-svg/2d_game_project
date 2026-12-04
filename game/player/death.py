"""주인공 사망 흐름 (2026-12-04 사용자 결정: 쓰러짐 → YOU DIED 판 → 지금 방 입구에서 부활, 아무것도 잃지 않음).

장면(FieldScene)이 주인공 체력이 0 이 되는 순간 하나 만들고 매 프레임 update 한다.
단계: FALL(쓰러지는 동작, 다 쓰러진 뒤 lie_time 머묾) → BANNER(화면이 어두워지며 YOU DIED 판, 키를 누르거나 시간이 다 되면 넘어감)
→ FADE_OUT(새까맣게, black_hold 머묾) → 부활(revive_now 가 한 번 True) → FADE_IN(밝아짐) → 끝(done).
시간은 모두 dt 로 센다. pico2d 를 import 하지 않는다.
"""
from __future__ import annotations

from game import config

FALL = "fall"
BANNER = "banner"
FADE_OUT = "fade_out"
FADE_IN = "fade_in"
DONE = "done"


class DeathSequence:
    def __init__(self) -> None:
        self.phase = FALL
        self.time = 0.0  # 지금 단계에 들어온 뒤 흐른 시간
        self.revive_now = False  # 이번 프레임에 부활시킬지 (장면이 읽음)

    @property
    def done(self) -> bool:
        return self.phase == DONE

    def update(self, dt: float, skip_pressed: bool = False) -> None:
        """skip_pressed: 이번 프레임에 넘기기 키(공격·점프·상자 등)를 눌렀는지. 판이 다 뜬 뒤에만 넘어감."""
        self.revive_now = False
        self.time += dt
        d = config.PLAYER_DEATH
        if self.phase == FALL and self.time >= d["fall_time"] + d["lie_time"]:
            self._go(BANNER)
        elif self.phase == BANNER:
            if self.time >= d["banner_time"] or (skip_pressed and self.time >= d["banner_skip_after"]):
                self._go(FADE_OUT)
        elif self.phase == FADE_OUT and self.time >= d["fade_out_time"] + d["black_hold"]:
            self._go(FADE_IN)
            self.revive_now = True
        elif self.phase == FADE_IN and self.time >= d["fade_in_time"]:
            self._go(DONE)

    def _go(self, phase: str) -> None:
        self.phase = phase
        self.time = 0.0

    @property
    def fall_progress(self) -> float:
        """쓰러지는 동작 진행도 0~1 (판이 뜬 뒤에도 1 로 쓰러진 채)."""
        if self.phase == FALL:
            return min(1.0, self.time / config.PLAYER_DEATH["fall_time"])
        return 1.0

    @property
    def shade(self) -> float:
        """화면을 덮는 어둠 0~1: 판이 뜨며 반쯤 어두워지고, 부활 직전 새까맣게, 부활 뒤 밝아짐."""
        d = config.PLAYER_DEATH
        if self.phase == FALL:
            return 0.0
        if self.phase == BANNER:
            return d["banner_shade"] * min(1.0, self.time / d["banner_fade_time"])
        if self.phase == FADE_OUT:
            k = min(1.0, self.time / d["fade_out_time"])
            return d["banner_shade"] + (1.0 - d["banner_shade"]) * k
        if self.phase == FADE_IN:
            return 1.0 - min(1.0, self.time / d["fade_in_time"])
        return 0.0

    @property
    def banner_alpha(self) -> float:
        """YOU DIED 판의 불투명도 (판 단계에서 떠오르고, 어두워지는 동안 사라짐)."""
        d = config.PLAYER_DEATH
        if self.phase == BANNER:
            return min(1.0, self.time / d["banner_fade_time"])
        if self.phase == FADE_OUT:
            return max(0.0, 1.0 - self.time / d["fade_out_time"])
        return 0.0

    @property
    def banner_rise(self) -> float:
        """판이 떠오르며 커지는 정도 0~1 (판 단계 처음에만)."""
        if self.phase == BANNER:
            return min(1.0, self.time / config.PLAYER_DEATH["banner_fade_time"])
        return 1.0
