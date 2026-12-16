import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import prima  # noqa: E402


class PrimaTest(unittest.TestCase):
    def test_upload_csv_columns(self):
        source = {'core|keyed|A': {'src': '1', 'en': 'Line one\nline two', 'en_from': 'source',
                                   'kind': 'keyed', 'context': 'Alerts'}}
        out = io.StringIO()
        prima.write_upload(source, out)
        rows = list(csv.reader(io.StringIO(out.getvalue())))
        self.assertEqual(rows[0], ['key', 'context', 'source', 'forms'])
        self.assertEqual(rows[1], ['core|keyed|A', 'Alerts', 'Line one\nline two', ''])

    def test_batch_semicolon_and_quote(self):
        data = ('key;uk;Відмінки\r\n'
                "core|keyed|a;'-- ніщо;\r\n"
                'core|keyed|b;"рядок\nдругий";\r\n'
                'core|def|ThingDef|Beer.label;пиво;"с: пиво; пива; пиву; пиво; пивом; пиві"\r\n')
        lines = list(prima.portion(io.StringIO(data)))
        self.assertEqual(lines, [
            'core|keyed|a\t-- ніщо',
            'core|keyed|b\tрядок\\nдругий',
            'core|def|ThingDef|Beer.label\tпиво',
            'core|def|ThingDef|Beer.label=forms\tс: пиво; пива; пиву; пиво; пивом; пиві',
        ])

    def test_batch_needs_columns(self):
        with self.assertRaises(SystemExit):
            list(prima.portion(io.StringIO('a,b\n1,2\n')))


if __name__ == '__main__':
    unittest.main()
