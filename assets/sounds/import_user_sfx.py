"""사용자가 구해 온 효과음(MP3 등)을 게임용 WAV 로 옮긴다 (2026-12-01).

원본은 assets/sounds/user/ 에 그대로 두고, SDL_mixer(pico2d 가 쓰는 것)로 풀어 PCM 으로 읽은 뒤
process_sfx.py 와 같은 방법(앞뒤 무음 자르기·모노 22.05 kHz·크기 맞춤)으로 assets/sounds/sfx/<게임 이름>.wav 를 만든다.
쓸 부분만 잘라 쓰고(USER_SOUNDS), 반복 재생하는 소리는 이음매를 섞고 끝을 줄이지도 무음을 자르지도 않는다.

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

# 원본 파일 → (게임 소리 이름, 쓸 부분 시작 초, 길이 초, 반복 이음매 섞는 초 또는 None)
# (같은 날 사용자: 그대로 넣지 말고 알맞게 잘라야 함) 소리 크기 변화를 보고 고른 부분:
USER_SOUNDS = {
    "golem_died.mp3": ("golem_death", 0.0, 1.3, None),     # 큰 소리는 처음 0.7초, 뒤는 길게 잦아드는 꼬리 → 1.3초에서 자름
    "parry_sound.mp3": ("parry", 1.52, 0.55, None),        # 3.4초 안에 '챙'이 세 번 (0.3·1.55·2.8초) → 가장 또렷한 두 번째 한 방만
    "burnning.mp3": ("burning_loop", 12.0, 6.0, 0.3),      # 25초 내내 고르게 탐 → 6초만, 끝과 처음을 0.3초 겹쳐 이음매 없이 반복
}


def decode(path: str, out_wav: str, start: float, length: float, crossfade: float | None) -> None:
    """SDL_mixer 로 풀어 start 초부터 length 초만 44.1 kHz 16비트 모노 WAV 로.
    crossfade 가 있으면 length 뒤 crossfade 초를 처음 crossfade 초에 겹쳐 섞어, 반복할 때 이음매가 들리지 않게 한다."""
    chunk = mix.Mix_LoadWAV(path.encode("utf-8"))
    if not chunk:
        raise IOError(mix.Mix_GetError())
    data = array.array("h", ctypes.string_at(chunk.contents.abuf, chunk.contents.alen))
    mix.Mix_FreeChunk(chunk)
    if sys.byteorder == "big":
        data.byteswap()
    mono = [(data[i] + data[i + 1]) / 2 for i in range(0, len(data) - 1, 2)]
    a, n = int(start * 44100), int(length * 44100)
    seg = mono[a:a + n]
    if crossfade:
        x = int(crossfade * 44100)
        tail = mono[a + n:a + n + x]
        for i in range(min(x, len(tail))):
            t = i / x  # 처음 부분에 뒤 꼬리를 섞음: 꼬리 1 → 0, 처음 0 → 1
            seg[i] = seg[i] * t + tail[i] * (1 - t)
    out = array.array("h", (int(max(-32767, min(32767, v))) for v in seg))
    if sys.byteorder == "big":
        out.byteswap()
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(44100)
        w.writeframes(out.tobytes())


def main() -> None:
    sdl2.SDL_Init(sdl2.SDL_INIT_AUDIO)
    mix.Mix_Init(mix.MIX_INIT_MP3 | mix.MIX_INIT_OGG)
    if mix.Mix_OpenAudio(44100, mix.MIX_DEFAULT_FORMAT, 2, 1024) != 0:
        raise SystemExit("SDL_mixer 를 열지 못했습니다")
    src_dir = os.path.join(HERE, "user")
    out_dir = os.path.join(HERE, "sfx")
    with tempfile.TemporaryDirectory() as tmp:
        for src, (name, start, length, crossfade) in USER_SOUNDS.items():
            raw = os.path.join(tmp, name + ".wav")
            decode(os.path.join(src_dir, src), raw, start, length, crossfade)
            loop = crossfade is not None
            # 한 번 울리는 소리는 자른 끝을 0.1초에 걸쳐 줄여 툭 끊기지 않게 (max_secs 로 끝 처리)
            secs = process_sfx.process(raw, os.path.join(out_dir, name + ".wav"), fade=not loop, trim=not loop,
                                       max_secs=None if loop else length - 0.005)
            print(f"{src:20s} -> {name}.wav {secs:.2f}s")
    mix.Mix_CloseAudio()


if __name__ == "__main__":
    main()
