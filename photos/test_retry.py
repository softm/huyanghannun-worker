import unittest
from unittest.mock import patch
from retry import directory, matches, recover_room, ROOMS

class Retry(unittest.TestCase):
    def test_directory(self):
        html="{ name: '방장산', position: '0', url: 'https://www.foresttrip.go.kr/0181' }"
        self.assertEqual(directory(html),{'방장산':{'0181'}})
        row={'name':'국립방장산자연휴양림','address':'장성군 서삼면 추암로 716'}
        self.assertFalse(matches(row,'<title>방장산</title>방장로 353'))
        self.assertTrue(matches(row,'<title>방장산</title>추암로 716'))
    @patch('retry.read_url',return_value=bytes.fromhex('ffd8ff'))
    def test_exact_room(self,fetch):
        self.assertTrue(all(len(k[1:11])==10 and k[1:11].startswith('ID') for k in ROOMS))
        row={'name':'381호','detail':{'fees':[1,2,3,4]}}
        html='<h2 class="head_title">381호</h2><img class="autosize" src="https://image.foresttrip.go.kr/ino/goods/one.jpg" alt="내부">'
        self.assertFalse(recover_room(row,'382호',html))
        self.assertFalse(recover_room(row,'381호',html.replace('goods','instt')))
        self.assertFalse(recover_room(row,'381호',html.replace('내부','전체배치도')))
        self.assertTrue(recover_room(row,'381호',html))
        self.assertEqual(row['detail']['fees'],[1,2,3,4])
        self.assertFalse(recover_room(row,'381호',html))
        fetch.assert_called_once()
