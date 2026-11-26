
import pytest

from aegis.perception.gesture_fsm import GestureFSM, GestureState


def test_initial_state():
    fsm = GestureFSM()
    assert fsm.state == GestureState.IDLE


def test_start_monitoring():
    fsm = GestureFSM()
    fsm.start_monitoring()
    assert fsm.state == GestureState.MONITORING


def test_stop_monitoring():
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.stop_monitoring()
    assert fsm.state == GestureState.IDLE


@pytest.mark.parametrize("gesture", ["SOS", "HELP", "EMERGENCY"])
def test_emergency_gesture(gesture):
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.process_gesture(gesture)
    assert fsm.state == GestureState.EMERGENCY


@pytest.mark.parametrize("gesture", ["NORMAL", "UNKNOWN"])
def test_normal_gesture(gesture):
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.process_gesture(gesture)
    assert fsm.state == GestureState.MONITORING


def test_emergency_persists_until_manual_reset():
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.process_gesture("SOS")
    fsm.process_gesture("NORMAL")

    assert fsm.state == GestureState.EMERGENCY

    fsm.reset_emergency()
    assert fsm.state == GestureState.IDLE


def test_hardware_never_automatically_authorized():
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.process_gesture("SOS")

    assert fsm.hardware_activation_authorized is False


def test_none_gesture_raises_error():
    fsm = GestureFSM()
    fsm.start_monitoring()

    with pytest.raises(ValueError):
        fsm.process_gesture(None)


def test_sos_ignored_while_idle():
    fsm = GestureFSM()
    fsm.process_gesture("SOS")

    assert fsm.state == GestureState.IDLE


def test_emergency_cannot_be_stopped_by_stop_monitoring():
    fsm = GestureFSM()
    fsm.start_monitoring()
    fsm.process_gesture("SOS")
    fsm.stop_monitoring()

    assert fsm.state == GestureState.EMERGENCY
