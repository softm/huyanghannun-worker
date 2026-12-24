"""Compact read-only projection of the published room snapshot."""
import json
from pathlib import Path

def build(path):
    index=json.loads((path/'index.json').read_text())
    sites={}
    for code in sorted({v[1] for v in index['items'].values()}):
        data=json.loads((path/(code+'.json')).read_text())
        if data['code']!=code:raise ValueError('site mismatch')
        rows=[]
        for gid,r in data['rooms'].items():
            d=r.get('detail') or {}
            cap=d.get('capacity')
            if not cap or len(cap)!=2 or not 0<cap[0]<=cap[1]:continue
            fees=d.get('fees') or [None]*4
            if len(fees)!=4:raise ValueError('rate dimensions')
            photos=d.get('photos') or []
            cover=next((path for path,label in photos if label=='내부'),None)
            cover=cover or (photos[0][0] if photos else r.get('thumb'))
            rows.append([gid,r['kind'],r['name'],*cap,fees,d.get('checked'),cover])
        if rows:sites[code]=rows
    if not sites:raise ValueError('empty index')
    return dict(schema=1,dataset=index['dataset'],sites=sites)

if __name__=='__main__':
    path=Path(__file__).resolve().parents[1]/'data/rooms'
    (path/'search.json').write_text(json.dumps(build(path),ensure_ascii=False,separators=(',',':'))+'\n')
