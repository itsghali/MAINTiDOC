"""P7-S4 restore drill on three small isolated store projects (created and removed here).

    python scripts/phase7/restore_drill.py --output data/phase7/s4/p07/drill-<name>

Source: the first pages of the authorized Honeywell manual. Vectors are SYNTHETIC unit vectors (no model runs, no
GPU): the drill checks stores, credentials, backup and restore, not search quality. Timings are single measurements.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

import psycopg
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'src'), str(ROOT / 'scripts/phase1'), str(ROOT / 'scripts/phase7')]
PDF = ROOT / 'data/benchmarks/maintenance/hon-ia-ppe-132074-digital-ui-manual-for-ffm-rev-a.pdf'
SOURCE, LOGICAL, VOLUMES = 5, 6, 7  # Ports allowed by security.outbound.
FLOOR = 10 * 1024 ** 3


def synthetic_encode(config, ingestion, texts, images):
    def vector(data, size):
        value = [0.0] * size
        value[int.from_bytes(hashlib.sha256(data).digest()[:4], 'big') % size] = 1.0
        return value
    return dict(text=[vector(t.encode(), 1024) for t in texts], visual=[vector(i, 512) for i in images],
                execution=dict(synthetic_vectors_for_drill=True))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--output', type=Path, required=True)
    out = parser.parse_args().output.resolve()
    if shutil.disk_usage(ROOT).free < FLOOR + 1024 ** 3:  # The drill itself writes well under 1 GB.
        raise SystemExit('Less than 11 GB free on the system disk')
    out.mkdir(parents=True)
    os.environ['MAINTIDOC_S4_RUN'] = 'p07drill' + time.strftime('%H%M%S')

    from s4_runtime import compose, environment, service, spec, start
    import store_backup
    from maintidoc.indexing import service as indexing
    from maintidoc.indexing.vectors import COLLECTIONS, VectorStore
    from maintidoc.ingestion import Request
    from maintidoc.ingestion.storage import Objects
    from maintidoc.recovery import Recovery
    indexing.encode = synthetic_encode
    report = dict(status='FAILED', data='FICTIONAL_TEST_ONLY; synthetic vectors', checks={}, seconds={})

    def done(name, value=True):
        report['checks'][name] = value
        print('PASS', name)

    def timed(name, call):
        begin = time.monotonic()
        value = call()
        report['seconds'][name] = round(time.monotonic() - begin, 1)
        return value

    def content(index, manifest):
        """Everything a reader can get back: payloads, vector hashes, page images, original PDF."""
        points = {kind: sorted((str(p.id), p.payload['vector_sha256'], p.payload['text'])
                               for p in index.read('reader', manifest['index_id'], kind)) for kind in COLLECTIONS}
        pages = [e for e in index.ingestion.report('reader', manifest['extraction_generation'])['elements']
                 if e['element_type'] == 'page']
        images = [hashlib.sha256(index.source('reader', manifest['index_id'], e['element_id'])).hexdigest() for e in pages]
        original = hashlib.sha256(index.ingestion.source('reader', manifest['extraction_generation'])).hexdigest()
        assert points['text'] and points['visual'] and images
        return points, images, original

    def rejected(call):
        try:
            call()
        except Exception as error:  # The three clients have no common error type.
            return type(error).__name__
        raise AssertionError('Old or missing credential accepted')

    try:
        with pymupdf.open(PDF) as whole, pymupdf.open() as small:
            small.insert_pdf(whole, to_page=2)
            document = small.tobytes()
        start(SOURCE)
        source = service(SOURCE)
        generation = source.ingestion.ingest('writer', Request('drill-honeywell', 'pages-1-3', 'honeywell_ffm_validation',
                                             ('honeywell_a',), 'Extract of the authorized local manual'), document)
        manifest = source.build('writer', generation['generation_id'])
        expected = content(source, manifest)
        report['counts'] = manifest['counts']

        # Item 3: credentials and least privilege on real stores.
        done('Qdrant refuses a client without key', rejected(lambda: VectorStore(source.vectors.url).client.get_collections()))
        project = spec(SOURCE)['project']
        uid = store_backup.output(*store_backup.in_volume(project + '_objects', "find /v -exec stat -c '%u' {} + | sort -u"))
        running = store_backup.output('exec', project + '-minio-1', 'id', '-u')
        assert running == '1000' and uid == '1000'
        done('MinIO process and files belong to uid 1000')

        # Logical path: metadata, objects and Qdrant snapshots.
        record = timed('logical_backup', lambda: Recovery(source).backup('writer', out / 'logical'))
        start(LOGICAL)
        target = service(LOGICAL)
        restored = timed('logical_restore', lambda: Recovery(target).restore(
            'writer', out / 'logical', record['manifest_sha256'], Recovery(source)))
        assert restored['activated'] == [manifest['index_id']] and content(target, manifest) == expected
        done('logical restore gives back the same content')

        # Volume path: cold archives into a new project.
        folder, sha = timed('volume_backup', lambda: store_backup.backup(project, out / 'volumes'))
        start(SOURCE)
        assert content(service(SOURCE, initialize=False), manifest) == expected
        done('source serves again after the cold backup')
        assert store_backup.status(project, out / 'volumes')['within_rpo']
        copy = spec(VOLUMES)['project']
        timed('volume_restore', lambda: store_backup.restore(folder, sha, copy))
        timed('volume_restore_start', lambda: start(VOLUMES))
        assert content(service(VOLUMES, initialize=False), manifest) == expected
        done('volume restore gives back the same content')
        try:
            store_backup.restore(folder, sha, copy)
        except SystemExit:
            done('restore never overwrites existing volumes')
        else:
            raise AssertionError('Existing volumes overwritten')

        # Rotation on the restored copy, in the order of SECURITY_OPS.md.
        ports = spec(VOLUMES)
        old = dict(x.split('=', 1) for x in (ROOT / '.env.s1').read_text().splitlines() if '=' in x)
        new = {name: secrets.token_urlsafe(32) for name in ('POSTGRES_PASSWORD', 'MINIO_ROOT_PASSWORD', 'QDRANT_API_KEY')}

        def dsn(values):
            return f"host=127.0.0.1 port={ports['pg_port']} dbname=maintidoc user=maintidoc password={values['POSTGRES_PASSWORD']}"
        with psycopg.connect(dsn(old), autocommit=True) as connection:
            connection.execute(psycopg.sql.SQL('ALTER USER maintidoc PASSWORD {}').format(
                psycopg.sql.Literal(new['POSTGRES_PASSWORD'])))
        # Process variables win over --env-file, so .env.s1 itself is not touched here.
        subprocess.run(compose(VOLUMES) + ['up', '-d', '--wait', '--pull', 'never'], cwd=ROOT, check=True,
                       env=environment(VOLUMES) | new, capture_output=True)

        def minio(values):
            return Objects(f"127.0.0.1:{ports['minio_port']}", old['MINIO_ROOT_USER'], values['MINIO_ROOT_PASSWORD'],
                           bucket='maintidoc-s4').client.list_buckets()

        def qdrant(values):
            return VectorStore(f"http://127.0.0.1:{ports['qdrant_port']}", api_key=values['QDRANT_API_KEY']).client.get_collections()

        def postgres(values):
            psycopg.connect(dsn(values)).close()
        for name, call in (('PostgreSQL', postgres), ('MinIO', minio), ('Qdrant', qdrant)):
            for attempt in range(30):  # MinIO and Qdrant have no health check in s4.yaml.
                try:
                    call(new)
                    break
                except Exception:
                    if attempt == 29:
                        raise
                    time.sleep(1)
            done(f'{name} rotation: new credential works, old one refused', rejected(lambda: call(old)))
        report['status'] = 'PASS'
    finally:
        for number in (SOURCE, LOGICAL, VOLUMES):
            subprocess.run(compose(number) + ['down', '-v'], cwd=ROOT, env=environment(number), capture_output=True)
        (out / 'drill.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print(report['status'], out / 'drill.json', report['seconds'])


if __name__ == '__main__':
    main()
