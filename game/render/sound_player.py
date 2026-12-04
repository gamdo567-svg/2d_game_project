"""효과음 재생 (pico2d / SDL_mixer, 2026-12-01). 그리기와 같은 출력 계층이라 pico2d 를 import 한다.

장면이 모은 소리 이벤트(game/audio/sounds.py)를 받아, 소리가 난 칸이 주인공에게서 멀수록 작게 재생한다
(SOUND_FULL_RANGE 칸 안은 그대로, SOUND_MAX_RANGE 칸 밖은 안 들림). 같은 소리는 SOUND_COOLDOWN 초 안에 겹쳐 울리지 않는다.
소리 파일을 못 읽거나 소리 장치가 없으면(SDL 더미 드라이버 등) 조용히 건너뛴다.
"""
from __future__ import annotations

import math
import time

import pico2d

from game import config
from game.audio.sounds import SoundEvent
from game.audio.spatial import occlusion, pan

try:  # pico2d 가 쓰는 SDL_mixer 함수 (채널마다 볼륨을 따로 정하려고 직접 부름)
    from sdl2.sdlmixer import (Mix_AllocateChannels, Mix_FadeInMusic, Mix_FadeOutMusic, Mix_HaltChannel,
                               Mix_PlayChannel, Mix_SetPanning, Mix_Volume, Mix_VolumeMusic)
except ImportError:  # pragma: no cover
    Mix_AllocateChannels = Mix_HaltChannel = Mix_PlayChannel = Mix_Volume = Mix_SetPanning = None
    Mix_FadeInMusic = Mix_FadeOutMusic = Mix_VolumeMusic = None


class BgmPlayer:
    """배경음: 장면이 원하는 배경음(경로 또는 None)을 매 프레임 받아, 바뀌면 서서히 끄고 켠다 (방마다 다를 수 있음,
    2026-12-01 사용자: 1-0 시험장은 배경음 없이). 소리 장치가 없거나 파일을 못 읽으면 조용히 건너뛴다."""

    def __init__(self, volume: float, fade_ms: int) -> None:
        self.volume = volume
        self.fade_ms = fade_ms
        self.current = None  # 지금 틀고 있는 경로
        self._music: dict = {}
        self.enabled = bool(getattr(pico2d.pico2d, "audio_on", False)) and Mix_FadeInMusic is not None

    def set(self, path) -> None:
        if not self.enabled or path == self.current:
            return
        self.current = path
        if path is None or not path.exists():
            Mix_FadeOutMusic(self.fade_ms)
            return
        if path not in self._music:
            try:
                self._music[path] = pico2d.load_music(str(path))
            except (IOError, OSError):
                print(f"WARNING: 배경음을 불러오지 못했습니다: {path}")
                self._music[path] = None
        music = self._music[path]
        if music is None:
            return
        Mix_VolumeMusic(int(128 * max(0.0, min(1.0, self.volume))))
        Mix_FadeInMusic(music.music, -1, self.fade_ms)


class SoundPlayer:
    def __init__(self) -> None:
        self._wavs: dict[str, object] = {}
        self._last: dict[str, float] = {}
        self._loop_channels: dict[str, int] = {}  # 반복 재생 중인 소리 → 채널
        self.enabled = bool(getattr(pico2d.pico2d, "audio_on", False)) and Mix_PlayChannel is not None
        if self.enabled:
            Mix_AllocateChannels(config.SOUND_CHANNELS)

    def _wav(self, name: str):
        if name not in self._wavs:
            path = config.SOUND_DIR / f"{name}.wav"
            try:
                self._wavs[name] = pico2d.load_wav(str(path)) if path.exists() else None
            except (IOError, OSError):
                self._wavs[name] = None
            if self._wavs[name] is None:
                print(f"WARNING: 효과음을 불러오지 못했습니다: {path}")
        return self._wavs[name]

    def update_loops(self, loops: dict, listener: tuple[float, float], is_wall=None) -> None:
        """반복 소리 (예: 불타는 소리): loops 에 있으면 계속 울리며 가장 가까운 자리로 볼륨을 맞추고, 빠지면 멈춘다."""
        if not self.enabled:
            return
        for name, (col, row) in loops.items():
            event = SoundEvent(name, col, row)
            volume = self.volume_at(event, listener, is_wall)
            channel = self._loop_channels.get(name)
            if channel is None:
                wav = self._wav(name)
                if wav is None:
                    continue
                channel = Mix_PlayChannel(-1, wav.wav, -1)
                if channel < 0:
                    continue
                self._loop_channels[name] = channel
            Mix_Volume(channel, int(128 * min(1.0, volume)))
            self._pan(channel, event, listener)
        for name in [n for n in self._loop_channels if n not in loops]:
            Mix_HaltChannel(self._loop_channels.pop(name))

    def volume_at(self, event, listener: tuple[float, float], is_wall=None) -> float:
        """0~1. 소리가 난 칸과 주인공 사이 거리로 줄인 볼륨 × 소리마다 정한 크기 × 전체 볼륨.
        is_wall 을 주면 사이에 낀 벽만큼 더 작게 (2026-12-04 공간 음향)."""
        gain = config.SOUND_VOLUME * config.SOUND_GAIN.get(event.name, 1.0)
        if event.col is None:
            return gain
        if is_wall is not None:
            gain *= occlusion((event.col, event.row), listener, is_wall)
        d = math.hypot(event.col - listener[0], event.row - listener[1])
        near, far = config.SOUND_FULL_RANGE, config.SOUND_MAX_RANGE
        if d <= near:
            return gain
        return gain * max(0.0, 1.0 - (d - near) / (far - near))

    def _pan(self, channel: int, event, listener) -> None:
        """좌우 크기: 소리가 난 쪽 귀가 더 크게 (위치 없는 소리는 가운데)."""
        if Mix_SetPanning is None:
            return
        left, right = (255, 255) if event.col is None else pan((event.col, event.row), listener)
        Mix_SetPanning(channel, left, right)

    def play(self, events, listener: tuple[float, float], is_wall=None) -> None:
        if not self.enabled:
            return
        now = time.perf_counter()
        for event in events:
            volume = self.volume_at(event, listener, is_wall)
            if volume <= 0.02 or now - self._last.get(event.name, -1.0) < config.SOUND_COOLDOWN:
                continue
            wav = self._wav(event.name)
            if wav is None:
                continue
            channel = Mix_PlayChannel(-1, wav.wav, 0)
            if channel >= 0:
                Mix_Volume(channel, int(128 * min(1.0, volume)))
                self._pan(channel, event, listener)
                self._last[event.name] = now
