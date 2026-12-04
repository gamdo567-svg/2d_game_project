"""행동(Action) 단위 입력 상태.

게임 로직은 키 코드가 아니라 Action 으로 입력을 확인한다.
키 배치는 pico2d_input.KEY_BINDINGS 에서만 정의하므로,
키 변경이 게임 로직에 영향을 주지 않는다.
"""
from __future__ import annotations

from enum import Enum, auto


class Action(Enum):
    """게임에서 사용하는 입력 행동.

    새 행동은 해당 기능을 개발할 때 추가한다.
    """

    QUIT = auto()  # 게임 종료 (현재 ESC)
    MOVE_UP = auto()
    MOVE_DOWN = auto()
    MOVE_LEFT = auto()
    MOVE_RIGHT = auto()
    JUMP = auto()
    PARRY = auto()
    ATTACK = auto()  # 검 공격 (현재 마우스 왼쪽 클릭)
    DODGE = auto()  # 회피 (현재 Q)
    ENCHANT = auto()  # 고른 속성을 검에 입힘 (현재 E, 2026-11-20)
    INVENTORY = auto()  # 인벤토리 열기·닫기 (현재 Tab, 2026-12-03)
    INTERACT = auto()  # 옆의 상자 열기 (현재 G, 2026-12-04)


# 이동 행동 -> 칸 좌표 방향 (dx, dy). dy 는 위쪽이 +1.
MOVE_VECTORS: dict[Action, tuple[int, int]] = {
    Action.MOVE_UP: (0, 1),
    Action.MOVE_DOWN: (0, -1),
    Action.MOVE_LEFT: (-1, 0),
    Action.MOVE_RIGHT: (1, 0),
}


class InputState:
    """현재 프레임의 입력 상태."""

    def __init__(self) -> None:
        self._held: set[Action] = set()
        self._pressed: set[Action] = set()
        self._released: set[Action] = set()
        self._move_order: list[Action] = []  # 누르고 있는 이동 행동, 나중에 누른 것이 뒤
        self.quit_requested = False  # 창 닫기 버튼 등
        # 마우스 (2026-12-03 인벤토리): 화면 픽셀 좌표(왼쪽 아래가 원점, y 위로)와 왼쪽 버튼. ATTACK 과 따로 둔다.
        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self.mouse_held = False
        self.mouse_pressed = False
        self.mouse_released = False
        self.mouse_right_pressed = False  # 오른쪽 버튼을 이번 프레임에 누름 (인벤에서 포션 마시기, 2026-12-04)
        self._blocked: set[Action] = set()  # 이번 프레임에 게임 로직에서 가린 행동 (인벤토리가 마우스 클릭을 씀)

    def begin_frame(self) -> None:
        """새 프레임 시작. '이번 프레임에 눌림/떼어짐' 정보를 초기화한다."""
        self._pressed.clear()
        self._released.clear()
        self.mouse_pressed = False
        self.mouse_released = False
        self.mouse_right_pressed = False
        self._blocked.clear()

    def press(self, action: Action) -> None:
        if action not in self._held:
            self._pressed.add(action)
            if action in MOVE_VECTORS:
                self._move_order.append(action)
        self._held.add(action)

    def release(self, action: Action) -> None:
        if action in self._held:
            self._released.add(action)
            if action in MOVE_VECTORS:
                self._move_order.remove(action)
        self._held.discard(action)

    def move_mouse(self, x: float, y: float) -> None:
        self.mouse_x, self.mouse_y = x, y

    def press_mouse(self) -> None:
        if not self.mouse_held:
            self.mouse_pressed = True
        self.mouse_held = True

    def release_mouse(self) -> None:
        if self.mouse_held:
            self.mouse_released = True
        self.mouse_held = False

    def press_mouse_right(self) -> None:
        self.mouse_right_pressed = True

    def block(self, action: Action) -> None:
        """이번 프레임 동안 그 행동을 안 누른 것으로 보이게 한다 (인벤토리를 연 동안 왼쪽 클릭은 공격이 아님)."""
        self._blocked.add(action)

    def request_quit(self) -> None:
        self.quit_requested = True

    def release_all(self) -> None:
        """모든 키를 뗀 상태로 만든다 (창 포커스를 잃었을 때 등)."""
        self._released.update(self._held)
        self._held.clear()
        self._move_order.clear()

    def is_held(self, action: Action) -> bool:
        """현재 누르고 있는지."""
        return action in self._held and action not in self._blocked

    def was_pressed(self, action: Action) -> bool:
        """이번 프레임에 새로 눌렸는지."""
        return action in self._pressed and action not in self._blocked

    def was_released(self, action: Action) -> bool:
        """이번 프레임에 떼어졌는지."""
        return action in self._released and action not in self._blocked

    def move_direction(self) -> tuple[int, int]:
        """누르고 있는 이동 키의 방향 (dx, dy). 상하좌우 4방향 중 하나이거나 (0, 0).

        대각선 이동은 없다. 여러 방향을 함께 누르면 가장 나중에 누른 방향을 따르고,
        그 키를 떼면 아직 누르고 있는 이전 방향으로 돌아간다.
        """
        if not self._move_order:
            return 0, 0
        return MOVE_VECTORS[self._move_order[-1]]
