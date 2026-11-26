"""S4 observations of the unchanged application, never a global certification.

Cold means worker stopped and dedicated Ollama model unloaded, not OS-cache cold.
Repeated means the same server/index; ask() still unloads models on every request.
"""
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import threading
import time
import traceback
import uuid

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/phase1'))
sys.path.insert(0, str(ROOT / 'scripts/phase2'))
import assistant_service as app
from manual_processing import documents
from verify_grounding import run_application


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Sampler:
    """Sample harness+descendant RSS and total device memory, not true peaks."""
    def __init__(self):
        self.stop = threading.Event()
        self.rows = []
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):
        while not self.stop.is_set():
            row = dict(monotonic=time.monotonic())
            try:
                parent = psutil.Process()
                processes = [parent] + parent.children(recursive=True)
                row['python_tree_rss_bytes'] = sum(p.memory_info().rss for p in processes if p.is_running())
            except (psutil.Error, OSError) as error:
                row['rss_error'] = type(error).__name__
            try:
                result = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
                                        capture_output=True, text=True, timeout=5,
                                        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), check=True)
                row['system_gpu_used_mib'] = [int(x) for x in result.stdout.splitlines()]
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                row['gpu_error'] = type(error).__name__
            self.rows.append(row)
            self.stop.wait(1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join(timeout=7)


def main():
    folder = ROOT / 'data/phase2/s4' / ('performance-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    files = (list((ROOT / 'src/maintidoc/assistant').glob('*.py')) +
             list((ROOT / 'prompts').glob('*.yaml')) +
             [ROOT / 'scripts/phase1/assistant_service.py', ROOT / 'scripts/phase1/assistant_ui.py',
              ROOT / 'scripts/phase2/verify_grounding.py',
              ROOT / 'scripts/phase2/prepare_runtime_metadata.py', Path(__file__)])
    hashes = {str(p.relative_to(ROOT)): sha(p) for p in files}
    for p in files:
        target = folder / 'code' / p.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    report = dict(status='RUNNING', code_sha256=hashes, cases=[], human_closure='PENDING',
                  phase2_delivery='NOT_VALIDATED', measurements_only=True,
                  protocol=dict(cold='worker stopped; dedicated VLM unloaded; OS caches untouched',
                                repeated='same stores/server; application still reloads models',
                                sample='existing development cases; no representative/global p95',
                                timing='inclusive wrappers; nested events must not be summed',
                                memory='1s requested sampling; Python tree excludes preexisting Ollama/Docker; GPU total includes other processes'))
    write(folder / 'summary.json', report)
    print('EVIDENCE ' + str(folder.relative_to(ROOT)), flush=True)
    manual = next(d for d in documents() if d['pages'] == 110)
    events = []
    originals = {}

    def instrument(name):
        original = getattr(app, name)
        originals[name] = original

        def measured(*args, **kwargs):
            start = time.monotonic()
            event = dict(operation=name, start=start, status='RUNNING')
            if name == 'worker':
                event['phase'] = args[2]
            if name == 'api':
                event['path'] = args[1]
                body = args[2] if len(args) > 2 else kwargs.get('body')
                if body:
                    event['keep_alive'] = body.get('keep_alive')
            try:
                value = original(*args, **kwargs)
                event['status'] = 'PASS'
                if name == 'api' and isinstance(value, dict):
                    event['server_metrics'] = {k: value[k] for k in ['total_duration', 'load_duration', 'prompt_eval_count', 'prompt_eval_duration', 'eval_count', 'eval_duration'] if k in value}
                return value
            except Exception as error:
                event.update(status='FAILED', error=getattr(error, 'code', type(error).__name__))
                raise
            finally:
                event['seconds'] = time.monotonic() - start
                events.append(event)
        setattr(app, name, measured)

    try:
        app.release_worker()
        report['runtime'] = app.ensure_ollama()
        report['model_catalogue_before'] = app.api(app.OLLAMA, '/api/tags')
        app.api(app.OLLAMA, '/api/generate', dict(model=app.MODEL, keep_alive=0))
        report['initial_residency'] = app.api(app.OLLAMA, '/api/ps')
        assert not report['initial_residency']['models'], 'Dedicated server must start with no resident model'
        for name in ['worker', 'search', 'generate', 'review_value', 'authorize_result', 'api']:
            instrument(name)
        # Fixed before observation; no tuning or choosing cases from results.
        selected = [('cold_known', 'known'), ('repeat_known', 'known'),
                    ('absent', 'absent'), ('photo_mismatch', 'photo_mismatch'), ('risk', 'risk')]
        report['selected_cases'] = selected
        write(folder / 'summary.json', report)
        for label, case in selected:
            events.clear()
            item = dict(name=label, application_case=case, status='RUNNING')
            report['cases'].append(item)
            print('CASE ' + label, flush=True)
            started = time.monotonic()
            with Sampler() as sampler:
                try:
                    item['application'] = run_application(case, manual)
                    item['status'] = 'PASS'
                except Exception:
                    item.update(status='FAILED', diagnostic=traceback.format_exc())
            item.update(wall_seconds_including_render=time.monotonic() - started, events=list(events),
                        samples=len(sampler.rows))
            write(folder / (label + '-samples.json'), sampler.rows)
            rss = [x['python_tree_rss_bytes'] for x in sampler.rows if 'python_tree_rss_bytes' in x]
            gpu = [max(x['system_gpu_used_mib']) for x in sampler.rows if x.get('system_gpu_used_mib')]
            item['sampled_python_tree_max_rss_bytes'] = max(rss, default=None)
            item['sampled_system_gpu_max_mib'] = max(gpu, default=None)
            if 'application' in item:
                seconds = item['application']['elapsed_seconds']
                item['observed_over_30s_target'] = seconds >= 30
                item['observed_over_60s_budget'] = seconds > 60
            write(folder / 'summary.json', report)
            print(item['status'] + ' ' + label + ' ' + str(round(item['wall_seconds_including_render'], 2)) + 's', flush=True)
            if item['status'] != 'PASS':
                raise AssertionError('Application case failed; evidence retained')
        report['model_catalogue_after'] = app.api(app.OLLAMA, '/api/tags')
        assert report['model_catalogue_before'] == report['model_catalogue_after']
        assert hashes == {str(p.relative_to(ROOT)): sha(p) for p in files}
        report.update(status='PASS', code_unchanged=True, model_catalogue_unchanged=True,
                      global_p95_certified=False, global_quality_certified=False,
                      budget_60s_compliant=not any(c.get('observed_over_60s_budget') for c in report['cases']))
    except Exception:
        report.update(status='FAILED', diagnostic=traceback.format_exc())
        raise
    finally:
        for name, original in originals.items():
            setattr(app, name, original)
        app.release_worker()
        report['finished_at'] = datetime.now(timezone.utc).isoformat()
        write(folder / 'summary.json', report)


if __name__ == '__main__':
    main()
