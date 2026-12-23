"""Website security policy; explicit hardened staging profile."""
import os
from urllib.parse import urlsplit

def hardened(): return os.getenv('HT_HARDENED') == '1'
def validate(named):
 if not hardened(): return
 if not named or os.getenv('HT_REQUIRE_MFA') != '1': raise SystemExit('Hardened mode requires named staff and MFA')
 u=urlsplit(os.getenv('HT_PUBLIC_ORIGIN',''))
 if u.scheme!='https' or not u.hostname or u.username or u.password or u.path or u.query or u.fragment: raise SystemExit('Set HT_PUBLIC_ORIGIN to an HTTPS origin without a path')
def origin_allowed(headers):
    origin = headers.get('Origin')
    expected = os.getenv('HT_PUBLIC_ORIGIN')

    if not expected:
        if hardened():
            return False
        expected = 'http://' + headers.get('Host', '')

    return (
        headers.get('Sec-Fetch-Site') != 'cross-site'
        and (
            origin == expected
            or (origin is None and not hardened())
        )
    )
def cookie(value): return value+'; Secure' if hardened() else value
