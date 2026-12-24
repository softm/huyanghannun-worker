"""Retry only unresolved public photo records. No reservations or fee updates."""
import gzip
import json
import re
from datetime import datetime, timezone
from html import unescape
from collect import BASE, DATA, OUT, Page, collect, forest_targets, normalized, read_url, signature
from rooms import DETAIL, detail
from search_index import build

FORESTS = {
    '412ee17fb4eac6f96f964949': ('국립방장산자연휴양림', '0181'),
    '7b0f6831d25c8d07640fcf71': ('서대산약용자연휴양림', 'ID04030005'),
    'de2706f29902f6702adc3f7c': ('진산자연휴양림', ''),
    'eae4f40ca29c7bc6a6377a31': ('용궐산자연휴양림', ''),
}
ROOMS = {
    'GID020300250100101001001000291':'숲속의집 381호',
    'GID020300340100101001001000056':'무궁화A',
    'GID020300350100301003003000094':'추래석문6(1층)',
    'GID020300900100201002001000255':'제암휴양관 208호',
    'GID020301050100201002001000023':'휴양관 305호',
}

def directory(html):
    sites = {}
    for name, code in re.findall(r"name:\s*'([^']+)'[^\n}]*?url:\s*'https?://(?:www\.)?foresttrip\.go\.kr/(?:indvz/main.do\?hmpgId=)?(ID\d{8}|\d{4})'",html):
        sites.setdefault(normalized(name),set()).add(code)
    return sites

def matches(row, html):
    road = ''.join(row['address'].split()[-2:])
    text = re.sub(r'\s','',unescape(re.sub('<[^>]*>', ' ', html)))
    return (normalized(row['name']) == normalized(Page(html).title)
            and bool(road) and bool(re.search(re.escape(road)+r'(?![\d-])',text)))

def recover_room(row, name, html):
    if row['name'] != name or row.get('thumb') or (row.get('detail') or {}).get('photos'):
        return False
    html=re.sub(r'<img\b[^>]*>',lambda m:'' if re.search('배치도|평면도|약도|안내도',m[0]) else m[0],html,flags=re.I)
    parsed = detail(html,name) or {}
    kept = []
    for path,label in parsed.get('photos',[]):
        if not re.fullmatch(r'goods/[\w/-]+\.(?:jpe?g|png|webp)',path,re.I):
            continue
        try:
            if signature(read_url('https://image.foresttrip.go.kr/ino/'+path,True)):
                kept.append([path,label])
        except (OSError,ValueError):
            continue
    if not kept:return False
    row['detail']={**(row.get('detail') or {}),'photos':kept}
    return True

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')

def run():
    meta,_=forest_targets()
    records=json.loads(gzip.decompress((DATA/meta['files']['forests']['path']).read_bytes()))
    rows={r['forestId']:r for r in records}
    photos=json.loads(OUT.read_text())
    rooms=DATA/'rooms'
    by_site=json.loads((rooms/'index.json').read_text())
    if not photos['dataset']==meta['dataVersion']==by_site['dataset']:
        raise ValueError('snapshot mismatch; wait for full collectors')
    try: sites=directory(read_url(BASE+'/main.do').decode())
    except (OSError,ValueError):sites={}
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    added=restored=0
    for suffix,(name,known) in FORESTS.items():
        key='standard:'+suffix
        row=rows.get(key)
        if not row or row['name']!=name or key in photos['items']:continue
        codes=sites.get(normalized(name),set())|({known} if known else set())
        if len(codes)!=1:
            print(name,'no unique official listing');continue
        code=next(iter(codes))
        try:
            html=read_url(BASE+'/indvz/main.do?hmpgId='+code).decode()
            if not matches(row,html):
                print(name,'name/address not verified');continue
            title,images=collect(code)
            images=[p for p in images if not re.search('배치도|평면도|약도',p[1])]
            if images and normalized(title)==normalized(name):
                photos['items'][key]=[name,code,images,stamp]
                added+=1
        except (OSError,ValueError):print(name,'source unavailable')
    if added:
        photos['collectedAt']=stamp
        save(OUT,photos)
    for gid,name in ROOMS.items():
        code=gid[1:11]
        path=rooms/(code+'.json')
        if not path.exists():continue
        site=json.loads(path.read_text())
        if site['code']!=code or [site['name'],code] not in by_site['items'].values():continue
        row=site['rooms'].get(gid)
        if not row or row['name']!=name or row.get('thumb') or (row.get('detail') or {}).get('photos'):continue
        for query in [DETAIL.format(code,gid),BASE+'/pot/rm/fa/selectFcltsArmpDtlView.do?goodsId='+gid+'&insttId='+code]:
            try:
                html=read_url(query).decode()
                if recover_room(row,name,html):
                    save(path,site)
                    restored+=1
                break
            except (OSError,ValueError):continue
    if restored:save(rooms/'search.json',build(rooms))
    print('Photo additions: facilities',added,'rooms',restored)

if __name__=='__main__':run()
