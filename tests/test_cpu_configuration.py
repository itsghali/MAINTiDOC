import pytest

from maintidoc import config
from maintidoc.config import (
    CpuSettings,
    CPU_THREADS_VARIABLE,
    CPU_INTEROP_THREADS_VARIABLE,
    get_cpu_settings,
)


@pytest.mark.parametrize(
    "available,expected",
    [(1, 1), (2, 2), (4, 4), (8, 8), (20, 8), (None, 1)]
)
def test_adaptive_default(monkeypatch, available, expected):
    monkeypatch.setattr(
        config.os, "cpu_count", lambda: available
    )

    settings = CpuSettings.from_environment({})

    assert settings.threads == expected
    assert settings.interop_threads == 1


def test_explicit_configuration(monkeypatch):
    monkeypatch.setattr(
        config.os, "cpu_count", lambda: 16
    )

    settings = CpuSettings.from_environment({
        CPU_THREADS_VARIABLE: "6",
        CPU_INTEROP_THREADS_VARIABLE: "2",
    })

    assert settings.threads == 6
    assert settings.interop_threads == 2


@pytest.mark.parametrize(
    "value",
    ["", " ", "0", "-1", "1.5", "abc", "17"]
)
@pytest.mark.parametrize(
    "variable",
    [CPU_THREADS_VARIABLE, CPU_INTEROP_THREADS_VARIABLE]
)
def test_invalid_configuration(monkeypatch, value, variable):
    monkeypatch.setattr(
        config.os, "cpu_count", lambda: 16
    )

    with pytest.raises(ValueError):
        CpuSettings.from_environment({variable: value})


def test_dynamic_environment(monkeypatch):
    monkeypatch.setattr(
        config.os, "cpu_count", lambda: 16
    )

    monkeypatch.delenv(
        CPU_INTEROP_THREADS_VARIABLE, raising=False
    )

    monkeypatch.setenv(CPU_THREADS_VARIABLE, "2")
    first = get_cpu_settings()

    monkeypatch.setenv(CPU_THREADS_VARIABLE, "4")
    second = get_cpu_settings()

    assert first.threads == 2
    assert second.threads == 4


@pytest.mark.parametrize(
    "value", [True, 1.5, "2", 0, -1]
)
def test_invalid_direct_configuration(value):
    with pytest.raises(ValueError):
        CpuSettings(threads=value, interop_threads=1)
