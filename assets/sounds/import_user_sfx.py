"""사용자가 구해 온 효과음(MP3 등)을 게임용 WAV 로 옮긴다 (2026-12-01).

원본은 assets/sounds/user/ 에 그대로 두고, SDL_mixer(pico2d 가 쓰는 것)로 풀어 PCM 으로 읽은 뒤
process_sfx.py 와 같은 방법(앞뒤 무음 자르기·모노 22.05 kHz·크기 맞춤)으로 assets/sounds/sfx/<게임 이름>.wav 를 만든다.
반복 재생하는 소리(loop=True)는 끝을 줄이지 않고 무음만 자른다.

실행: python assets/sounds/import_user_sfx.py
"""
from __future__ import annotations

import array
import ctypes
import os
import sys
import tempfile
import wave

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import sdl2  # noqa: E402
import sdl2.sdlmixer as mix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import process_sfx  # noqa: E402

# 원본 파일 → (게임 소리 이름, 반복 재생)
USER_SOUNDS = {
    "golem_died.mp3": ("golem_death", False),   # 골렘 죽는 소리
    "parry_sound.mp3": ("parry", False),        # 패링 소리
    "burnning.mp3": ("burning_loop", True),     # 불타는 소리 (타는 동안 반복)
}


def decode(path: str, out_wav: str) -> None:
    """SDL_mixer 로 풀어 44.1 kHz 16비트 스테레오 WAV 로."""
    chunk = mix.Mix_LoadWAV(path.encode("utf-8"))
    if not chunk:
        raise IOError(mix.Mix_GetError())
    size = chunk.contents.alen
    data = ctypes.string_at(chunk.contents.abuf, size)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(data)
    mix.Mix_FreeChunk(chunk)


def main() -> None:
    sdl2.SDL_Init(sdl2.SDL_INIT_AUDIO)
    mix.Mix_Init(mix.MIX_INIT_MP3 | mix.MIX_INIT_OGG)
    if mix.Mix_OpenAudio(44100, mix.MIX_DEFAULT_FORMAT, 2, 1024) != 0:
        raise SystemExit("SDL_mixer 를 열지 못했습니다")
    src_dir = os.path.join(HERE, "user")
    out_dir = os.path.join(HERE, "sfx")
    with tempfile.TemporaryDirectory() as tmp:
        for src, (name, loop) in USER_SOUNDS.items():
            raw = os.path.join(tmp, name + ".wav")
            decode(os.path.join(src_dir, src), raw)
            secs = process_sfx.process(raw, os.path.join(out_dir, name + ".wav"), fade=not loop)
            print(f"{src:20s} -> {name}.wav {secs:.2f}s")
    mix.Mix_CloseAudio()


if __name__ == "__main__":
    main()
