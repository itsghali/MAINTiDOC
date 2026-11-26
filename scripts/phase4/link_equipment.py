"""Explicit owner-requested catalogue registration from authorized original PDFs."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts/phase1')]


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--database',type=Path)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists():raise FileExistsError('Existing report must be preserved')
    import assistant_service as app
    from maintidoc.assistant.corpus import open_sources
    from maintidoc.maintenance.catalogue import DEMO_ENTRIES,register_catalogue
    from maintidoc.maintenance.workflow import configured_bridge
    sources,_=open_sources(app)
    originals={s['document']['sha256']:s['index'].ingestion.source(app.SUBJECT,s['job']['generation_id']) for s in sources}
    database=args.database.resolve() if args.database else configured_bridge(app).database
    report=register_catalogue(database,app.SUBJECT,DEMO_ENTRIES,originals)
    report.update(recorded_at=datetime.now(timezone.utc).isoformat(),data='DEMO_FICTIONAL',entries=DEMO_ENTRIES,
                  database=str(database),source='Authorized original PDFs verified by hash and cited page; IDs local except illustrative SAN example')
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Catalogue registration verified:',len(report['added']),'added,',len(report['unchanged']),'unchanged.')


if __name__=='__main__':main()
