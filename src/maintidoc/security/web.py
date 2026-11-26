"""Explicit authenticated UI factory. No local-owner fallback or implicit login."""
import importlib
from pathlib import Path
import sys
import os,json
from contextlib import asynccontextmanager
import anyio

from .api import create_app
from .documents import Documentary,Photos
from .identity import Settings
from .oidc import OIDCSettings,WebSessions
from .governance import Governance,Policy


def from_environment():
    if os.getenv('MAINTIDOC_NETWORK_PROFILE','local-v1')!='local-v1':raise ValueError('Invalid local network profile')
    os.environ['MAINTIDOC_NETWORK_PROFILE']='local-v1'
    if os.getenv('MAINTIDOC_OBSERVABILITY_MODE','off') not in {'off','local'}:raise ValueError('Remote export outside local network profile')
    settings=Settings.from_environment();config=OIDCSettings.from_environment()
    sessions=WebSessions(settings,config)
    sessions.provider.refresh_keys()
    root=Path(__file__).resolve().parents[3]
    scripts=str(root/'scripts/phase1')
    if scripts not in sys.path:sys.path.insert(0,scripts)
    base=importlib.import_module('assistant_service')
    policy_path=os.getenv('MAINTIDOC_GOVERNANCE_POLICY')
    policy=Policy.model_validate(json.loads(Path(policy_path).read_text(encoding='utf-8'))) if policy_path else Policy()
    governance=Governance(config.database.parent/'governance-v3',config.encryption_key,policy)
    photos=Photos(governance.root,config.encryption_key,retention=policy.retention_seconds)
    from .jobs import Jobs
    documentary=Documentary(base,governance.root,photos,governance)
    jobs=Jobs(governance,documentary)
    def purge():governance.purge();photos.purge_expired();sessions.purge_expired()
    @asynccontextmanager
    async def lifespan(app):
        await anyio.to_thread.run_sync(purge)
        async def periodic():
            while True:
                await anyio.sleep(60)
                try:await anyio.to_thread.run_sync(purge)
                except Exception:pass  # Expiry checks remain fail-closed at reads.
        async with anyio.create_task_group() as group:
            group.start_soon(periodic)
            try:yield
            finally:
                await anyio.to_thread.run_sync(jobs.close)
                group.cancel_scope.cancel()
    app=create_app(settings,sessions=sessions,documentary=documentary,governance=governance,jobs=jobs)
    app.router.lifespan_context=lifespan
    return app
