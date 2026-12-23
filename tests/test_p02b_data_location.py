"""P02b (CHG-0469): opt-in catalogue/state location for the isolated qualification store."""
import sys

import pytest

from manual_import import data_location


@pytest.mark.parametrize('value', ['data/phase7/s2/p02b/qual-data/maintenance', 'data/benchmarks/maintenance'])
def test_accepted_locations(value):
    assert data_location('X', 'data/benchmarks/maintenance', {'X': value}).as_posix() == value


@pytest.mark.parametrize('value', ['', 'docs/private', '../data/x', 'data/../docs', 'C:/data/x', '/data/x', 'data\\x'])
def test_refused_locations(value):
    with pytest.raises(ValueError):
        data_location('X', 'data/benchmarks/maintenance', {'X': value})


def test_default_is_unchanged():
    assert data_location('UNSET_VARIABLE_P02B', 'data/benchmarks/maintenance', {}).as_posix() == 'data/benchmarks/maintenance'


def _import_in_subprocess(**env):
    import os
    import subprocess
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    environ = {k: v for k, v in os.environ.items()
               if k not in ('MAINTIDOC_UI_CATALOGUE_DIR', 'MAINTIDOC_UI_LIVE_DIR', 'MAINTIDOC_UI_STORE_PROJECT')}
    environ.update(env, PYTHONPATH=os.pathsep.join(str(root / p) for p in ('src', '.', 'scripts/phase1')))
    code = ('import manual_processing as m; print(m.MAINTENANCE.as_posix(), m.LIVE.as_posix())')
    return subprocess.run([sys.executable, '-c', code], cwd=root, env=environ, capture_output=True, text=True)


def test_override_refused_with_owner_store_and_accepted_with_isolated_store():
    """Module-level guard, checked in a fresh interpreter (no reload in the test process)."""
    refused = _import_in_subprocess(MAINTIDOC_UI_CATALOGUE_DIR='data/phase7/s2/p02b/qual-data/maintenance')
    assert refused.returncode != 0 and 'INVALID_CONFIG' in refused.stderr
    accepted = _import_in_subprocess(MAINTIDOC_UI_STORE_PROJECT='maintidoc-p7s2-qual',
                                     MAINTIDOC_UI_CATALOGUE_DIR='data/phase7/s2/p02b/qual-data/maintenance',
                                     MAINTIDOC_UI_LIVE_DIR='data/phase7/s2/p02b/qual-data/live')
    assert accepted.returncode == 0, accepted.stderr
    assert accepted.stdout.split() == ['data/phase7/s2/p02b/qual-data/maintenance', 'data/phase7/s2/p02b/qual-data/live']
    default = _import_in_subprocess()
    assert default.stdout.split() == ['data/benchmarks/maintenance', 'data/presentation/live']
