"""함정 3차 소리 (2026-12-04 사용자 결정: 천장 블록·톱날·무너지는 바닥). PixelLab create_sound_effect 원본(raw_traps3/)을 다듬어 씀.
- crusher_slam: 돌 블록이 쾅 내려찍히며 쇠사슬이 철컹, 부스러기 (내려찍는 순간)
- saw_loop: 톱날이 홈을 따라 도는 쇳소리 (가장 가까운 톱날까지 거리로 볼륨, 반복이라 끝을 줄이지 않음)
- floor_crack: 밟은 바닥에 금이 가는 소리 / floor_collapse: 바닥이 무너져 구멍으로 떨어지는 소리
- player_fall: 주인공이 구멍으로 떨어짐
실행: python assets/sounds/build_traps3_sfx.py   → assets/sounds/sfx/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wave  # noqa: E402
from array import array  # noqa: E402

import process_sfx  # noqa: E402

RAW = os.path.join(HERE, "raw_traps3")
OUT = os.path.join(HERE, "sfx")
RECIPES = {"crusher_slam": ("crusher_slam.wav", 1.2, True), "saw_loop": ("saw_loop.wav", 2.0, False),
           "floor_crack": ("floor_crack.wav", 0.6, True), "floor_collapse": ("floor_collapse.wav", 1.2, True),
           # 무너진 바닥 구멍으로 떨어짐 (같은 날 사용자: 떨어진 느낌): 깊이 멀어지는 바람 소리 + 아래 멀리 쿵
           "player_fall": ("player_fall.wav", 1.0, True)}


def main() -> None:
    for name, (src, max_secs, fade) in RECIPES.items():
        secs = process_sfx.process(os.path.join(RAW, src), os.path.join(OUT, name + ".wav"), fade=fade,
                                   max_secs=max_secs, trim=fade)
        if not fade:
            secs = seamless(os.path.join(OUT, name + ".wav"), 0.25)
        print(f"{name:16s} {secs:.2f}s")


def seamless(path: str, crossfade: float) -> float:
    """반복 소리: 끝 crossfade 초를 처음 crossfade 초에 겹쳐 섞고 잘라, 반복할 때 이음매가 안 들리게 (import_user_sfx 와 같은 방법)."""
    with wave.open(path) as w:
        params, frames = w.getparams(), w.readframes(w.getnframes())
    assert params.sampwidth == 2 and params.nchannels == 1
    data = array("h", frames)
    x = int(crossfade * params.framerate)
    body, tail = data[:len(data) - x], data[len(data) - x:]
    for i in range(x):
        k = i / x
        body[i] = int(body[i] * k + tail[i] * (1 - k))
    with wave.open(path, "wb") as w:
        w.setparams(params)
        w.writeframes(body.tobytes())
    return len(body) / params.framerate


if __name__ == "__main__":
    main()
