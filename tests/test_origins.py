import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import origins  # noqa: E402


class OriginsTest(unittest.TestCase):
    def test_a_name_of_a_dlc_beats_a_mention_in_core(self):
        row = lambda en: {'en': en, 'kind': 'text', 'context': 'x'}
        sources = {'core': {'core|keyed|A': row('Relics are old. A dryad too.'), 'core|keyed|B': row('steel')},
                   'ideology': {'ideology|def|ThingDef|Dryad.label': row('dryad'), 'ideology|keyed|C': row('Two dryads.')}}
        table = origins.origins([{'en': 'dryad', 'uk': 'дріада'}, {'en': 'steel', 'uk': 'сталь'}, {'en': 'tree', 'uk': 'дерево'}], sources)
        self.assertEqual((table['dryad']['origin'], table['dryad']['how'], table['dryad']['sets']), ('ideology', 'name', 'core 1, ideology 2'))
        self.assertEqual((table['steel']['origin'], table['steel']['how']), ('core', 'text'))
        self.assertEqual(table['tree']['origin'], '')


if __name__ == '__main__':
    unittest.main()
