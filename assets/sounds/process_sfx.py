"""PixelLab 에서 받은 효과음 WAV(44.1 kHz 16비트 스테레오)를 게임용으로 다듬는다 (2026-12-01).

- 앞뒤 무음을 자르고 (최대 진폭의 THRESHOLD 미만), 끝 10 ms 는 서서히 줄여 툭 끊기지 않게.
- 모노 22.05 kHz 16비트로 줄여 용량을 4분의 1로.
- 최대 진폭을 PEAK 로 맞춤 (소리마다 크기가 들쭉날쭉하지 않게, 실제 크기는 게임의 SOUND_VOLUME 으로 조정).
표준 라이브러리(wave, array)만 쓴다.

실행: python assets/sounds/process_sfx.py <받은 WAV 폴더>   → assets/sounds/sfx/<이름>.wav
"""
from __future__ import annotations

import array
import os
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'sfx')
THRESHOLD = 0.02
PEAK = 0.85
FADE_MS = 10


def load_mono(path: str) -> tuple[list[float], int]:
    with wave.open(path, 'rb') as w:
        ch, width, rate, n = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        assert width == 2, path
        data = array.array('h', w.readframes(n))
    if sys.byteorder == 'big':
        data.byteswap()
    mono = [sum(data[i:i + ch]) / ch / 32768.0 for i in range(0, len(data), ch)]
    return mono, rate


def process(src: str, dst: str, fade: bool = True, pitch: float = 1.0, max_secs: float | None = None,
            trim: bool = True, skip: float = 0.0) -> float:
    """fade: 끝을 서서히 줄임 (반복 재생 소리는 False). pitch: 높낮이·빠르기 배율 (1 보다 크면 높고 짧게).
    max_secs: 이보다 길면 자르고 끝을 줄임. skip: 앞 무음을 자른 뒤 더 버릴 초 (느리게 커지는 앞부분, 5 ms 에 걸쳐 키움)."""
    samples, rate = load_mono(src)
    if rate == 44100:  # 둘씩 평균해 반으로 (짝수 개로 맞춰 반복 소리 길이가 어긋나지 않게)
        samples = [(samples[i] + samples[i + 1]) / 2 for i in range(0, len(samples) - 1, 2)]
        rate = 22050
    if pitch != 1.0:  # 다시 뽑기 (선형 보간): 같은 소리를 높고 짧게 / 낮고 길게
        n = int(len(samples) / pitch)
        samples = [samples[min(len(samples) - 1, int(i * pitch))] * (1 - (i * pitch) % 1)
                   + samples[min(len(samples) - 1, int(i * pitch) + 1)] * ((i * pitch) % 1) for i in range(n)]
    peak = max((abs(s) for s in samples), default=0.0) or 1.0
    limit = peak * THRESHOLD
    start = next((i for i, s in enumerate(samples) if abs(s) >= limit), 0)
    end = len(samples) - next((i for i, s in enumerate(reversed(samples)) if abs(s) >= limit), 0)
    if trim:  # 반복 소리는 자르지 않음 (이음매가 어긋남)
        samples = samples[max(0, start - rate // 200):min(len(samples), end + rate // 50)]
    if skip > 0.0:
        samples = samples[int(skip * rate):]
        ramp = rate // 200
        for k in range(min(ramp, len(samples))):
            samples[k] *= k / ramp
    if max_secs is not None and len(samples) > int(max_secs * rate):
        samples = samples[:int(max_secs * rate)]
        tail = rate // 10  # 자른 끝은 0.1초에 걸쳐 줄임
        for k in range(min(tail, len(samples))):
            samples[-1 - k] *= k / tail
    fade_n = rate * FADE_MS // 1000 if fade else 0
    for k in range(min(fade_n, len(samples))):
        samples[-1 - k] *= k / fade_n
    gain = PEAK / peak
    out = array.array('h', (max(-32767, min(32767, int(s * gain * 32767))) for s in samples))
    if sys.byteorder == 'big':
        out.byteswap()
    with wave.open(dst, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(out.tobytes())
    return len(samples) / rate


def main() -> None:
    src_dir = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    for name in sorted(os.listdir(src_dir)):
        if name.endswith('.wav'):
            secs = process(os.path.join(src_dir, name), os.path.join(OUT, name))
            print(f'{name:28s} {secs:.2f}s')


if __name__ == '__main__':
    main()
