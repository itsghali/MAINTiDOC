"""Launch the isolated authenticated UI from a private runtime config file."""
import argparse,json,os,logging
from pathlib import Path
from urllib.parse import urlsplit
import uvicorn

def https_application():
    """The application behind the local TLS proxy: the public scheme comes from the configuration."""
    from maintidoc.security.web import from_environment
    application=from_environment()
    async def served(scope,receive,send):
        await application(scope|{'scheme':'https'} if scope['type']=='http' else scope,receive,send)
    return served

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args();config=json.loads(args.runtime.read_text(encoding='utf-8'))
    logger=logging.getLogger('maintidoc.security.oidc');logger.setLevel(logging.INFO);logger.addHandler(logging.StreamHandler())
    runtime_logger=logging.getLogger('maintidoc.runtime.residency');runtime_logger.setLevel(logging.INFO);runtime_logger.addHandler(logging.StreamHandler())
    os.environ.update(config)
    os.environ.setdefault('MAINTIDOC_STARTUP_PREWARM', '1')
    origin=urlsplit(config['MAINTIDOC_WEB_ORIGIN'])
    if origin.hostname not in {'127.0.0.1','localhost'}:raise ValueError('Local launch only')
    # Behind the local TLS proxy the public origin is https and this HTTP port stays on loopback. Every local
    # process can reach that port, so X-Forwarded-* is never read: a forged address would get its own login quota.
    proxied=origin.scheme=='https'
    port=int(config['MAINTIDOC_WEB_BIND_PORT']) if proxied else origin.port
    uvicorn.run(https_application if proxied else 'maintidoc.security.web:from_environment',factory=True,
                host='127.0.0.1',port=port,access_log=False,log_level='warning',proxy_headers=False)

if __name__=='__main__':main()
