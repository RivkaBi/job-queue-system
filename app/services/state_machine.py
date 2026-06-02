ALLOWED_TRANSITIONS = {
    "SCHEDULED": {"PENDING", "CANCELLED"},
    "PENDING": {"PROCESSING", "CANCELLED"},
    "PROCESSING": {"COMPLETED", "FAILED"},
    "FAILED": {"PENDING"},
    "COMPLETED": set(),
    "CANCELLED": set(),
}


def can_transition(from_status: str, to_status: str) -> bool:
    return to_status in ALLOWED_TRANSITIONS.get(from_status, set())


def validate_transition(from_status: str, to_status: str) -> None:
    if not can_transition(from_status, to_status):
        raise ValueError(
            f"Invalid job status transition: {from_status} -> {to_status}"
        )