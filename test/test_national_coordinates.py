import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import shutil
import subprocess

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod);return mod
directions=load('directions','collectors/national-directions.py')
shp=load('shp','scripts/convert-official-shp.py')
class Coordinates(unittest.TestCase):
    def test_observed_directions_excerpt(self):
        data=json.loads(Path('data/national-coordinate-evidence.json').read_text())[0]
        r=directions.parse_page(data['evidenceExcerpt'],data['code'])
        self.assertEqual(r['evidenceSha256'],data['evidenceExcerptSha256'])
        self.assertEqual((r['latitude'],r['longitude']),(37.593195,127.49145051))
        with self.assertRaises(ValueError): directions.parse_page(data['evidenceExcerpt'].replace('position: mapCenter','position: other'),'101')
    def test_missing_crs_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'points.shp'
            for ext in ('.shp','.shx','.dbf'):p.with_suffix(ext).touch()
            with self.assertRaisesRegex(ValueError,r'\.prj'):shp.convert(p)
    @unittest.skipUnless(shutil.which('ogr2ogr'),'GDAL not installed')
    def test_projected_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);geo=p/'source.geojson';geo.write_text(json.dumps({'type':'FeatureCollection','features':[{'type':'Feature','geometry':{'type':'Point','coordinates':[127.49145051,37.593195]},'properties':{'NAME':'forest','ADDR':'road','PHONE':'123','CODE':'101'}}]}))
            target=p/'test.shp'
            subprocess.run(['ogr2ogr','-f','ESRI Shapefile','-t_srs','EPSG:5179',str(target),str(geo)],check=True)
            out=shp.records(shp.convert(target)['features'],{'name':'NAME','address':'ADDR','phone':'PHONE','code':'CODE'})
            self.assertAlmostEqual(out[0]['latitude'],37.593195,places=6);self.assertAlmostEqual(out[0]['longitude'],127.49145051,places=6)
