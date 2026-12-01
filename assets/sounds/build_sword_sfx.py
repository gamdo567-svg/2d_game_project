"""평타 소리 (2026-12-01 사용자: 1·2·3타 소리가 통일성 없이 따로 놀고, 칼로 물체를 때리는 느낌이 전혀 없음).

예전에는 휘두르기 셋·맞힘 둘을 각각 다른 프롬프트로 만들어 소리 성격이 달랐다 → PixelLab 으로 휘두르는 소리 **하나**
(raw_sword/sword_whoosh_base.wav)를 만들고 높낮이·길이만 바꿔 1·2·3타를 만든다 (같은 칼이 같은 사람 손에서 나는 소리).
맞혔을 때는 날이 박히는 타격음(살·돌·밀짚, 각 PixelLab 한 개)을 휘두르는 소리에 겹치고, 3타(찌르기)는 낮고 묵직한 타격음.

실행: python assets/sounds/build_sword_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_sword")
OUT = os.path.join(HERE, "sfx")
# 게임 소리 이름 → (원본, 높낮이 배율, 최대 길이 초)
RECIPES = {
    "sword_swing1": ("sword_whoosh_base.wav", 1.0, 0.45),   # 1타: 기본
    "sword_swing2": ("sword_whoosh_base.wav", 0.88, 0.5),   # 2타 올려베기: 조금 낮고 묵직하게
    "sword_thrust": ("sword_whoosh_base.wav", 1.3, 0.32),   # 3타 찌르기: 높고 짧게 (휙)
    "hit_flesh": ("sword_hit_flesh.wav", 1.0, 0.6),
    "hit_stone": ("sword_hit_stone.wav", 1.0, 0.6),
    "hit_straw": ("sword_hit_straw.wav", 1.0, 0.55),
    "hit_flesh_heavy": ("sword_hit_flesh.wav", 0.82, 0.7),  # 3타로 맞힘: 낮고 묵직하게
    "hit_stone_heavy": ("sword_hit_stone.wav", 0.82, 0.7),
    "hit_straw_heavy": ("sword_hit_straw.wav", 0.82, 0.65),
}


def main() -> None:
    for name, (src, pitch, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), pitch=pitch,
                                   max_secs=max_secs)
        print(f"{name:18s} {secs:.2f}s")


if __name__ == "__main__":
    main()
