import pytest

from app.services.state_machine import (
    can_transition,
    validate_transition,
)


def test_valid_transitions():
    assert can_transition("PENDING", "PROCESSING")
    assert can_transition("FAILED", "PENDING")
    assert can_transition("SCHEDULED", "CANCELLED")


def test_invalid_transitions():
    assert not can_transition("COMPLETED", "PENDING")
    assert not can_transition("CANCELLED", "PENDING")
    assert not can_transition("PROCESSING", "CANCELLED")


def test_validate_transition_raises():
    with pytest.raises(ValueError):
        validate_transition(
            "COMPLETED",
            "PENDING",
        )