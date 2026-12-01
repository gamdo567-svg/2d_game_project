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
    "hit_flesh": ("flesh_b.wav", 1.0, 0.5),
    "hit_stone": ("sword_hit_stone.wav", 1.0, 0.6),
    "hit_straw": ("sword_hit_straw.wav", 1.0, 0.55),
    "hit_flesh_heavy": ("flesh_heavy_mix", 0.9, 0.6),  # 3타로 맞힘: 짧은 타격 + 둔탁한 '퍽' 을 섞어 묵직하게
    "hit_stone_heavy": ("sword_hit_stone.wav", 0.82, 0.7),
    "hit_straw_heavy": ("sword_hit_straw.wav", 0.82, 0.65),
}


# 살 타격음 (같은 날 사용자: 생물을 때리는 느낌보다 칼과 칼이 부딪는 소리) — 예전 sword_hit_flesh 는 높은 쇳소리가 뒤에 길게
# 남았음 (초당 약 9천 번 출렁이는 소리가 절반 넘게 꼬리). 금속 울림을 뺀 프롬프트로 세 개를 만들어, 꼬리가 짧고 중간 높이인 b 를 기본으로,
# 3타는 b 에 낮고 둔탁한 a 의 앞 0.35초를 섞음 (MIXES).
MIXES = {"flesh_heavy_mix": [("flesh_b.wav", 1.0, 0.0, 1.0), ("flesh_a.wav", 0.6, 0.0, 0.35)]}  # (원본, 크기, 시작, 길이)


def _mix(name: str, tmp: str) -> str:
    """MIXES 의 원본들을 겹쳐 한 WAV 로 (각 원본의 앞 소리 시작을 맞춤)."""
    import array
    import wave
    tracks = []
    rate = 44100
    for src, gain, start, length in MIXES[name]:
        samples, rate = process_sfx.load_mono(os.path.join(RAW, src))
        peak = max(abs(v) for v in samples) or 1.0
        first = next(i for i, v in enumerate(samples) if abs(v) >= peak * process_sfx.THRESHOLD)
        a = first + int(start * rate)
        tracks.append([v * gain / peak for v in samples[a:a + int(length * rate)]])
    out = [sum(t[i] for t in tracks if i < len(t)) for i in range(max(len(t) for t in tracks))]
    peak = max(abs(v) for v in out) or 1.0
    path = os.path.join(tmp, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(array.array("h", (int(v / peak * 30000) for v in out)).tobytes())
    return path


def main() -> None:
    import tempfile
    tmp = tempfile.mkdtemp()
    for name, (src, pitch, max_secs) in RECIPES.items():
        path = _mix(src, tmp) if src in MIXES else os.path.join(RAW, src)
        secs = process_sfx.process(path, os.path.join(OUT, name + ".wav"), pitch=pitch, max_secs=max_secs)
        print(f"{name:18s} {secs:.2f}s")


if __name__ == "__main__":
    main()
