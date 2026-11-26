"""Fill missing wheel top_level metadata using Python's own observed inference.

No existing file is overwritten; no model or library source is changed. The
before/after package-to-distribution mapping must be identical. Run in the exact
configured worker Python with its selected PYTHONPATH and pass an output JSON.
"""
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import importlib.metadata as metadata
import json
from pathlib import Path
import sys
import time


def main():
    output = Path(sys.argv[1])
    allowed = {Path(p).resolve() for p in json.loads(Path(sys.argv[2]).read_text(encoding='utf-8'))}
    report = dict(status='RUNNING', started_at=datetime.now(timezone.utc).isoformat(), created=[], original_files={})
    assert not output.exists()
    write = lambda: output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    write()
    before = defaultdict(list)
    started = time.monotonic()
    try:
        # Exact same declared/inferred names as this installed Python version.
        for dist in metadata.distributions():
            declared = metadata._top_level_declared(dist)
            names = declared or list(metadata._top_level_inferred(dist))
            name = dist.metadata['Name']
            for package in names:
                before[package].append(name)
            location = Path(dist._path).resolve()
            if declared or location.parent not in allowed or not names:
                continue
            target = location / 'top_level.txt'
            if target.exists():
                continue
            for basename in ['METADATA', 'RECORD']:
                path = location / basename
                if path.is_file():
                    report['original_files'][str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
            text = '\n'.join(sorted(set(names))) + '\n'
            with target.open('x', encoding='utf-8') as stream:
                stream.write(text)
            report['created'].append(dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                                          distribution=name, version=dist.version, inferred_names=sorted(set(names))))
            write()
        after_started = time.monotonic()
        after = metadata.packages_distributions()
        assert dict(before) == after, 'Package-to-distribution mapping changed'
        assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest() == h for p, h in report['original_files'].items())
        report.update(status='PASS', mapping_equivalent=True, existing_files_unchanged=True,
                      seconds=time.monotonic() - started, after_mapping_seconds=time.monotonic() - after_started,
                      package_count=len(after), finished_at=datetime.now(timezone.utc).isoformat())
    except Exception:
        import traceback
        report.update(status='FAILED', diagnostic=traceback.format_exc())
        raise
    finally:
        write()


if __name__ == '__main__':
    main()
