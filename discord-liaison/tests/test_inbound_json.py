"""T3254: a .json attachment (UTF-8, no NUL, <= 1 MB) reaches the PO as po-ask --file, stored as <name>.json.txt."""
from liaison import cli
from liaison.watch import cap

from .test_inbound_csv import MB, CsvBase


class TestInboundJson(CsvBase):
    async def test_good_json_stored_as_txt_bad_ones_dropped(self):
        self.assertEqual([cap('a.json'), cap('b.JSON')], [MB, MB])
        self.fake.files = {'frases.json': '["año"]'.encode(), 'nul.json': b'[1]\0', 'latin.json': '["año"]'.encode('latin-1'),
                           'big.json': b'1' * (MB + 1)}
        app = cli.App(self.env, self.rest)
        await app.fetch_images([{'id': '77', 'attachments': [self.att(n) for n in self.fake.files]}])
        (path,) = app.images('77')
        self.assertTrue(path.endswith('77-0.json.txt'), path)
        with open(path, 'rb') as f:
            self.assertEqual(f.read(), self.fake.files['frases.json'])
