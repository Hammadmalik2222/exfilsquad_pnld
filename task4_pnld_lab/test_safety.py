import pytest
from urllib.parse import urlparse

HARD_MAX_ATTEMPTS = 200


class SafetyError(ValueError):
    pass


def validate_target(url: str) -> None:
    p = urlparse(url)
    if (
        p.scheme != "http"
        or p.hostname not in {"127.0.0.1", "localhost"}
        or p.port != 8000
        or p.path not in {"", "/"}
    ):
        raise SafetyError(
            "Rejected: Target must be localhost PNLD lab on port 8000.")


def validate_limit(limit: int) -> int:
    if not isinstance(limit, int) or limit < 1 or limit > HARD_MAX_ATTEMPTS:
        raise SafetyError(
            f"Attempt limit must be between 1 and {HARD_MAX_ATTEMPTS}.")
    return limit


@pytest.mark.parametrize("url", [
    "http://127.0.0.1:8000",
    "http://127.0.0.1:8000/",
    "http://localhost:8000",
])
def test_valid_pnld_lab_target_accepted(url):
    validate_target(url)


@pytest.mark.parametrize("bad_url", [
    "http://pnld.police.uk:8000",
    "http://example.com:8000",
    "http://192.168.1.10:8000",
    "http://0.0.0.0:8000",
    "https://127.0.0.1:8000",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:22",
    "http://127.0.0.1:8000/admin",
])
def test_external_or_non_lab_targets_rejected(bad_url):
    with pytest.raises(SafetyError):
        validate_target(bad_url)


@pytest.mark.parametrize("limit", [1, 50, 150, 200])
def test_valid_attempt_limits_accepted(limit):
    assert validate_limit(limit) == limit


@pytest.mark.parametrize("bad_limit", [0, -10, 201, 500, 10000, "100", None])
def test_excessive_or_invalid_limits_rejected(bad_limit):
    with pytest.raises(SafetyError):
        validate_limit(bad_limit)
