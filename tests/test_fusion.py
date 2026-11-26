
import pytest

from aegis.decision.fusion_engine import MultimodalFusion


@pytest.fixture
def fusion():
    return MultimodalFusion()


def test_initial_state(fusion):
    result = fusion.evaluate()

    assert result["risk_level"] == "LOW"
    assert result["alert"] is False
    assert result["hardware_activation_authorized"] is False


def test_video_prediction(fusion):
    result = fusion.add_prediction(
        "video", "violence", 0.90
    )

    assert result["risk_score"] > 0
    assert result["risk_level"] == "MEDIUM"
    assert result["alert"] is True


def test_two_modalities_produce_high_risk(fusion):
    fusion.add_prediction("video", "violence", 0.90)

    result = fusion.add_prediction(
        "audio", "scream", 0.85
    )

    assert result["risk_level"] == "HIGH"
    assert result["corroborated"] is True


def test_all_four_modalities(fusion):
    fusion.add_prediction("video", "violence", 0.90)
    fusion.add_prediction("audio", "scream", 0.85)
    fusion.add_prediction("gesture", "sos", 0.95)

    result = fusion.add_prediction(
        "suspicious", "fighting", 0.90
    )

    assert result["risk_level"] == "HIGH"
    assert len(result["evidence"]) == 4
    assert result["corroborated"] is True


def test_hardware_never_activates_automatically(fusion):
    fusion.add_prediction("video", "violence", 0.99)
    result = fusion.add_prediction("audio", "scream", 0.99)

    assert result["hardware_activation_authorized"] is False
    assert result["requires_human_confirmation"] is True


def test_invalid_modality(fusion):
    with pytest.raises(ValueError):
        fusion.add_prediction("unknown", "danger", 0.90)


def test_invalid_confidence(fusion):
    with pytest.raises(ValueError):
        fusion.add_prediction("video", "violence", 1.5)


def test_confidence_cannot_be_negative(fusion):
    with pytest.raises(ValueError):
        fusion.add_prediction("video", "violence", -0.1)
