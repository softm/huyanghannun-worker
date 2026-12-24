"""Update a separate photo index. No image binaries, credentials or HTML are published."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
import gzip, hashlib, json, re, urllib.request, sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
OUT = DATA / 'forest-photos.json'
IMAGE = re.compile(r'https://image\.foresttrip\.go\.kr/(frip|bb|scene)/[A-Za-z0-9_/-]+\.(?:jpe?g|png|webp)', re.I)
BASE = 'https://www.foresttrip.go.kr'
GALLERY = '/pot/rm/ri/selectFrestGrListView.do?hmpgId={}&menuId=002005&bbrssMsterId=BBRSSMSTER_00000052'
ROOM = re.compile(r'내부|거실|침실|객실|실내')
LODGE = re.compile(r'숲속의\s*집|숙소|숙박동|휴양관|연립동|산막|캐빈')
SKIP = re.compile(r'안내도|포스터|공지|템플릿|행사|객실가는|고슴도치|예약안내|약도')

class Page(HTMLParser):
    def __init__(self, text, gallery=False):
        super().__init__()
        self.gallery, self.title, self.in_title = gallery, '', False
        self.links, self.images = set(), []
        self.feed(text)

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title':
            self.in_title = True
        if tag == 'a':
            self.links.add(a.get('href'))
        url = a.get('src') or ''
        m = IMAGE.fullmatch(url)
        if tag != 'img' or not m:
            return
        label = ' '.join((a.get('alt') or '').split())[:90]
        if SKIP.search(label):
            return
        if m[1] == 'frip':
            if self.gallery or a.get('class') not in ('img','item_img'):
                return
            if not (ROOM.search(label) or LODGE.search(label) or '배치도' in label):
                label = '휴양림 대표 사진'
        elif not (self.gallery or a.get('class') == 'autosize'):
            return
        if label:
            self.images.append([url,label,int(self.gallery)])

def normalized(s):
    return re.sub(r'국립|자연|휴양림|\s', '', s.split('(')[0])

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def read_url(url, image=False):
    headers = {'User-Agent':'HuyanghannunPublicDataCollector/1.0'}
    if image:
        headers['Range'] = 'bytes=0-1023'
    with urllib.request.build_opener(NoRedirect()).open(
            urllib.request.Request(url,headers=headers),timeout=12) as response:
        if response.url != url:
            raise ValueError('redirect')
        return response.read(1024 if image else 2_000_000)

def signature(b):
    return b.startswith((b'\xff\xd8\xff',b'\x89PNG\r\n\x1a\n')) or (b.startswith(b'RIFF') and b[8:12]==b'WEBP')

def collect(code, cache=None):
    def page(gallery=False):
        path = GALLERY.format(code) if gallery else '/indvz/main.do?hmpgId='+code
        if cache:
            return Page((cache/('galleries' if gallery else 'pages')/code).read_text(),gallery)
        for base in (BASE, 'https://foresttrip.go.kr'):
            try:
                return Page(read_url(base+path).decode('utf8'),gallery)
            except (OSError,ValueError):
                pass
        raise ValueError('unavailable')
    try:
        main = page()
    except (OSError,ValueError):
        return '', []
    images = main.images[:]
    if GALLERY.format(code) in main.links:
        try:
            g = page(True)
            if normalized(main.title) and normalized(main.title) in normalized(g.title):
                images += [p for p in g.images if ROOM.search(p[1]) or LODGE.search(p[1])]
        except (OSError,ValueError):
            pass
    photos = {}
    for url,label,flag in sorted(images,key=lambda p:0 if ROOM.search(p[1]) else 1 if LODGE.search(p[1]) else 2)[:12]:
        if url in photos:
            continue
        try:
            data = (cache/'photos'/hashlib.sha256(url.encode()).hexdigest()).read_bytes() if cache else read_url(url,True)
            if signature(data):
                photos[url]=[url,label,flag]
        except (OSError,ValueError):
            continue
        if len(photos)>=8:
            break
    return main.title,list(photos.values())

def forest_targets():
    meta=json.loads((DATA/'manifest.json').read_text())
    raw=(DATA/meta['files']['forests']['path']).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=meta['dataVersion']:
        raise ValueError('dataset hash')
    rows=json.loads(gzip.decompress(raw))
    mapping=json.loads((ROOT/'photos/crosswalk.json').read_text())
    targets={}
    for r in rows:
        key=r['forestId']
        code=mapping.get(key)
        if key.startswith('national:'):
            code=key.split(':')[1].zfill(4)
        match=re.match(r'https?://(?:www\.)?foresttrip\.go\.kr/[^#]*[?&]hmpgId=(ID\d+|\d{4})(?:&|$)',r.get('officialUrl') or '')
        if match:
            code=match[1]
        if code and re.fullmatch(r'ID\d{8}|\d{4}',code):
            targets.setdefault(code,[]).append(r)
    return meta,targets

def run(cache=None):
    meta,targets=forest_targets()
    old=json.loads(OUT.read_text())['items'] if OUT.exists() else {}
    items={}
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    checked=0
    with ThreadPoolExecutor(4) as pool:
        for code,(title,found) in zip(targets,pool.map(lambda c:collect(c,cache),targets)):
            for r in targets[code]:
                key,name=r['forestId'],r['name']
                previous=old.get(key,[])
                if previous[:2]!=[name,code]:
                    previous=[]
                if not found or not normalized(name) or normalized(name) not in normalized(title):
                    if previous:
                        items[key]=previous
                    continue
                checked+=1
                combined={p[0]:p for p in found}
                if previous:
                    for p in previous[2]:
                        combined.setdefault(p[0],p)
                items[key]=[name,code,list(combined.values())[:10],now]
    if not checked or len(items)<len(old)*.95:
        raise ValueError('insufficient verified coverage, keeping published snapshot')
    snapshot=dict(schema=1,dataset=meta['dataVersion'],collectedAt=now,verifiedRows=checked,items=items)
    OUT.write_text(json.dumps(snapshot,ensure_ascii=False,separators=(',',':'))+'\n')
    print('checked',checked,'mapped',len(items),'sites',len({r[1] for r in items.values()}),'images',len({p[0] for r in items.values() for p in r[2]}))

if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else None)
