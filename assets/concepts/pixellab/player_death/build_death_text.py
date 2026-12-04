"""사망 화면 'YOU DIED' 도트 글자 (2026-12-04 사용자 결정: 쓰러짐 + YOU DIED 판).

인벤토리 글자(build_inventory_text.text_image)와 같은 방식: 맑은 고딕 굵게를 1 비트로 찍어 키우고 외곽선·그림자.
색은 위가 밝은 핏빛 그러데이션 (config.PLAYER_DEATH_TEXT_COLOR). 판은 방 이름 판(stage_banner.png)을 같이 씀.
출력: assets/images/hud/you_died.png
실행: python assets/concepts/pixellab/player_death/build_death_text.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(HERE, "..", "inventory"))
from game import config  # noqa: E402
from build_inventory_text import text_image  # noqa: E402


def main() -> None:
    im = text_image("YOU DIED", 16, 2, config.PLAYER_DEATH_TEXT_COLOR)
    path = os.path.join(ROOT, "assets", "images", "hud", "you_died.png")
    im.save(path)
    print(path, im.size)


if __name__ == "__main__":
    main()
