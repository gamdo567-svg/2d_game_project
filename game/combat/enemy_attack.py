"""적의 공격 한 번 (EnemyAttack). 터지는 순간 장면이 주인공에게 전달한다.

- tiles: 맞는 칸들. 주인공이 이 칸에 있으면 맞는다.
- parryable: 패링 판정 중이면 막을 수 있다.
- dodgeable: 회피 무적으로 피할 수 있다.
- jumpable: 공중(점프)에 있으면 맞지 않는다 (땅을 울리는 하단 공격).
"""
from __future__ import annotations

from dataclasses import dataclass

# 주인공이 공격을 받은 결과
HIT = "hit"
PARRIED = "parried"
AVOIDED = "avoided"  # 회피 무적·점프로 피함
MISSED = "missed"  # 범위 밖
BLOCKED = "blocked"  # 방벽 포션의 방벽이 막음 (2026-12-04)


@dataclass(frozen=True)
class EnemyAttack:
    tiles: frozenset[tuple[int, int]]
    damage: int
    parryable: bool = False
    dodgeable: bool = True
    jumpable: bool = False
    direction: tuple[int, int] = (0, 0)  # 공격 방향 (흔들림 연출용)
    # 밀어내기 (2026-11-21 균열 거미 도약): 맞은 주인공을 범위 밖으로 이만큼 더 밀어냄. 0 이면 없음
    knockback: int = 0
    # 옆으로 튕겨 냄 (2026-11-21 방패병 돌진): (0, 0) 이 아니면 knockback 칸만큼 이 방향(막히면 반대쪽)으로. 돌진 길 밖으로
    side_push: tuple[int, int] = (0, 0)
    # 퍼펙트 회피가 되는 공격인지 (2026-11-29 함정: 매 프레임 판정하는 함정은 퍼펙트 회피를 주지 않음)
    perfect_dodgeable: bool = True
