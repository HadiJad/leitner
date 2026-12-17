"""Best-effort country lookup for automatic UI language selection.

The application is often deployed on a small LAN server.  Country detection is
therefore deliberately optional and defensive: every failure is silent and the
normal Django language negotiation (cookie / Accept-Language / default) is used
instead.

Resolution order:

1. Country headers set by a CDN or reverse proxy (Cloudflare's ``CF-IPCountry``,
   ``X-Country-Code``, ...).  This needs no network access at all.
2. A cached lookup of the visitor's public IP with a free HTTPS service
   (``GEOIP_COUNTRY_URL``, ``{ip}`` placeholder).  Results are cached for
   ``GEOIP_CACHE_SECONDS``; failures are cached for a shorter time so a broken
   internet connection does not slow every request.
"""

import ipaddress
import json
import logging
import urllib.error
import urllib.request

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

CACHE_PREFIX = 'leitner:geoip:'
_COUNTRY_HEADERS = (
    'HTTP_CF_IPCOUNTRY',
    'HTTP_X_COUNTRY_CODE',
    'HTTP_X_GEOIP_COUNTRY_CODE',
    'HTTP_X_GEOIP_COUNTRY',
)


def _setting(name, default):
    return getattr(settings, name, default)


def _normalise_country(value):
    """Return a two-letter upper-case country code, or None."""
    if not value:
        return None
    code = str(value).strip().upper()
    if len(code) == 2 and code.isalpha():
        return code
    return None


def _parse_ip(value):
    """Parse one IP string, accepting bracketed IPv6 and ``ip:port``."""
    if not value:
        return None
    value = value.strip().strip('"').strip("'")
    if not value:
        return None
    if value.startswith('[') and ']' in value:
        value = value[1:value.index(']')]
    elif value.count(':') == 1 and '.' in value:
        # IPv4 with a port: 203.0.113.5:54321
        value = value.split(':', 1)[0]
    try:
        return ipaddress.ip_address(value)
    except ValueError:
        return None


def _candidate_ips(request):
    """Yield possible client IPs, most trustworthy first."""
    if _setting('GEOIP_TRUST_PROXY_HEADERS', True):
        for header in ('HTTP_CF_CONNECTING_IP', 'HTTP_X_REAL_IP',
                       'HTTP_X_FORWARDED_FOR'):
            raw = request.META.get(header, '')
            if not raw:
                continue
            for part in str(raw).split(','):
                parsed = _parse_ip(part)
                if parsed is not None:
                    yield parsed
    parsed = _parse_ip(request.META.get('REMOTE_ADDR', ''))
    if parsed is not None:
        yield parsed


def client_ip(request):
    """Return the visitor's public IP address, or None for LAN/local traffic."""
    for parsed in _candidate_ips(request):
        if parsed.is_global:
            return str(parsed)
    return None


def _request_header_country(request):
    for header in _COUNTRY_HEADERS:
        country = _normalise_country(request.META.get(header))
        if country:
            return country
    return None


def _fetch_country(ip):
    """Ask the configured endpoint for one IP.  Returns a code or None."""
    template = _setting('GEOIP_COUNTRY_URL', 'https://ipwho.is/{ip}')
    if not template or '{ip}' not in template:
        return None
    url = template.format(ip=ip)
    try:
        timeout = float(_setting('GEOIP_TIMEOUT', 2))
    except (TypeError, ValueError):
        timeout = 2
    timeout = max(0.5, min(10.0, timeout))

    request = urllib.request.Request(
        url,
        headers={
            'User-Agent': 'LeitnerBox/1.0 (+https://github.com/HadiJad/leitner)',
            'Accept': 'application/json, text/plain;q=0.9',
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read(65536)
    except (urllib.error.URLError, OSError, ValueError) as exc:
        logger.debug('GeoIP lookup failed for %s: %s', ip, exc)
        return None

    text = body.decode('utf-8', 'replace').strip()
    if not text:
        return None

    # Some services return a bare country code such as "IR".
    direct = _normalise_country(text)
    if direct:
        return direct

    try:
        payload = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(payload, dict):
        return None

    # ipwho.is uses country_code; other free services use similar names.
    for key in ('country_code', 'countryCode', 'country'):
        country = _normalise_country(payload.get(key))
        if country:
            return country
    return None


def country_for_ip(ip):
    """Return the ISO country code for ``ip`` (cached), or None."""
    if not ip or not _setting('AUTO_LANGUAGE_BY_IP', True):
        return None
    key = CACHE_PREFIX + str(ip)
    cached = cache.get(key)
    if cached is not None:
        return cached or None

    country = _fetch_country(str(ip))
    if country:
        try:
            ttl = int(_setting('GEOIP_CACHE_SECONDS', 7 * 24 * 3600))
        except (TypeError, ValueError):
            ttl = 7 * 24 * 3600
    else:
        try:
            ttl = int(_setting('GEOIP_FAILURE_CACHE_SECONDS', 3600))
        except (TypeError, ValueError):
            ttl = 3600
    cache.set(key, country or '', timeout=max(60, ttl))
    return country


def country_for_request(request):
    """Return the visitor's country code, or None when it cannot be known."""
    if not _setting('AUTO_LANGUAGE_BY_IP', True):
        return None

    header_country = _request_header_country(request)
    if header_country:
        return header_country

    ip = client_ip(request)
    if not ip:
        return None
    return country_for_ip(ip)
