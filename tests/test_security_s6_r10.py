"""R-10 regression tests: fixed-code logging on periodic purge failure and no traceback frames in MAINTIDOC_STARTUP_FAILURE."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_r10_web_periodic_purge_logs_fixed_code_not_silent_pass():
    src = (ROOT / 'src/maintidoc/security/web.py').read_text(encoding='utf-8')
    assert 'except Exception:pass' not in src
    assert 'periodic_purge_failed' in src


def test_r10_assistant_ui_startup_failure_omits_traceback_frames():
    src = (ROOT / 'scripts/phase1/assistant_ui.py').read_text(encoding='utf-8')
    assert 'MAINTIDOC_STARTUP_FAILURE' in src
    assert '"frames":' not in src
    assert 'extract_tb' not in src
