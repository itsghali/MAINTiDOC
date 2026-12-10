"""Launch the offline P6-S3 CUDA runtime from the workspace virtual environment."""

import json
import os
from pathlib import Path
import subprocess
import sys

from maintidoc.observability import worker_environment
from run_s2_reranker_pilot import ROOT, RUNTIME


def main():
    action, *args = sys.argv[1:]
    script = {"train": "train_s3_reranker.py", "evaluate": "evaluate_s3_reranker.py"}[action]
    local = Path(__file__).with_name(script)
    if any(arg in ("--audit", "--help", "-h") for arg in args):
        return subprocess.call([sys.executable, "-B", "-u", str(local), *args], cwd=ROOT)
    runtime = json.loads(RUNTIME.read_bytes())
    python = Path(runtime["python"])
    if not python.is_file():
        raise FileNotFoundError(f"Archived CUDA Python is unavailable: {python}")
    for library_path in runtime["library_paths"]:
        if not Path(library_path).is_dir():
            raise FileNotFoundError(f"Archived CUDA dependency is unavailable: {library_path}")

    env = worker_environment(dict(os.environ, PYTHONPATH=os.pathsep.join([str(ROOT / "src"), *runtime["library_paths"]])))
    return subprocess.call([str(python), "-B", "-X", "utf8", "-u", str(local), *args], cwd=ROOT, env=env)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(f"[P6-S3] {error}")
