import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import build  # noqa: E402

SOURCE = {
    'core|keyed|A': {'src': 'a', 'en': 'A & B', 'kind': 'keyed'},
    'core|keyed|B': {'src': 'b', 'en': 'B', 'kind': 'keyed'},
    'core|keyed|Old': {'src': 'new', 'en': 'Changed', 'kind': 'keyed'},
    'core|def|ThingDef|Beer.label': {'src': 'l', 'en': 'beer', 'kind': 'label'},
    'core|def|ThingDef|Wine.label': {'src': 'w', 'en': 'wine', 'kind': 'label'},
    'core|def|ResearchProjectDef|Ship.rules.rulesStrings': {'src': 'r', 'en': 'a->b\nc->d', 'kind': 'list'},
}

TEXTS = {
    'core|keyed|A': {'src': 'a', 'status': 'approved', 'uk': 'А & <Б>'},
    'core|keyed|B': {'src': 'b', 'status': 'ai', 'uk': 'Б'},
    'core|keyed|Old': {'src': 'old', 'status': 'approved', 'uk': 'Старе'},
    'core|def|ThingDef|Beer.label': {'src': 'l', 'status': 'approved', 'uk': 'Пиво'},
    'core|def|ThingDef|Beer.label=forms': {'src': 'l', 'status': 'approved',
                                           'uk': 'с: пиво; пива; пиву; пиво; пивом; пиві'},
    'core|def|ThingDef|Wine.label': {'src': 'w', 'status': 'approved', 'uk': 'вино'},
    'core|def|ResearchProjectDef|Ship.rules.rulesStrings': {'src': 'r', 'status': 'approved',
                                                           'uk': 'a->б\nc->г'},
}


PARTS_SOURCE = {
    'core|def|RulePackDef|R.rules#1': {'src': 'p1', 'en': 'a->x', 'kind': 'list'},
    'core|def|RulePackDef|R.rules#2': {'src': 'p2', 'en': 'b->y', 'kind': 'list'},
}


