"""곡괭이꾼 공격 소리 (2026-12-01 사용자: 공격 소리가 너무 옹졸함, 내려꽂고 박히는 소리를 임팩트 있게).

예전 miner_slam 은 무음을 자르고 나니 0.29초뿐이라 가볍게 들림 → PixelLab 으로 찍는 소리·박히는 소리를 두 개씩 만들어
150 Hz 아래 소리 비율(묵직함)·터지는 빠르기를 재서 고름 (raw_miner/):
- slam_b: 낮은 소리 71%, 6 ms 만에 터짐 (slam_a 57% 는 우르르 울림이 길어 뺌)
- embed_a: '턱' 하고 박힌 뒤 돌이 갈림, 낮은 소리 35% (embed_b 2% 는 가벼워 뺌)
내려찍기·달려 찍기가 바닥에 박히는 순간은 slam_b + embed_a(0.03초 뒤, 0.75 크기)를 한 소리로 섞어 냄.
가로 휘두르기는 무거운 곡괭이가 지나가는 sweep_heavy.

실행: python assets/sounds/build_miner_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import array
import os
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_miner")
OUT = os.path.join(HERE, "sfx")
# 게임 소리 이름 → ([(원본, 크기, 늦춤 초)], 최대 길이 초)
RECIPES = {
    "miner_slam": ([("slam_b.wav", 1.0, 0.0), ("embed_a.wav", 0.75, 0.03)], 1.1),
    "miner_sweep": ([("sweep_heavy.wav", 1.0, 0.0)], 0.8),
}


def mix(parts, path: str) -> None:
    """원본들의 소리 시작을 맞춘 뒤 늦춤만큼 밀어 겹친다."""
    tracks, rate = [], 44100
    for src, gain, delay in parts:
        samples, rate = process_sfx.load_mono(os.path.join(RAW, src))
        peak = max(abs(v) for v in samples) or 1.0
        first = next(i for i, v in enumerate(samples) if abs(v) >= peak * process_sfx.THRESHOLD)
        tracks.append([0.0] * int(delay * rate) + [v * gain / peak for v in samples[first:]])
    out = [sum(t[i] for t in tracks if i < len(t)) for i in range(max(len(t) for t in tracks))]
    peak = max(abs(v) for v in out) or 1.0
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(array.array("h", (int(v / peak * 30000) for v in out)).tobytes())


def main() -> None:
    tmp = tempfile.mkdtemp()
    for name, (parts, max_secs) in RECIPES.items():
        path = os.path.join(tmp, name + ".wav")
        mix(parts, path)
        secs = process_sfx.process(path, os.path.join(OUT, name + ".wav"), max_secs=max_secs)
        print(f"{name:12s} {secs:.2f}s")


if __name__ == "__main__":
    main()
