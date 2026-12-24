import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import say  # noqa: E402

CASE = {'ліва рука': ['ліва рука', 'лівої руки', 'лівій руці', 'ліву руку', 'лівою рукою', 'лівій руці']}


class SayTest(unittest.TestCase):
    def say(self, rules, constants=None):
        return say.Grammar(say.parse(rules), constants or {}, CASE, random.Random(1)).say('r')

    def test_symbols_and_constants(self):
        self.assertEqual(self.say(['r->[A_nameDef] [hit].', 'hit->б’є'], {'A_nameDef': 'Марія'}), 'Марія б’є.')

    def test_case_table_takes_a_resolved_symbol(self):
        self.assertEqual(self.say(['r->ранить {lookup: [part]; Case; 3}', 'part->ліва рука']), 'Ранить ліву руку')

    def test_unknown_word_stays(self):
        self.assertEqual(self.say(['r->ранить {lookup: [part]; Case; 3}', 'part->хвіст']), 'Ранить хвіст')

    def test_gender(self):
        self.assertEqual(self.say(['r->{A_gender ? впав : впала}'], {'A_gender': 'Female'}), 'Впала')

    def test_conditions(self):
        rules = ['r(count==1)->один', 'r(count>=2)->багато']
        self.assertEqual(self.say(rules, {'count': '3'}), 'Багато')

    def test_higher_priority_first(self):
        self.assertEqual(self.say(['r(priority=-10)->запасне', 'r->головне']), 'Головне')

    def test_rule_of_several_lines(self):
        self.assertEqual(self.say(['r->Товар:', '[x]', '', 'x->сіль']), 'Товар:\nСіль')

    def test_capital_mark(self):
        self.assertEqual(self.say(['r->океан ↑[x]', 'x->↑нотгалла']), 'Океан Нотгалла')

    def test_missing_symbol_is_shown(self):
        self.assertEqual(self.say(['r->[nothing]']), '‹nothing›')


if __name__ == '__main__':
    unittest.main()