class BuildTest(unittest.TestCase):
    def test_list_parts_joined(self):
        texts = {'core|def|RulePackDef|R.rules#2': {'src': 'p2', 'status': 'approved', 'uk': 'b->ю'},
                 'core|def|RulePackDef|R.rules#1': {'src': 'p1', 'status': 'approved', 'uk': 'a->ікс'}}
        built = build.build_set(texts, PARTS_SOURCE, unreviewed=False)
        self.assertEqual(built.lists, [('RulePackDef', 'R.rules', ['a->ікс', 'b->ю'])])

    def test_list_with_missing_part_not_shipped(self):
        texts = {'core|def|RulePackDef|R.rules#1': {'src': 'p1', 'status': 'approved', 'uk': 'a->ікс'}}
        self.assertEqual(build.build_set(texts, PARTS_SOURCE, unreviewed=False).lists, [])

    def test_only_approved_by_default(self):
        built = build.build_set(TEXTS, SOURCE, unreviewed=False)
        self.assertIn('A', built.keyed)
        self.assertNotIn('B', built.keyed)

    def test_unreviewed_adds_ai(self):
        self.assertIn('B', build.build_set(TEXTS, SOURCE, unreviewed=True).keyed)

    def test_stale_string_not_shipped(self):
        self.assertNotIn('Old', build.build_set(TEXTS, SOURCE, unreviewed=True).keyed)

    def test_case_rows_for_every_label(self):
        built = build.build_set(TEXTS, SOURCE, unreviewed=False)
        labels = [text for (t, p, text) in built.defs if p.endswith('.label')]
        self.assertEqual(labels, ['Пиво'])  # Wine has no forms: not shipped
        self.assertEqual(built.case, {'пиво': ['пиво', 'пива', 'пиву', 'пиво', 'пивом', 'пиві']})
        self.assertEqual(built.genders, {'Neuter': ['пиво']})

    def test_forms_of_any_row_reach_the_case_table(self):
        source = {'core|keyed|QuadrumAprimay': {'src': 'q', 'en': 'Aprimay', 'kind': 'keyed'}}
        texts = {'core|keyed|QuadrumAprimay': {'src': 'q', 'status': 'approved', 'uk': 'Квітравень'},
                 'core|keyed|QuadrumAprimay=forms': {'src': 'q', 'status': 'approved',
                     'uk': 'ч: Квітравень; Квітравня; Квітравню; Квітравень; Квітравнем; Квітравні'}}
        built = build.build_set(texts, source, unreviewed=False)
        self.assertEqual(built.case['квітравень'][1], 'Квітравня')
        self.assertEqual(built.genders, {'Male': ['квітравень']})
        self.assertIn('QuadrumAprimay', built.keyed)

    def test_phrase_label_ships_without_forms(self):
        key = 'core|def|RecipeDef|MakeWort.label'
        built = build.build_set({key: {'src': 'a', 'status': 'approved', 'uk': 'зварити сусло'}},
                                {key: {'src': 'a', 'en': 'make wort', 'kind': 'label'}}, unreviewed=False)
        self.assertEqual(built.defs, [('RecipeDef', 'MakeWort.label', 'зварити сусло')])
        self.assertEqual(built.case, {})

    def test_lists_shipped_as_items(self):
        built = build.build_set(TEXTS, SOURCE, unreviewed=False)
        self.assertIn(('ResearchProjectDef', 'Ship.rules.rulesStrings', ['a->б', 'c->г']), built.lists)

    def test_a_rule_of_several_lines_stays_one_item(self):
        source = {'core|def|QuestScriptDef|T.rules#1': {'src': 'a', 'en': 'a->x:\n  [y]\n\nEnd.\nb->z', 'kind': 'list'},
                  'core|def|QuestScriptDef|T.rules#2': {'src': 'b', 'en': 'tail\nc(p=2)->w', 'kind': 'list'}}
        texts = {'core|def|QuestScriptDef|T.rules#1': {'src': 'a', 'status': 'ai', 'uk': 'a->ікс:\n  [y]\n\nКінець.\nb->зет'},
                 'core|def|QuestScriptDef|T.rules#2': {'src': 'b', 'status': 'ai', 'uk': 'хвіст\nc(p=2)->дубль-ве'}}
        self.assertEqual(build.build_set(texts, source, unreviewed=True).lists,
                         [('QuestScriptDef', 'T.rules', ['a->ікс:\n  [y]\n\nКінець.', 'b->зет\nхвіст', 'c(p=2)->дубль-ве'])])

    def test_forms_written_in_a_rule_list_go_to_the_tables(self):
        source = {'ideology|def|MemeDef|M.generalRules.rulesStrings': {'src': 'a', 'en': 'memeConcept->flesh', 'kind': 'list'}}
        texts = {'ideology|def|MemeDef|M.generalRules.rulesStrings': {'src': 'a', 'status': 'approved', 'uk':
                 'memeConcept->плоть\nuk_forms->ж: плоть; плоті; плоті; плоть; плоттю; плоті\n'
                 'uk_forms->ч: вірянин; вірянина; вірянину; вірянина; вірянином; вірянині | вірян; вірян; вірянам; вірян; вірянами; вірянах'}}
        built = build.build_set(texts, source, False)
        self.assertEqual(built.lists, [('MemeDef', 'M.generalRules.rulesStrings', ['memeConcept->плоть'])])
        self.assertEqual(built.case['плоть'][1], 'плоті')
        self.assertEqual(built.plurals['вірянин'], ['вірян', 'вірян'])
        self.assertEqual(built.case['вірян'][4], 'вірянами')

    def test_a_plain_list_is_cut_at_every_line(self):
        self.assertEqual(build.list_items('перша порада\n\nдруга порада'), ['перша порада', 'друга порада'])

    def test_plural_declined_too(self):
        texts = {'core|def|ThingDef|Beer.label': {'src': 'l', 'status': 'ai', 'uk': 'свиня'},
                 'core|def|ThingDef|Beer.label=forms': {'src': 'l', 'status': 'ai', 'uk':
                     'ж: свиня; свині; свині; свиню; свинею; свині | свині; свиней; свиням; свиней; свинями; свинях'}}
        self.assertEqual(build.build_set(texts, SOURCE, unreviewed=True).case['свині'][1], 'свиней')

    def test_plural_forms_shipped(self):
        texts = {'core|def|ThingDef|Beer.label': {'src': 'l', 'status': 'ai', 'uk': 'граната'},
                 'core|def|ThingDef|Beer.label=forms': {'src': 'l', 'status': 'ai', 'uk':
                     'ж: граната; гранати; гранаті; гранату; гранатою; гранаті | гранати; гранат; гранатам; гранати; гранатами; гранатах'},
                 'core|def|ThingDef|Wine.label': {'src': 'w', 'status': 'ai', 'uk': 'вино'},
                 'core|def|ThingDef|Wine.label=forms': {'src': 'w', 'status': 'ai', 'uk': 'с: вино; вина; вину; вино; вином; вині'}}
        built = build.build_set(texts, SOURCE, unreviewed=True)
        self.assertEqual(built.plurals, {'граната': ['гранати', 'гранат']})
        with tempfile.TemporaryDirectory() as d:
            build.write_set(Path(d) / 'core', 'core', built)
            self.assertEqual((Path(d) / 'core' / 'Plural.txt').read_text(encoding='utf-8'), 'граната;гранати;гранат\n')

    WORDS = {'core|str|Words/Nouns/Animals|cat': {'src': 'c', 'en': 'cat', 'kind': 'label', 'weight': '2'},
             'core|str|Words/Nouns/Animals|wolf': {'src': 'w', 'en': 'wolf', 'kind': 'label', 'weight': '1'},
             'core|str|Names/Animal_Male#1': {'src': 'n1', 'en': 'Abel', 'kind': 'list'},
             'core|str|Names/Animal_Male#2': {'src': 'n2', 'en': 'Ajax', 'kind': 'list'}}
    CAT = {'core|str|Words/Nouns/Animals|cat': {'src': 'c', 'status': 'ai', 'uk': 'кіт'},
           'core|str|Words/Nouns/Animals|cat=forms': {'src': 'c', 'status': 'ai', 'uk': 'ч: кіт; кота; коту; кота; котом; коті'}}
    WOLF = {'core|str|Words/Nouns/Animals|wolf': {'src': 'w', 'status': 'ai', 'uk': 'вовк'},
            'core|str|Words/Nouns/Animals|wolf=forms': {'src': 'w', 'status': 'ai', 'uk': 'ч: вовк; вовка; вовку; вовка; вовком; вовку'}}

    def test_word_list_with_weights_and_cases(self):
        built = build.build_set(dict(self.CAT, **self.WOLF), self.WORDS, unreviewed=True)
        self.assertEqual(built.strings, {'Words/Nouns/Animals': ['кіт', 'кіт', 'вовк']})
        self.assertEqual(built.case['вовк'][1], 'вовка')

    def test_incomplete_word_list_stays_official(self):
        self.assertEqual(build.build_set(self.CAT, self.WORDS, unreviewed=True).strings, {})

    def test_names_joined_from_parts(self):
        texts = {'core|str|Names/Animal_Male#%d' % n: {'src': 'n%d' % n, 'status': 'ai', 'uk': uk}
                 for n, uk in ((1, 'Авель\nАдам'), (2, 'Аякс'))}
        self.assertEqual(build.build_set(texts, self.WORDS, unreviewed=True).strings, {'Names/Animal_Male': ['Авель', 'Адам', 'Аякс']})
        del texts['core|str|Names/Animal_Male#2']
        self.assertEqual(build.build_set(texts, self.WORDS, unreviewed=True).strings, {})

    def test_strings_written(self):
        built = build.build_set(dict(self.CAT, **self.WOLF), self.WORDS, unreviewed=True)
        with tempfile.TemporaryDirectory() as d:
            build.write_set(Path(d) / 'core', 'core', built)
            li = ET.parse(Path(d) / 'core' / 'Strings.xml').getroot().find('li')
            self.assertEqual((li.get('f'), [v.text for v in li]), ('Words/Nouns/Animals', ['кіт', 'кіт', 'вовк']))

    def test_written_files(self):
        built = build.build_set(TEXTS, SOURCE, unreviewed=False)
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'core'
            build.write_set(out, 'core', built)
            keyed = ET.parse(out / 'Keyed.xml').getroot()
            self.assertEqual(keyed.find('li').get('k'), 'A')
            self.assertEqual(keyed.find('li').text, 'А & <Б>')
            defs = ET.parse(out / 'DefInjected.xml').getroot()
            beer = [li for li in defs if li.get('p') == 'Beer.label'][0]
            self.assertEqual((beer.get('t'), beer.text), ('ThingDef', 'Пиво'))
            ship = [li for li in defs if li.get('p') == 'Ship.rules.rulesStrings'][0]
            self.assertEqual([v.text for v in ship], ['a->б', 'c->г'])
            self.assertEqual((out / 'Case.txt').read_text(encoding='utf-8').strip(),
                             'пиво;пиво;пива;пиву;пиво;пивом;пиві')
            self.assertEqual((out / 'Gender' / 'Neuter.txt').read_text(encoding='utf-8').strip(), 'пиво')
            info = ET.parse(out / 'set.xml').getroot()
            self.assertEqual(info.findtext('packageId'), 'ludeon.rimworld')
            self.assertEqual(info.findtext('keyed'), '1')
            self.assertEqual(info.findtext('defs'), '2')


class ShippedSetsTest(unittest.TestCase):
    def test_a_mod_whose_author_did_not_allow_it_stays_out_of_a_public_build(self):
        mods = {'closed': {'publish': False}, 'open': {'publish': True}}
        with mock.patch.object(build.rw, 'MODS', mods), mock.patch.object(build.rw, 'SETS', ['core', 'closed', 'open']):
            self.assertEqual(build.shipped_sets(unreviewed=True), ['core', 'closed', 'open'])
            self.assertEqual(build.shipped_sets(unreviewed=False), ['core', 'open'])


if __name__ == '__main__':
    unittest.main()
