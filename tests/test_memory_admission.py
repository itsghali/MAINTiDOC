import pytest

from maintidoc.assistant.memory_admission import (
    MemorySnapshot,
    can_admit,
    read_commit_memory,
)


def test_available_commit():
    assert MemorySnapshot(60, 100).available_commit_bytes == 40


def test_admission_exact_boundary():
    assert can_admit(MemorySnapshot(60, 100), 30, 10) is True


def test_admission_insufficient_memory():
    assert can_admit(MemorySnapshot(61, 100), 30, 10) is False


def test_unknown_memory_not_treated_as_available():
    assert can_admit(None, 30, 10) is None


@pytest.mark.parametrize("total,limit", [
    (-1, 100),
    (101, 100),
    (0, -1),
])
def test_invalid_counters(total, limit):
    with pytest.raises(ValueError):
        MemorySnapshot(total, limit)


@pytest.mark.parametrize("required,reserve", [
    (-1, 0),
    (0, -1),
    (True, 0),
    (0, False),
])
def test_invalid_admission_parameters(required, reserve):
    with pytest.raises(ValueError):
        can_admit(MemorySnapshot(0, 100), required, reserve)


def test_platform_observation():
    snapshot = read_commit_memory()
    if snapshot is not None:
        assert snapshot.commit_limit_bytes > 0
        assert snapshot.available_commit_bytes >= 0
