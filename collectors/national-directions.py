"""Collect WGS84 map markers from the public official directions pages.
Only extracted identity fields and evidence hashes are retained, not HTML/JS keys.
"""
import concurrent.futures
import hashlib
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

BASE = 'https://www.foresttrip.go.kr/pot/fi/dr/selectDrctnsDtlView.do'
def url_for(code):
    return f'{BASE}?hmpgId={int(code):04d}&menuId=002007'

def plain(value):
    return ' '.join(html.unescape(re.sub(r'<[^>]*>', ' ', value)).split())

def parse_page(source, code):
    title = re.search(r'<title[^>]*>(.*?)</title>', source, re.I | re.S)
    addr = re.search(r'class=["\']map_adress["\'][^>]*>\s*<div[^>]*>\s*<h4[^>]*>\s*주소\s*</h4>(.*?)</div>', source, re.I | re.S)
    marker = re.findall(r'mapCenter\s*=\s*new\s+kakao\.maps\.LatLng\(\s*["\']([+-]?\d+(?:\.\d+)?)["\']\s*,\s*["\']([+-]?\d+(?:\.\d+)?)["\']\s*\)', source)
    if not title or not addr or len(marker) != 1 or not re.search(r'position\s*:\s*mapCenter', source):
        raise ValueError('Missing unique official marker or identity')
    name = plain(title.group(1)).split(' - ')[0]
    if '국립' not in name:
        raise ValueError('Not a national forest page')
    address, sep, phone = plain(addr.group(1)).partition('/ 대표전화 ')
    if not sep or not re.fullmatch(r'\d{2,3}-\d{3,4}-\d{4}', phone):
        raise ValueError('Missing exact address/phone')
    lat, lon = map(float, marker[0])
    if not (33 <= lat <= 39 and 124 <= lon <= 132):
        raise ValueError('Marker out of Korea bounds')
    return dict(code=str(int(code)), name=name, address=address, phone=phone,
                latitude=lat, longitude=lon, crs='EPSG:4326', source=url_for(code),
                evidenceSha256=hashlib.sha256(source.encode()).hexdigest())

def fetch(row):
    code = row['기관코드']
    url = url_for(code)
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'HuyanghannunPublicDataCollector/1.0'})
        with urllib.request.urlopen(req, timeout=15) as resp:
            actual = urllib.parse.urlparse(resp.geturl())
            expected = urllib.parse.urlparse(url)
            if actual.scheme != 'https' or actual.hostname not in ('www.foresttrip.go.kr','foresttrip.go.kr') or actual.path != expected.path or urllib.parse.parse_qs(actual.query).get('hmpgId') != [f'{int(code):04d}']:
                raise ValueError('Unexpected redirect')
            raw = resp.read(2_000_001)
            if len(raw) > 2_000_000: raise ValueError('Page too large')
            record = parse_page(raw.decode('utf-8'), code)
        return {'code':code,'status':'ok','record':record}
    except Exception as exc:
        return {'code':code,'status':'unavailable','error':str(exc)[:240]}

if __name__ == '__main__':
    missing = json.loads(Path(sys.argv[1]).read_text())['missing']
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(fetch, missing))
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
    Path(sys.argv[2]).write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
