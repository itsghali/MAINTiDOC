"""Trusted-code application destinations. Not an OS/native-code boundary."""
import os,sys
from urllib.parse import urlsplit
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler

PORTS=frozenset({18507,11435,16390,19190,15490,6337,59001,*range(16347,16355),*range(19101,19172,10)})
POSTGRES_PORTS=frozenset({15490,55431,*range(15441,15449)})
HOSTS=frozenset({'127.0.0.1','::1'})
PROFILES=frozenset({'local-v1','offline-v1','production-v1'})


def profile():
    value=os.getenv('MAINTIDOC_NETWORK_PROFILE','').strip() or 'local-v1'
    if value not in PROFILES:raise PermissionError('OUTBOUND_DENIED')
    return value


def _port_set(base,env_name):
    extra=os.getenv(env_name,'').strip()
    if not extra:return base
    try:return base|frozenset(int(p.strip()) for p in extra.split(',') if p.strip())
    except ValueError:raise PermissionError('OUTBOUND_DENIED') from None


def _host_set(base,env_name):
    extra=os.getenv(env_name,'').strip()
    if not extra:return base
    return base|frozenset(h.strip().lower() for h in extra.split(',') if h.strip())


def _allowed_origins():
    raw=os.getenv('MAINTIDOC_ALLOWED_ORIGINS','').strip()
    if not raw:return frozenset()
    origins=set()
    for item in raw.split(','):
        entry=item.strip()
        if not entry:continue
        p=urlsplit(entry)
        if p.scheme!='https' or not p.hostname or p.username or p.password or p.path not in ('','/') or p.query or p.fragment:
            raise PermissionError('OUTBOUND_DENIED')
        origins.add((p.scheme,p.hostname.lower(),p.port or 443))
    return frozenset(origins)


def enabled():
    profile()
    return True


def destination(host,port):
    mode=profile()
    if mode=='offline-v1':raise PermissionError('OUTBOUND_DENIED')
    if mode=='production-v1':raise PermissionError('OUTBOUND_DENIED')
    if host not in HOSTS or port not in _port_set(PORTS,'MAINTIDOC_ALLOWED_PORTS'):
        raise PermissionError('OUTBOUND_DENIED')


def url(value):
    mode=profile()
    try:
        parsed=urlsplit(value)
        if parsed.scheme not in {'http','https'} or parsed.username or parsed.password or parsed.fragment:
            raise ValueError()
        port=parsed.port or (443 if parsed.scheme=='https' else 80)
        if mode=='production-v1':
            if parsed.scheme!='https' or not parsed.hostname:raise ValueError()
            if (parsed.scheme,parsed.hostname.lower(),port) not in _allowed_origins():
                raise ValueError()
            return
        destination(parsed.hostname,port)
    except (ValueError,TypeError):raise PermissionError('OUTBOUND_DENIED') from None


def postgres(dsn):
    mode=profile()
    if mode=='offline-v1':raise PermissionError('OUTBOUND_DENIED')
    from psycopg.conninfo import conninfo_to_dict
    values=conninfo_to_dict(dsn)
    try:
        host=values['host'];port=int(values['port'])
        if (values.get('hostaddr',host)!=host or any(k in values for k in ('service','servicefile'))
                or any(x in values.get('dbname','') for x in ('=',':','/'))):raise ValueError()
        if mode=='production-v1':
            if values.get('sslmode')!='verify-full':raise ValueError()
            allowed_hosts=_host_set(frozenset(),'MAINTIDOC_ALLOWED_POSTGRES_HOSTS')
            allowed_ports=_port_set(frozenset(),'MAINTIDOC_ALLOWED_POSTGRES_PORTS')
            if host.lower() not in allowed_hosts or port not in allowed_ports:raise ValueError()
            return
        if host not in HOSTS or port not in _port_set(POSTGRES_PORTS,'MAINTIDOC_ALLOWED_POSTGRES_PORTS'):
            raise ValueError()
    except (KeyError,ValueError,TypeError):raise PermissionError('OUTBOUND_DENIED') from None

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise PermissionError('OUTBOUND_DENIED')

def opener():return build_opener(ProxyHandler({}),NoRedirect())

def pool(**kwargs):
    from urllib3 import PoolManager
    class RestrictedPool(PoolManager):
        def urlopen(self,method,target,**options):
            url(target);options.update(redirect=False,retries=False)
            return super().urlopen(method,target,**options)
    return RestrictedPool(**kwargs)

def helper_offline():
    """Extra guard against accidental Python socket I/O in trusted helpers."""
    if not enabled():return
    def audit(event,args):
        if event in {'socket.connect','socket.getaddrinfo','socket.sendto'}:
            raise PermissionError('OUTBOUND_DENIED')
    sys.addaudithook(audit)
