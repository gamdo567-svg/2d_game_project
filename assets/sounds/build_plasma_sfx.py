"""플라즈마 소리 (2026-12-04 사용자: 큰 번개 칠 때 효과음을 임팩트 있게, 도트 피해를 입을 때도 찌릿찌릿 소리).

PixelLab create_sound_effect 로 만든 원본(raw_plasma/)을 다듬어 씀.
- plasma_strike: 귀를 찢는 전기 '쩍' 뒤에 낮고 묵직한 천둥 '쾅' 과 짧은 우르릉 (앞 무음을 자르고 2.2초까지)
- plasma_zap: 짧게 '지직' 하는 정전기 (찌릿찌릿 도트 피해가 들어갈 때마다)
실행: python assets/sounds/build_plasma_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_plasma")
OUT = os.path.join(HERE, "sfx")
RECIPES = {  # 게임 소리 이름 → (원본, 최대 길이 초)
    "plasma_strike": ("plasma_strike.wav", 2.2),
    "plasma_zap": ("plasma_zap.wav", 0.5),
}


def main() -> None:
    for name, (src, max_secs) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:16s} {secs:.2f}s")


if __name__ == "__main__":
    main()
