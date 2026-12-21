"""Convert a supplied official 15041973 shapefile to WGS84 point reference.
Requires GDAL ogr2ogr and the actual .prj; never guesses EPSG or DBF fields.
Usage: python scripts/convert-official-shp.py INPUT.shp OUTPUT.json
       --name FIELD --address FIELD --phone FIELD --code FIELD [--encoding CP949]
"""
import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path

def convert(shp, encoding=None):
    shp=Path(shp)
    for ext in ('.shp','.shx','.dbf','.prj'):
        if not shp.with_suffix(ext).is_file():
            raise ValueError(f'Missing required {ext}')
    if not shp.with_suffix('.prj').read_text(encoding='ascii').strip():
        raise ValueError('Missing CRS definition')
    with tempfile.TemporaryDirectory() as tmp:
        result=Path(tmp)/'converted.geojson'
        cmd=['ogr2ogr','-f','GeoJSON','-t_srs','EPSG:4326','-lco','RFC7946=YES']
        if encoding: cmd += ['-oo','ENCODING='+encoding]
        subprocess.run(cmd+[str(result),str(shp)],check=True)
        return json.loads(result.read_text())

def records(features, fields):
    out=[]
    for f in features:
        props=f['properties']; geom=f.get('geometry')
        if not geom or geom['type']!='Point': continue
        if any(k not in props for k in fields.values()): raise ValueError('Unknown DBF field')
        lon,lat=geom['coordinates'][:2]
        if not all(math.isfinite(x) for x in (lat,lon)) or not (33<=lat<=39 and 124<=lon<=132): continue
        row={k:str(props[v] if props[v] is not None else '').strip() for k,v in fields.items()}
        if not all(row.values()): continue
        out.append(dict(row, latitude=lat,longitude=lon,crs='EPSG:4326',source='data.go.kr/15041973'))
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('shp');p.add_argument('output')
    for k in ('name','address','phone','code'): p.add_argument('--'+k, required=True)
    p.add_argument('--encoding');a=p.parse_args()
    data=convert(a.shp,a.encoding)
    out=records(data['features'],{k:getattr(a,k) for k in ('name','address','phone','code')})
    Path(a.output).write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({'features':len(data['features']),'verifiedFieldRows':len(out),'sourcePrj':Path(a.shp).with_suffix('.prj').read_text(encoding='ascii'),'target':'EPSG:4326'}))
