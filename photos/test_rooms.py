import unittest,json,re
from rooms import listing,detail,OUT

class Rooms(unittest.TestCase):
    def test_identity(self):
        self.assertFalse(listing('<title>다른 산</title>','0101','유명산'))
        self.assertIsNone(detail('<h2 class="head_title">가</h2>기준인원 : 4 최대인원 : 5','나'))

    def test_fees(self):
        text='<h2 class="head_title">가</h2> 기준인원 : 4 최대인원 : 5 비수기 평일요금 10,000원 주말요금 20,000원 성수기 평일요금 30,000원 주말요금 40,000원'
        self.assertEqual(detail(text,'가')['fees'],[10000,20000,30000,40000])
        self.assertIsNone(detail(text[:-1],'가')['fees'])

    def test_index(self):
        index=json.loads((OUT/'index.json').read_text())
        self.assertTrue(index['items'])
        for name,code in index['items'].values():
            self.assertRegex(code,r'^(ID\d{8}|\d{4})$')
            site=json.loads((OUT/(code+'.json')).read_text())
            self.assertEqual(code,site['code'])
            self.assertTrue(site['rooms'])
            for gid,r in site['rooms'].items():
                self.assertRegex(gid,r'^G[A-Z0-9]+$')
                self.assertTrue(r['name'])
                if r.get('detail',{}).get('fees'):self.assertEqual(len(r['detail']['fees']),4)

    def test_search_index(self):
        from search_index import build
        data=build(OUT)
        for code,rows in data['sites'].items():
            self.assertEqual(len(rows),len({r[0] for r in rows}))
            for row in rows:
                self.assertLessEqual(row[3],row[4])
                self.assertEqual(4,len(row[5]))
                if row[7]:self.assertRegex(row[7],r"^(goods|null)/[\w/-]+\.(?i:jpe?g|png|webp)$")
