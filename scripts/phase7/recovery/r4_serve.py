"""Loopback-only R4 test server. Fault injection never enters the application API."""

import argparse
import json
import logging
import os
from pathlib import Path
import sys
import threading
import time
from urllib.parse import urlsplit

import uvicorn


def terminate_idle_cpu(manager):
    # Same lock order as ModelLifecycle.session. Only this server's own Popen handle.
    lifecycle = manager.lifecycle
    with lifecycle._lock, manager._lock:
        client = manager._client
        if (lifecycle.state != 'IDLE' or lifecycle._requests or lifecycle.expired()
                or client is None or client.process.poll() is not None
                or 'bge' not in client.resident):
            raise RuntimeError('NO_IDLE_OWNED_CPU_WORKER')
        client.process.terminate()
        client.process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime', type=Path, required=True)
    args = parser.parse_args()
    private = args.runtime.resolve(strict=True)
    run = private.parents[1]
    if private.name != 'runtime-r1b.json' or not run.name.startswith('r4-check-'):
        raise ValueError('ISOLATED_R4_RUNTIME_REQUIRED')
    config = json.loads(private.read_bytes())
    if Path(config['MAINTIDOC_WEB_SESSION_DB']).resolve() != private.parent / 'web.sqlite3':
        raise ValueError('ISOLATED_SESSION_DB_REQUIRED')
    origin = urlsplit(config['MAINTIDOC_WEB_ORIGIN'])
    if origin.scheme != 'http' or origin.hostname != '127.0.0.1' or not origin.port:
        raise ValueError('LOOPBACK_ONLY')
    os.environ.update(config)
    logger = logging.getLogger('maintidoc.runtime.residency')
    logger.setLevel(logging.INFO)
    logger.addHandler(logging.StreamHandler())
    server = uvicorn.Server(uvicorn.Config('maintidoc.security.web:from_environment',
        factory=True, host='127.0.0.1', port=origin.port, access_log=False,
        log_level='warning', proxy_headers=False))

    def control():
        announced = False
        failed = False
        while not server.should_exit:
            if (run / 'stop.request').exists():
                server.should_exit = True
                return
            if server.started and not announced:
                (run / 'listening').touch(exist_ok=False)
                announced = True
            if (announced and not failed and os.getenv('MAINTIDOC_R4_SCENARIO') == 'recovery'
                    and (run / 'fail-idle-worker.request').is_file()):
                failed = True
                terminate_idle_cpu(sys.modules['assistant_service'].CPU_MANAGER)
                (run / 'fail-idle-worker.done').touch(exist_ok=False)
            time.sleep(.25)

    threading.Thread(target=control, daemon=True).start()
    server.run()
    if not server.started:
        raise RuntimeError('SERVER_START_FAILED')
    base = sys.modules['assistant_service']
    owned = [m._client.process for m in (base.CPU_MANAGER, base.CUDA_MANAGER) if m._client]
    base.shutdown_runtime()
    if any(process.poll() is None for process in owned):
        raise RuntimeError('OWNED_WORKER_STILL_RUNNING')
    (run / 'graceful-stop.json').write_text(json.dumps({
        'server_pid': os.getpid(), 'owned_workers_checked': len(owned),
        'workers_exited': True, 'qwen_unload_acknowledged': not base.QWEN_RETAINED.is_set(),
    }), encoding='utf-8')


if __name__ == '__main__':
    main()
