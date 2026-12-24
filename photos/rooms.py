"""Public accommodation lists and detail cards. No reservation requests."""
import json,re,time,sys
from datetime import datetime,timezone
from html import unescape
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from collect import BASE, DATA, normalized, read_url, forest_targets

OUT=DATA/'rooms'
LIST=BASE+'/pot/rm/fa/selectFcltsArmpListView.do?hmpgId={}&menuId=002002001'
DETAIL=BASE+'/pot/rm/fa/selectFcltsArmpDtlView.do?insttId={}&goodsId={}'
IMAGE=r'https://image\.foresttrip\.go\.kr/ino/((?:goods|null)/[\w/-]+\.(?:jpe?g|png|webp))'
def clean(text):
    return ' '.join(unescape(re.sub('<[^>]*>',' ',text)).split())

def listing(html,code,name):
    title=re.search('<title>(.*?)</title>',html,re.S)
    if not title or not normalized(name) or normalized(name) not in normalized(clean(title[1])):
        return {}
    thumbs={g:src for g,src in re.findall(r'id="(G[A-Z0-9]+)"/>\s*\'\s*\+\s*\'<img class="thumbImgDtl" src="'+IMAGE,html,re.I)}
    rooms={}
    for gid,body in re.findall(r'<tr [^>]*id="tr_(G[A-Z0-9]+)"[^>]*>(.*?)</tr>',html,re.S):
        if 'insttId='+code+'&goodsId='+gid+"'" not in unescape(body):
            continue
        cells=[clean(t) for t in re.findall('<td[^>]*>(.*?)</td>',body,re.S)]
        if len(cells)<3 or not cells[1]:continue
        rooms[gid]=dict(kind=cells[0],name=cells[1],size=cells[2],thumb=thumbs.get(gid))
    return rooms

def detail(html,name):
    title=re.search('<h2 class="head_title">(.*?)</h2>',html,re.S)
    if not title or clean(title[1])!=name:return None
    text=clean(html)
    cap=re.search(r'기준인원\s*:\s*(\d+)\s*명?\s*최대인원\s*:\s*(\d+)',text)
    pair=r'\s*평일요금\s*([\d,]+)원\s*주말요금\s*([\d,]+)원'
    rates=re.search('비수기'+pair+r'\s*성수기'+pair,text)
    photos={}
    for path,alt in re.findall(r'<img class="autosize" src="'+IMAGE+r'" alt="([^"]*)"',html,re.I):
        photos[path]='내부' if '내부' in alt else '외부' if '외부' in alt else '사진'
    if not (photos or rates or cap):return None
    return dict(capacity=list(map(int,cap.groups())) if cap else None,
                fees=[int(v.replace(',','')) or None for v in rates.groups()] if rates else None,
                photos=list(photos.items())[:20],checked=datetime.now(timezone.utc).date().isoformat())

def run(cache=None):
    OUT.mkdir(exist_ok=True)
    meta,sites=forest_targets()
    def get(code,gid=None):
        try:
            if cache:return (cache/('details' if gid else 'rooms')/(gid or code)).read_text()
            time.sleep(.45)
            return read_url(DETAIL.format(code,gid) if gid else LIST.format(code)).decode()
        except (OSError,ValueError):return ''
    def collect(entry):
        code,aliases=entry
        html=get(code)
        rows={}
        for alias in aliases:
            name=alias['name']
            rows=listing(html,code,name)
            if rows:break
        if not rows:return
        path=OUT/(code+'.json')
        old=json.loads(path.read_text()) if path.exists() else {}
        previous=old.get('rooms',{}) if old.get('name')==name else {}
        if len(rows)<.8*len(previous):return
        for gid,row in rows.items():
            prior=previous.get(gid,{})
            d=detail(get(code,gid),row['name'])
            if not d and prior.get('name')==row['name']:d=prior.get('detail')
            if d:row['detail']=d
        result=dict(schema=1,code=code,name=name,rooms=rows,listed=datetime.now(timezone.utc).date().isoformat())
        path.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
        return len(rows)
    with ThreadPoolExecutor(3) as pool: counts=list(pool.map(collect,sites.items()))
    mapping={}
    for code,aliases in sites.items():
        path=OUT/(code+'.json')
        if not path.exists():continue
        record=json.loads(path.read_text())
        for a in aliases:
            if normalized(a['name'])==normalized(record['name']):
                mapping[a['forestId']]=[a['name'],code]
    (OUT/'index.json').write_text(json.dumps(dict(dataset=meta['dataVersion'],items=mapping),ensure_ascii=False)+'\n')
    print('Updated sites and rooms',sum(bool(n) for n in counts),sum(n or 0 for n in counts))
    if not any(counts):raise ValueError('No validated room lists')
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
