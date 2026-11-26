import logging
import json
import os
from pathlib import Path
import subprocess
import tempfile
from maintidoc.ingestion.model import IngestionError


def encode(config,ingestion,texts,images):
    with tempfile.TemporaryDirectory(prefix='maintidoc-s2-') as folder:
        folder=Path(folder);paths=[]
        for n,data in enumerate(images):
            path=folder/f'{n}.img';path.write_bytes(data);paths.append(str(path))
        request=folder/'request.json';out=folder/'result.json'
        request.write_text(json.dumps({'config':config,'texts':texts,'images':paths}),encoding='utf-8')
        env=dict(os.environ)
        env['PYTHONPATH']=os.pathsep.join([str(Path(__file__).resolve().parents[2]),ingestion.config.worker_pythonpath])
        try:
            proc=subprocess.run([ingestion.config.worker_python,'-m','maintidoc.indexing.worker',str(request),str(out)],
                                env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                                timeout=config['timeout_seconds'],check=False)
        except subprocess.TimeoutExpired:raise IngestionError('RESOURCE_LIMIT') from None
        if proc.returncode or not out.exists():raise IngestionError('ENCODING_FAILED')
        result=json.loads(out.read_text(encoding='utf-8'))
        if 'error' in result:
            logging.getLogger('maintidoc.indexing').warning('encoder_failed code=%s type=%s',result['error'],result.get('error_type','unknown'))
            raise IngestionError(result['error'])
        return result
