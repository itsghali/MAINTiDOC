"""P7-S3 P04 live run: web server, real Keycloak, stores and models, then the Playwright ticket spec.

    python scripts/phase7/run_p7s3_ticket_ui.py --idp data/phase7/s1-smoke/idp

Start the document stores and Keycloak first. The run uses private copies of the runtime configuration and a
new FICTITIOUS ticket database; it stops only the server it started. Evidence: data/phase7/s3/p04/live-<time>/.
"""
import argparse
from contextlib import closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts/phase7/recovery')]
from maintidoc.maintenance.ticket_demo import initialize_ticket_demo  # noqa: E402
from r1b_live_support import runtime_copy, snapshot  # noqa: E402

ORIGIN = 'http://127.0.0.1:18506'
PROFILE = ('MAINTIDOC_DOCUMENTARY_PROFILE=generic-comparison', 'MAINTIDOC_STARTUP_PREWARM=1',
           'MAINTIDOC_ASSISTANT_RUNTIME=local', 'MAINTIDOC_CPU_THREADS=4', 'MAINTIDOC_CPU_INTEROP_THREADS=1',
           'MAINTIDOC_RERANK_BATCH_SIZE=4',
           'MAINTIDOC_VLM_DIGEST=e15635ee93129fd2086640926e900c37589c5167561104abc3914bd6644c7e07')


def rows(path, sql):
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        return db.execute(sql).fetchall()


def chromium():
    if os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE'):
        return os.environ['PLAYWRIGHT_CHROMIUM_EXECUTABLE']
    found = sorted(Path(os.environ['LOCALAPPDATA'], 'ms-playwright').glob(
        'chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    if not found:
        raise SystemExit('No local Playwright browser; none is downloaded')
    return str(found[-1])


def wait_for_server(server):
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if server.poll() is not None:
            raise SystemExit(f'Server exited early: {server.returncode}')
        try:
            with urllib.request.urlopen(ORIGIN + '/', timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.5)
    raise SystemExit('Server not reachable')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--idp', type=Path, required=True, help='folder with private/runtime.json and credentials.json')
    parser.add_argument('--photo', type=Path, default=ROOT / 'data/phase7/s2/p02/photos/san-fig04.png')
    args = parser.parse_args()
    out = ROOT / 'data/phase7/s3/p04' / datetime.now(timezone.utc).strftime('live-%Y%m%dT%H%M%SZ')
    (out / 'screenshots').mkdir(parents=True)
    database = out / 'private/tickets.sqlite3'
    runtime = out / 'private/runtime.json'
    runtime_copy(args.idp / 'private/runtime.json', runtime, out,
                 [*PROFILE, f'MAINTIDOC_TICKET_DATABASE={database}'])
    initialize_ticket_demo(database)
    before = {r[0] for r in rows(database, 'SELECT ticket_id FROM tickets')}
    environment = os.environ | {
        'PYTHONPATH': os.pathsep.join([str(ROOT / 'src'), str(ROOT / 'scripts/phase1')]),
        'MAINTIDOC_SMOKE_ORIGIN': ORIGIN, 'MAINTIDOC_SMOKE_RUN_DIR': str(args.idp.resolve()),
        'MAINTIDOC_P7S3_OUTPUT': str(out), 'MAINTIDOC_P7S3_TICKET_DB': str(database),
        'MAINTIDOC_P7S3_PHOTO': str(args.photo.resolve()), 'PLAYWRIGHT_CHROMIUM_EXECUTABLE': chromium(),
        'PLAYWRIGHT_JUNIT_OUTPUT_FILE': str(out / 'playwright.xml')}
    summary = dict(status='FAILED', data='FICTIONAL_TEST_ONLY', memory=snapshot(), origin=ORIGIN,
                   head=subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
                   uncommitted=subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT, capture_output=True,
                                              text=True).stdout.splitlines())
    with (out / 'server.log').open('w', encoding='utf-8') as log:
        server = subprocess.Popen([sys.executable, 'scripts/phase5/serve_s2.py', '--runtime', str(runtime)],
                                  cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT)
        try:
            wait_for_server(server)
            with (out / 'playwright.log').open('w', encoding='utf-8') as output:
                summary['playwright_exit'] = subprocess.run(
                    ['cmd', '/c', 'npx', 'playwright', 'test', 'e2e/p7s3-ticket.spec.ts', '--reporter=list,junit'],
                    cwd=ROOT / 'frontend', env=environment, stdout=output, stderr=subprocess.STDOUT).returncode
        finally:
            # The model workers and the project's Ollama are children of this server.
            subprocess.run(['taskkill', '/PID', str(server.pid), '/T', '/F'], capture_output=True)
            server.wait(30)
    browser = json.loads((out / 'browser.json').read_text(encoding='utf-8'))
    created = [r[0] for r in rows(database, 'SELECT ticket_id FROM tickets') if r[0] not in before]
    governance = next((out / 'private').rglob('governance.sqlite3'))
    summary |= dict(
        tickets_created=created, tickets_expected=browser['tickets'],
        receipts=rows(database, 'SELECT count(*) FROM creation_receipts')[0][0],
        maintenance_audit=[list(r) for r in rows(
            governance, "SELECT operation,status,count(*) FROM audit WHERE operation IN ('maintenance','unknown') "
                        'GROUP BY operation,status')])
    if summary['playwright_exit'] == 0 and len(created) == 2 and sorted(created) == sorted(browser['tickets']):
        summary['status'] = 'PASS'
    (out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(summary['status'], out)
    return summary['status'] != 'PASS'


if __name__ == '__main__':
    sys.exit(main())
