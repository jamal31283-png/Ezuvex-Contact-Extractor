from http.server import BaseHTTPRequestHandler
import json
import re
import ssl
import urllib.request
import urllib.parse
from html import unescape
from urllib.parse import urljoin, urlparse

EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+(?:\s*\[at\]\s*|\s*@\s*)[a-zA-Z0-9.-]+(?:\s*\[dot\]\s*|\s*\.\s*)[a-zA-Z]{2,}', re.I)

def json_response(handler, status, payload):
    body = json.dumps(payload, ensure_ascii=False).encode('utf-8')
    handler.send_response(status)
    handler.send_header('Content-Type', 'application/json; charset=utf-8')
    handler.send_header('Access-Control-Allow-Origin', '*')
    handler.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
    handler.send_header('Access-Control-Allow-Headers', 'Content-Type')
    handler.send_header('Content-Length', str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)

def normalize_url(raw):
    u = str(raw or '').strip()
    if not u:
        return ''
    if not re.match(r'^https?://', u, re.I):
        u = 'https://' + u
    try:
        p = urlparse(u)
        if not p.netloc:
            return ''
        return u
    except Exception:
        return ''

def host_of(u):
    try:
        h = urlparse(u).netloc.lower()
        return h[4:] if h.startswith('www.') else h
    except Exception:
        return ''

def uniq(items):
    out, seen = [], set()
    for item in items or []:
        s = str(item or '').strip()
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out

def decode_cf_email(hexstr):
    try:
        r = int(hexstr[:2], 16)
        return ''.join(chr(int(hexstr[i:i+2], 16) ^ r) for i in range(2, len(hexstr), 2))
    except Exception:
        return ''

def clean_email(e):
    s = unescape(str(e or ''))
    s = re.sub(r'\s*\[at\]\s*|\s*\(at\)\s*|\s+at\s+', '@', s, flags=re.I)
    s = re.sub(r'\s*\[dot\]\s*|\s*\(dot\)\s*|\s+dot\s+', '.', s, flags=re.I)
    s = re.sub(r'\s+', '', s)
    s = re.sub(r'^mailto:', '', s, flags=re.I)
    s = re.sub(r'\?.*$', '', s)
    return s.lower().strip('.,;:\'"<>[]{}()')

def extract_emails(text):
    raw = unescape(text or '')
    found = []
    found += [decode_cf_email(x) for x in re.findall(r'data-cfemail=["\']?([a-f0-9]{8,})["\']?', raw, re.I)]
    found += re.findall(r'mailto:([^"\'<>\s?]+)', raw, re.I)
    found += EMAIL_RE.findall(raw)
    emails = []
    for e in found:
        ce = clean_email(e)
        if re.match(r'^[^@\s]+@[^@\s]+\.[a-z]{2,}$', ce, re.I) and not re.search(r'\.(png|jpg|jpeg|gif|webp|svg|css|js)$', ce, re.I):
            emails.append(ce)
    return uniq(emails)

def extract_social(text):
    raw = unescape(text or '')
    urls = re.findall(r'https?://(?:www\.)?(?:facebook|instagram)\.com/[^\s"\'<>\\)]+', raw, re.I)
    fb, ig = [], []
    for u in urls:
        clean = re.sub(r'[?#].*$', '', u).rstrip('/')
        if 'facebook.com' in clean.lower() and not re.search(r'/(share|sharer|plugins|dialog|tr|events|login|help|privacy)', clean, re.I):
            fb.append(clean)
        if 'instagram.com' in clean.lower() and not re.search(r'/(p|reel|stories|explore|accounts)/', clean, re.I):
            ig.append(clean)
    for h in re.findall(r'instagram\.com/([a-zA-Z0-9._]{2,30})', raw):
        ig.append('https://instagram.com/' + h)
    for h in re.findall(r'facebook\.com/([a-zA-Z0-9._-]{2,60})', raw):
        fb.append('https://facebook.com/' + h)
    return {'facebook': uniq(fb)[:3], 'instagram': uniq(ig)[:3]}

