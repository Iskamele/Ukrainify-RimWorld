import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import merge  # noqa: E402
import rw  # noqa: E402

SOURCE = {
    'core|keyed|A': {'src': '11111111', 'en': 'A', 'en_from': 'source', 'kind': 'keyed', 'context': 'X'},
    'core|def|ThingDef|Beer.label': {'src': '22222222', 'en': 'beer', 'en_from': 'source',
                                     'kind': 'label', 'context': 'ThingDef'},
}


class MergeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.source_dir, self.texts_dir = root / 'source', root / 'texts'
        rw.write_tsv(self.source_dir / 'core.tsv', SOURCE, ['src', 'en', 'en_from', 'kind', 'context'])

    def tearDown(self):
        self.tmp.cleanup()

    def texts(self):
        return rw.read_tsv(self.texts_dir / 'core.tsv')

    def test_merge_stamps_src(self):
        errors = merge.merge_batch(['core|keyed|A\tА'], 'ai', self.source_dir, self.texts_dir)
        self.assertEqual(errors, [])
        self.assertEqual(self.texts()['core|keyed|A'], {'src': '11111111', 'status': 'ai', 'uk': 'А'})

    def test_merge_forms_row(self):
        merge.merge_batch(['core|def|ThingDef|Beer.label=forms\tс: пиво; пива; пиву; пиво; пивом; пиві'],
                          'approved', self.source_dir, self.texts_dir)
        self.assertEqual(self.texts()['core|def|ThingDef|Beer.label=forms']['src'], '22222222')

    def test_merge_keeps_approved(self):
        merge.merge_batch(['core|keyed|A\tДобре'], 'approved', self.source_dir, self.texts_dir)
        merge.merge_batch(['core|keyed|A\tГірше'], 'ai', self.source_dir, self.texts_dir)
        self.assertEqual(self.texts()['core|keyed|A']['uk'], 'Добре')
        merge.merge_batch(['core|keyed|A\tКраще'], 'approved', self.source_dir, self.texts_dir)
        self.assertEqual(self.texts()['core|keyed|A']['uk'], 'Краще')

    def test_merge_unknown_key_rejected(self):
        errors = merge.merge_batch(['core|keyed|A\tА', 'core|keyed|Nope\tН'], 'ai',
                                   self.source_dir, self.texts_dir)
        self.assertEqual(len(errors), 1)
        self.assertFalse((self.texts_dir / 'core.tsv').exists())

    def test_batch_src_wins_over_current(self):
        merge.merge_batch(['core|keyed|A\tА\toldsrc00'], 'approved', self.source_dir, self.texts_dir)
        self.assertEqual(self.texts()['core|keyed|A']['src'], 'oldsrc00')

    def test_comments_and_escapes(self):
        merge.merge_batch(['# note', '', 'core|keyed|A\tрядок\\nдругий'], 'ai', self.source_dir, self.texts_dir)
        self.assertEqual(self.texts()['core|keyed|A']['uk'], 'рядок\nдругий')


if __name__ == '__main__':
    unittest.main()
