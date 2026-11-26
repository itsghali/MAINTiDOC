"""Trusted-code application destinations. Not an OS/native-code boundary."""
import os,sys
from urllib.parse import urlsplit
from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler

PORTS=frozenset({18507,11435,16390,19190,15490})
HOSTS=frozenset({'127.0.0.1','::1'})

def enabled():
    value=os.getenv('MAINTIDOC_NETWORK_PROFILE','')
    if value not in {'','local-v1','offline-v1'}:raise PermissionError('OUTBOUND_DENIED')
    return bool(value)

def destination(host,port):
    if not enabled():return
    if os.getenv('MAINTIDOC_NETWORK_PROFILE')=='offline-v1' or host not in HOSTS or port not in PORTS:
        raise PermissionError('OUTBOUND_DENIED')

def url(value):
    if not enabled():return
    try:
        parsed=urlsplit(value)
        if parsed.scheme not in {'http','https'} or parsed.username or parsed.password or parsed.fragment:
            raise ValueError()
        destination(parsed.hostname,parsed.port or (443 if parsed.scheme=='https' else 80))
    except (ValueError,TypeError):raise PermissionError('OUTBOUND_DENIED') from None

def postgres(dsn):
    if not enabled():return
    from psycopg.conninfo import conninfo_to_dict
    values=conninfo_to_dict(dsn)
    try:
        host=values['host'];port=int(values['port'])
        if (values.get('hostaddr',host)!=host or any(k in values for k in ('service','servicefile'))
                or any(x in values.get('dbname','') for x in ('=',':','/'))):raise ValueError()
        destination(host,port)
        if port!=15490:raise ValueError()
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