def discover_links(html, base):
    links = []
    for href, label in re.findall(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html or '', re.I | re.S):
        href = unescape(href)
        label = re.sub(r'<[^>]+>', ' ', unescape(label or ''))
        abs_url = urljoin(base, href)
        if host_of(abs_url) != host_of(base):
            continue
        if re.search(r'contact|about|team|staff|company|support|connect|social|find-us|reach|location', href + ' ' + label, re.I):
            links.append(abs_url)
    return uniq(links)[:8]

def fetch_url(url, timeout=10):
    methods = [
        ('direct-python', url, False),
        ('jina-reader', 'https://r.jina.ai/' + url, False),
        ('allorigins', 'https://api.allorigins.win/get?url=' + urllib.parse.quote(url, safe=''), True),
        ('codetabs', 'https://api.codetabs.com/v1/proxy/?quest=' + urllib.parse.quote(url, safe=''), False),
    ]
    last_error = ''
    ctx = ssl.create_default_context()
    for name, target, is_json in methods:
        try:
            req = urllib.request.Request(
                target,
                headers={
                    'User-Agent': 'Mozilla/5.0 (compatible; EzuvexContactExtractor/1.0)',
                    'Accept': 'text/html,text/plain,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.9',
                }
            )
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                data = resp.read(2_500_000)
                charset = resp.headers.get_content_charset() or 'utf-8'
                text = data.decode(charset, errors='ignore')
                if is_json:
                    try:
                        obj = json.loads(text)
                        text = obj.get('contents') or obj.get('body') or text
                    except Exception:
                        pass
                if len(text) > 40:
                    return text, name
        except Exception as e:
            last_error = f'{name}: {e}'
    raise RuntimeError(last_error or 'fetch failed')

def scan_one(raw_url, deep_scan=True):
    url = normalize_url(raw_url)
    if not url:
        return {'sourceUrl': raw_url, 'ok': False, 'error': 'invalid url', 'emails': [], 'facebook': [], 'instagram': []}

    combined = ''
    methods = []
    error = ''
    ok = False

    try:
        home, method = fetch_url(url)
        combined += '\n<!-- ' + url + ' -->\n' + home
        methods.append(method)
        ok = True
        if deep_scan:
            for link in discover_links(home, url):
                try:
                    page, m = fetch_url(link, timeout=8)
                    combined += '\n<!-- ' + link + ' -->\n' + page
                    methods.append(m + ':deep')
                except Exception:
                    pass
    except Exception as e:
        error = str(e)

    emails = extract_emails(combined)
    social = extract_social(combined)
    found_any = bool(emails or social['facebook'] or social['instagram'])
    return {
        'sourceUrl': url,
        'ok': bool(ok or found_any),
        'emails': emails,
        'facebook': social['facebook'],
        'instagram': social['instagram'],
        'method': ' + '.join(uniq(methods)),
        'error': error
    }

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        json_response(self, 200, {'ok': True})

    def do_POST(self):
        try:
            length = int(self.headers.get('content-length', '0') or '0')
            raw = self.rfile.read(length).decode('utf-8', errors='ignore')
            body = json.loads(raw or '{}')
            urls = body.get('urls', [])
            if isinstance(urls, str):
                urls = re.split(r'\n+', urls)
            urls = [str(x).strip() for x in urls if str(x).strip()][:50]
            if not urls:
                return json_response(self, 400, {'ok': False, 'error': 'No URLs supplied'})
            deep_scan = body.get('deepScan', True) is not False
            results = [scan_one(u, deep_scan) for u in urls]
            return json_response(self, 200, {'ok': True, 'count': len(results), 'results': results})
        except Exception as e:
            return json_response(self, 500, {'ok': False, 'error': str(e)})
