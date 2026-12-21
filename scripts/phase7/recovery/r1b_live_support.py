"""R1-B live-run support: private runtime copy, memory snapshots and sampler.

No credentials are printed. The runtime copy is written without BOM (the R1
runner's first attempts failed on a UTF-8 BOM, see R1 evidence).
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'src'))

from maintidoc.assistant.memory_admission import (  # noqa: E402
    MIB, headroom_bytes, load_costs, plan_residency, read_system_memory,
)
from maintidoc.security.governance import Policy  # noqa: E402


def processes():
    """Private/working-set bytes of the processes that matter for commit."""
    script = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe' OR Name='llama-server.exe' OR "
              "Name='ollama.exe'\" | ForEach-Object { $p = Get-Process -Id $_.ProcessId -ErrorAction "
              "SilentlyContinue; if ($p) { [pscustomobject]@{pid=$_.ProcessId; ppid=$_.ParentProcessId; "
              "name=$_.Name; private=$p.PrivateMemorySize64; ws=$p.WorkingSet64; "
              "worker=([string]$_.CommandLine -match 'maintidoc\\.assistant\\.(cpu_)?worker'); "
              "server=([string]$_.CommandLine -match '(serve_s2|r4_serve)\\.py')} } } | ConvertTo-Json -Compress")
    try:
        out = subprocess.run(['powershell', '-NoProfile', '-Command', script], capture_output=True,
                             text=True, timeout=60).stdout.strip()
        data = json.loads(out) if out else []
        return data if isinstance(data, list) else [data]
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def gpu():
    try:
        out = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        used, total = (int(x) for x in out.split(','))
        return dict(used_mib=used, total_mib=total)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def snapshot():
    snap = read_system_memory()
    record = dict(t=round(time.time(), 3))
    if snap is not None:
        record.update(commit_available_mib=round(snap.available_commit_bytes / MIB, 1),
                      commit_total_mib=round(snap.commit_total_bytes / MIB, 1),
                      commit_limit_mib=round(snap.commit_limit_bytes / MIB, 1),
                      physical_available_mib=round(snap.physical_available_bytes / MIB, 1))
    procs = processes()
    if procs is not None:
        record['processes'] = []
        for p in procs:
            # A process can exit between the CIM inventory and reading its counters.
            if not isinstance(p, dict) or not (p.get('server') or p.get('worker')
                                               or p.get('name') in ('ollama.exe', 'llama-server.exe')):
                continue
            if not all(isinstance(p.get(k), int) for k in ('pid', 'ppid', 'private', 'ws')):
                record['partial_process_sample'] = True
                continue
            record['processes'].append(dict(pid=p['pid'], ppid=p['ppid'], name=p.get('name'),
                role='server' if p.get('server') else 'model_worker' if p.get('worker')
                else 'qwen_runner' if p.get('name') == 'llama-server.exe' else 'other',
                private_mib=round(p['private'] / MIB, 1), working_set_mib=round(p['ws'] / MIB, 1)))
    record['gpu'] = gpu()
    return record


def preflight(output):
    snap = read_system_memory()
    costs = load_costs()
    head = headroom_bytes()
    cpu = ('torch_runtime', 'bge', 'reranker', 'clip_text')
    with_qwen = plan_residency(snap, (*cpu, 'qwen_runner'), costs=costs, headroom=head)
    record = dict(snapshot(), headroom_mib=round(head / MIB, 1),
                  costs_mib={k: [round(v.steady / MIB), round(v.load_peak / MIB), round(v.infer_peak / MIB)]
                             for k, v in costs.items()},
                  plan_cpu_only=plan_residency(snap, cpu, costs=costs, headroom=head).public(),
                  plan_with_cold_qwen=with_qwen.public())
    Path(output).write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(json.dumps(dict(commit_available_mib=record.get('commit_available_mib'),
                          plan_with_cold_qwen=with_qwen.mode,
                          full_deficit_mib=with_qwen.public()['full_deficit_mib'])))


def sample(output, stop_file, interval):
    with open(output, 'a', encoding='utf-8') as handle:
        while True:
            final = Path(stop_file).exists()
            try:
                row = snapshot()
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as exc:
                row = dict(t=time.time(), sample_error=type(exc).__name__)
            if final:
                row['final'] = True
            handle.write(json.dumps(row) + '\n')
            handle.flush()
            if final:
                return
            time.sleep(interval)


def runtime_copy(source, target, run_dir, overrides, *, preserve_quota=False):
    config = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    run_path = Path(run_dir).resolve()
    # Qualification state is separate from the source runtime's quota/history DB.
    # Never clear or rewrite its usage records.
    private = run_path / 'private'
    private.mkdir(parents=True, exist_ok=True)
    if preserve_quota:
        if not config.get('MAINTIDOC_WEB_SESSION_DB'):
            raise ValueError('Preserving quotas requires the source runtime session database')
    else:
        config['MAINTIDOC_WEB_SESSION_DB'] = str(private / 'web.sqlite3')
    if 'MAINTIDOC_MCP_DATABASE' in config:
        import sqlite3
        source_db = Path(config['MAINTIDOC_MCP_DATABASE']).resolve()
        target_db = private / 'fictional-maintenance.sqlite3'
        with sqlite3.connect(f'file:{source_db.as_posix()}?mode=ro', uri=True) as src:
            with sqlite3.connect(target_db) as dst:
                src.backup(dst)
        config['MAINTIDOC_MCP_DATABASE'] = str(target_db)
    if not preserve_quota:
        policy = Policy().model_copy(update=dict(window_seconds=3600, requests=240,
                                                 models=1920, gpu=480, photos=120))
        policy_file = private / 'qualification-policy.json'
        policy_file.write_text(policy.model_dump_json(indent=2), encoding='utf-8')
        config['MAINTIDOC_GOVERNANCE_POLICY'] = str(policy_file)
    config['MAINTIDOC_OBSERVABILITY_DIR'] = str(Path(run_dir) / 'traces')
    config['MAINTIDOC_OBSERVABILITY_MODE'] = 'local'
    config['MAINTIDOC_QUALITY_DIAGNOSTICS_FILE'] = str(Path(run_dir) / 'quality-r1b.jsonl')
    config['MAINTIDOC_RECOVERY_RANK_TRACE'] = '1'
    # First R1-B run hit the 10 MB default writer cap after 6 of 12 turns.
    config.setdefault('MAINTIDOC_OBSERVABILITY_MAX_BYTES', '200000000')
    # Second R1-B run then hit the 10 000-event default cap after 8 of 12 turns.
    config.setdefault('MAINTIDOC_OBSERVABILITY_MAX_EVENTS', '1000000')
    for item in overrides:
        key, _, value = item.partition('=')
        if not key.startswith('MAINTIDOC_'):
            raise SystemExit('only MAINTIDOC_ overrides are accepted')
        if key in {'MAINTIDOC_GOVERNANCE_POLICY', 'MAINTIDOC_WEB_SESSION_DB',
                   'MAINTIDOC_MCP_DATABASE'}:
            raise SystemExit(f'{key} is fixed for isolated qualification')
        if value == '':
            config.pop(key, None)
        else:
            config[key] = value
    Path(target).parent.mkdir(parents=True, exist_ok=True)
    Path(target).write_text(json.dumps(config, indent=2), encoding='utf-8')
    public = {k: ('<redacted>' if any(t in k for t in ('SECRET', 'KEY', 'PASSWORD', 'TOKEN')) else v)
              for k, v in config.items()}
    from maintidoc.assistant.documentary_profile import resolve_documentary_profile
    effective = {**os.environ, **config}
    effective.setdefault("MAINTIDOC_STARTUP_PREWARM", "1")  # serve_s2 launcher default
    profile = resolve_documentary_profile(effective, default="interactive")
    public["documentary_profile"] = profile.audit()
    public["preserve_quota"] = preserve_quota
    (Path(run_dir) / 'runtime-config-public.json').write_text(json.dumps(public, indent=2), encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('preflight'); p.add_argument('--output', required=True)
    p = sub.add_parser('sample'); p.add_argument('--output', required=True); p.add_argument('--stop-file', required=True)
    p.add_argument('--interval', type=float, default=5.0)
    p = sub.add_parser('runtime'); p.add_argument('--source', required=True); p.add_argument('--target', required=True)
    p.add_argument('--run-dir', required=True); p.add_argument('--set', action='append', default=[])
    p.add_argument('--preserve-quota', action='store_true')
    args = parser.parse_args()
    if args.command == 'preflight':
        preflight(args.output)
    elif args.command == 'sample':
        sample(args.output, args.stop_file, args.interval)
    else:
        runtime_copy(args.source, args.target, args.run_dir, args.set, preserve_quota=args.preserve_quota)
