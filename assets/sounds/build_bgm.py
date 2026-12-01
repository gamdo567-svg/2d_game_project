"""지하 미궁 배경음 (2026-12-01 사용자: 지하미궁 ambient 배경음).

PixelLab create_music 으로 만든 어두운 앰비언트(낮은 첼로·신스 드론, 멀리서 울리는 쇠 소리·물방울, 옅은 합창 패드)를
make_music_loop 로 이음매 없이 반복되게 다시 만든 판(raw_bgm/labyrinth_loop.mp3, 255초: 206.147초까지 재생하고
40.588초로 돌아감)에서 반복 구간만 잘라 WAV 로 만든다. 게임은 이 파일 전체를 계속 반복하므로 도입부 없이 바로 반복 구간이 나온다.
MP3 를 푸는 지연은 두 지점에 똑같이 걸려 이음매는 그대로 맞는다.

크기를 줄이려고 모노 22.05 kHz (드론 위주라 높은 소리가 적음). 원본 MP3 는 커서 저장소에 넣지 않는다
(PixelLab 라이브러리의 'labyrinth ambient (loop)'에서 다시 받을 수 있음).

실행: python assets/sounds/build_bgm.py   → assets/sounds/bgm/labyrinth.wav
"""
from __future__ import annotations

import array
import ctypes
import os
import sys
import wave

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import sdl2  # noqa: E402
import sdl2.sdlmixer as mix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "raw_bgm", "labyrinth_loop.mp3")
OUT = os.path.join(HERE, "bgm", "labyrinth.wav")
LOOP_START, LOOP_END = 40.588, 206.147  # get_music 이 알려 준 반복 구간 (초)
RATE = 44100


def main() -> None:
    sdl2.SDL_Init(sdl2.SDL_INIT_AUDIO)
    mix.Mix_Init(mix.MIX_INIT_MP3)
    if mix.Mix_OpenAudio(RATE, mix.MIX_DEFAULT_FORMAT, 2, 1024) != 0:
        raise SystemExit("SDL_mixer 를 열지 못했습니다")
    chunk = mix.Mix_LoadWAV(SRC.encode("utf-8"))
    if not chunk:
        raise SystemExit(mix.Mix_GetError())
    data = array.array("h", ctypes.string_at(chunk.contents.abuf, chunk.contents.alen))
    mix.Mix_FreeChunk(chunk)
    mix.Mix_CloseAudio()
    if sys.byteorder == "big":
        data.byteswap()
    a, b = int(LOOP_START * RATE), int(LOOP_END * RATE)
    a -= a % 2  # 22.05 kHz 로 줄일 때 둘씩 짝이 맞게
    b -= b % 2
    # 스테레오 → 모노, 44.1 → 22.05 kHz (네 값 평균: 좌우 × 이웃 두 샘플)
    out = array.array("h", ((data[2 * i] + data[2 * i + 1] + data[2 * i + 2] + data[2 * i + 3]) // 4
                            for i in range(a, b, 2)))
    if sys.byteorder == "big":
        out.byteswap()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with wave.open(OUT, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE // 2)
        w.writeframes(out.tobytes())
    print(f"{OUT} {(b - a) / RATE:.1f}s {os.path.getsize(OUT) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
