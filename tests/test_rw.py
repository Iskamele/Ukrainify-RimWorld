import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import rw  # noqa: E402


def make_settings(root: Path, game_folder: Path) -> Path:
    settings = root / 'settings.json'
    settings.write_text(json.dumps({
        'current_instance': 'Default',
        'instances': {'Default': {'game_folder': str(game_folder)}},
    }), encoding='utf-8')
    return settings


class GameDataDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_game_data_dir_app_layout(self):
        app = self.root / 'RimWorld' / 'RimWorld.app'
        (app / 'Data' / 'Core').mkdir(parents=True)
        settings = make_settings(self.root, app)
        self.assertEqual(rw.game_data_dir(settings), app / 'Data')

    def test_game_data_dir_root_layout(self):
        install = self.root / 'RimWorld'
        app = install / 'RimWorld.app'
        app.mkdir(parents=True)
        (install / 'Data' / 'Core').mkdir(parents=True)
        settings = make_settings(self.root, app)
        self.assertEqual(rw.game_data_dir(settings), install / 'Data')

    def test_game_data_dir_missing_raises(self):
        settings = make_settings(self.root, self.root / 'nowhere')
        with self.assertRaises(SystemExit):
            rw.game_data_dir(settings)


class SetsTest(unittest.TestCase):
    def test_sets_and_folders(self):
        self.assertEqual(rw.SETS['core'], 'ludeon.rimworld')
        self.assertEqual(rw.SETS['odyssey'], 'ludeon.rimworld.odyssey')
        self.assertEqual(set(rw.GAME_SETS), set(rw.DLC_FOLDER))
        self.assertEqual(list(rw.SETS)[:6], list(rw.GAME_SETS))  # the game first, then the mods
        self.assertTrue(all({'packageId', 'name', 'author', 'license', 'publish'} <= set(m) for m in rw.MODS.values()))
        self.assertEqual(rw.DLC_FOLDER['biotech'], 'Biotech')


class NeedsFormsTest(unittest.TestCase):
    def test_names_shown_alone_in_mods_need_none(self):
        mods = {'lamps': {'phraseDefs': ['Lamps.TreeDef']}}
        with mock.patch.object(rw, 'PHRASE_DEFS', rw.PHRASE_DEFS | rw.phrase_defs(mods)):
            self.assertFalse(rw.needs_forms('lamps|def|Lamps.TreeDef|A.nodes.3.label'))
        self.assertTrue(rw.needs_forms('lamps|def|Lamps.TreeDef|A.nodes.3.label'))

    def test_without_the_list_of_mods_there_is_only_the_game(self):
        self.assertEqual(rw.load_mods(Path('/nonexistent/mods.json')), {})

    def test_nouns_need_forms(self):
        for key in ('core|def|ThingDef|Beer.label', 'core|def|HediffDef|Flu.label', 'odyssey|def|GeneDef|X.label'):
            self.assertTrue(rw.needs_forms(key), key)

    def test_phrases_and_stages_do_not(self):
        for key in ('core|def|ThoughtDef|AteRaw.stages.ate_raw_food.label', 'core|def|RecipeDef|MakeWort.label',
                    'core|def|HediffDef|Flu.stages.minor.label', 'core|def|StatDef|Mass.label',
                    'biotech|def|GeneTemplateDef|AptitudePoor.label'):  # a template: declines {0} itself
            self.assertFalse(rw.needs_forms(key), key)


class TextTest(unittest.TestCase):
    def test_fingerprint_stable(self):
        self.assertEqual(rw.fingerprint('Beer'), rw.fingerprint('Beer'))
        self.assertEqual(len(rw.fingerprint('Beer')), 8)
        self.assertNotEqual(rw.fingerprint('Beer'), rw.fingerprint('beer'))

    def test_esc_roundtrip(self):
        s = 'a\nb\\c\td'
        self.assertNotIn('\n', rw.esc(s))
        self.assertNotIn('\t', rw.esc(s))
        self.assertEqual(rw.unesc(rw.esc(s)), s)

    def test_tsv_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'x.tsv'
            rows = {
                'core|keyed|B': {'src': '00000002', 'uk': 'два\nрядки'},
                'core|keyed|A': {'src': '00000001', 'uk': 'один'},
            }
            rw.write_tsv(path, rows, ['src', 'uk'])
            lines = path.read_text(encoding='utf-8').splitlines()
            self.assertEqual(lines[0], 'key\tsrc\tuk')
            self.assertTrue(lines[1].startswith('core|keyed|A'))
            self.assertEqual(rw.read_tsv(path), rows)


if __name__ == '__main__':
    unittest.main()
