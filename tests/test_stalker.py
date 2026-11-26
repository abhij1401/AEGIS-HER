
from aegis.decision.stalker_tracker import StalkerTracker


def test_first_suspicious_observation():
    tracker = StalkerTracker(suspicion_threshold=3)

    result = tracker.update("person_1", True)

    assert result["observations"] == 1
    assert result["repeated_suspicious_activity"] is False
    assert result["hardware_activation_authorized"] is False


def test_second_suspicious_observation():
    tracker = StalkerTracker(suspicion_threshold=3)

    tracker.update("person_1", True)
    result = tracker.update("person_1", True)

    assert result["suspicious_observations"] == 2
    assert result["repeated_suspicious_activity"] is False


def test_third_suspicious_observation():
    tracker = StalkerTracker(suspicion_threshold=3)

    tracker.update("person_1", True)
    tracker.update("person_1", True)
    result = tracker.update("person_1", True)

    assert result["repeated_suspicious_activity"] is True
    assert result["requires_review"] is True
    assert result["risk_signal"] == "REPEATED_SUSPICIOUS_ACTIVITY"


def test_different_track_ids():
    tracker = StalkerTracker(suspicion_threshold=3)

    tracker.update("person_1", True)
    result = tracker.update("person_2", True)

    assert result["track_id"] == "person_2"
    assert result["suspicious_observations"] == 1


def test_hardware_not_activated():
    tracker = StalkerTracker(suspicion_threshold=3)

    for _ in range(3):
        result = tracker.update("person_1", True)

    assert result["hardware_activation_authorized"] is False
