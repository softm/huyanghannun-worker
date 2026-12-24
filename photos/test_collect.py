import json, unittest
from collect import Page, signature, OUT, IMAGE

class Photos(unittest.TestCase):
    def test_filter(self):
        url='https://image.foresttrip.go.kr/frip/example.jpg'
        doc=Page(f'<title>자연휴양림</title><img class="item_img" src="{url}" alt="숲속의 집 내부"><img src="{url}" alt="로고"><img class="img" src="{url}" alt="예약안내"><img class="img" src="https://example.com/photo.jpg">')
        self.assertEqual(doc.images,[[url,'숲속의 집 내부',0]])
        self.assertFalse(signature(b'<html>'))
        self.assertTrue(signature(b'\xff\xd8\xff\x00'))
    def test_snapshot(self):
        data=json.loads(OUT.read_text())
        self.assertEqual(data['schema'],1)
        self.assertGreaterEqual(len(data['items']),100)
        for key,(name,code,photos,checked) in data['items'].items():
            self.assertRegex(code,r'^(ID\d{8}|\d{4})$')
            self.assertTrue(name and checked and 1<=len(photos)<=10)
            self.assertEqual(len(photos),len(set(t[0] for t in photos)))
            for u,label,gallery in photos:
                self.assertTrue(IMAGE.fullmatch(u) and label and gallery in (0,1))
