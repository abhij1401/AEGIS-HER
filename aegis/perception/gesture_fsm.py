from enum import Enum
from threading import RLock
from typing import Optional


class GestureState(Enum):
    IDLE = "idle"
    MONITORING = "monitoring"
    EMERGENCY = "emergency"


class GestureFSM:
    EMERGENCY_GESTURES = {"SOS", "HELP", "EMERGENCY"}

    def __init__(self):
        self._state = GestureState.IDLE
        self._last_gesture: Optional[str] = None
        self._emergency_triggered = False
        self._lock = RLock()

    @property
    def state(self) -> GestureState:
        with self._lock:
            return self._state

    @property
    def last_gesture(self) -> Optional[str]:
        with self._lock:
            return self._last_gesture

    @property
    def is_emergency(self) -> bool:
        with self._lock:
            return self._state == GestureState.EMERGENCY

    @property
    def hardware_activation_authorized(self) -> bool:
        return False

    def start_monitoring(self) -> GestureState:
        with self._lock:
            if self._state == GestureState.IDLE:
                self._state = GestureState.MONITORING
            return self._state

    def stop_monitoring(self) -> GestureState:
        with self._lock:
            if self._state == GestureState.MONITORING:
                self._state = GestureState.IDLE
            return self._state

    def process_gesture(self, label: str) -> GestureState:
        if label is None:
            raise ValueError("Gesture label cannot be None")

        if not isinstance(label, str):
            raise ValueError("Gesture label must be a string")

        gesture = label.strip().upper()

        if not gesture:
            raise ValueError("Gesture label cannot be empty")

        with self._lock:
            self._last_gesture = gesture

            if self._state == GestureState.EMERGENCY:
                return self._state

            if self._state != GestureState.MONITORING:
                return self._state

            if gesture in self.EMERGENCY_GESTURES:
                self._state = GestureState.EMERGENCY
                self._emergency_triggered = True

            return self._state

    def reset_emergency(self) -> GestureState:
        with self._lock:
            if self._state == GestureState.EMERGENCY:
                self._state = GestureState.IDLE
                self._emergency_triggered = False
                self._last_gesture = None
            return self._state

    def get_status(self) -> dict:
        with self._lock:
            return {
                "state": self._state.value,
                "last_gesture": self._last_gesture,
                "emergency_active": self.is_emergency,
                "emergency_triggered": self._emergency_triggered,
                "hardware_activation_authorized": False,
                "requires_human_confirmation": self.is_emergency,
            }

    def reset(self) -> GestureState:
        with self._lock:
            self._state = GestureState.IDLE
            self._last_gesture = None
            self._emergency_triggered = False
            return self._state
