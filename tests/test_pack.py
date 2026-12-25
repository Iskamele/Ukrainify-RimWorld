import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import pack  # noqa: E402

SOURCE = {
    'core|def|ThingDef|Bear.tools.head.label': {'src': 'h', 'en': 'head', 'kind': 'label', 'context': 'ThingDef'},
    'core|def|ThingDef|Cow.tools.head.label': {'src': 'h', 'en': 'head', 'kind': 'label', 'context': 'ThingDef'},
    'core|def|ThingDef|Bear.description': {'src': 'd', 'en': 'A bear with a big head.', 'kind': 'text', 'context': 'ThingDef'},
    'core|def|ThingDef|WoodLog.stuffProps.stuffAdjective': {'src': 'w', 'en': 'wooden', 'kind': 'text', 'context': 'ThingDef'},
    'core|def|ThingDef|Done.label': {'src': 'x', 'en': 'done', 'kind': 'label', 'context': 'ThingDef'},
    'core|def|HediffDef|Flu.label': {'src': 'f', 'en': 'flu', 'kind': 'label', 'context': 'HediffDef'},
}
TEXTS = {'core|def|ThingDef|Done.label': {'src': 'x', 'status': 'ai', 'uk': 'готово'}}
FORMS = 'ж: голова; голови; голові; голову; головою; голові'


class PackTest(unittest.TestCase):
    def test_groups_repeats_and_skips_translated(self):
        items = pack.group(SOURCE, TEXTS, ['ThingDef'], names=True)
        self.assertEqual([(i['en'], len(i['keys'])) for i in items], [('head', 2), ('wooden', 1)])
        self.assertTrue(all(i['name'] for i in items))

    def test_texts_apart_from_names(self):
        self.assertEqual([i['en'] for i in pack.group(SOURCE, TEXTS, ['ThingDef'], names=False)],
                         ['A bear with a big head.'])

    def test_known_names_for_texts(self):
        texts = dict(TEXTS, **{'core|def|ThingDef|Bear.tools.head.label': {'src': 'h', 'status': 'ai', 'uk': 'голова'}})
        items = pack.group(SOURCE, texts, ['ThingDef'], names=False)
        self.assertEqual(pack.known_names(SOURCE, texts, items), {'head': 'голова'})

    def test_lint(self):
        items = pack.group(SOURCE, TEXTS, ['ThingDef'], names=True)
        good = {'1': ('голова', FORMS), '2': ('деревина', 'ж: деревина; деревини; деревині; деревину; деревиною; деревині')}
        self.assertEqual(pack.lint(items, good), [])
        self.assertEqual(len(pack.lint(items, {'1': good['1']})), 1)                       # 2 missing
        self.assertEqual(len(pack.lint(items, dict(good, **{'1': ('голова', '')}))), 1)     # no forms
        self.assertEqual(len(pack.lint(items, dict(good, **{'1': ('башка', FORMS)}))), 1)   # other nominative
        self.assertEqual(len(pack.lint(items, dict(good, **{'9': ('зайве', '')}))), 1)      # unknown number

    def test_plural_with_the_same_english_is_apart(self):
        source = {'core|def|PawnKindDef|Deer.label': {'src': 'a', 'en': 'deer', 'kind': 'label', 'context': 'PawnKindDef'},
                  'core|def|PawnKindDef|Deer.labelPlural': {'src': 'a', 'en': 'deer', 'kind': 'label', 'context': 'PawnKindDef'}}
        self.assertEqual(len(pack.group(source, {}, ['PawnKindDef'], names=True)), 2)

    BACKSTORY = {
        'core|def|BackstoryDef|Coder.%s' % field: {'src': 'a', 'en': en, 'kind': 'text', 'context': 'BackstoryDef'}
        for field, en in [('title', 'programmer'), ('titleFemale', 'programmer'), ('titleShort', 'programmer'),
                          ('titleShortFemale', 'programmer'), ('description', '[PAWN_nameDef] wrote code.')]}

    def test_gene_name_pieces_with_the_same_english_are_apart(self):
        row = {'src': 'a', 'en': 'green', 'kind': 'text', 'context': 'GeneDef'}
        source = {'biotech|def|GeneDef|Green.' + field: row for field in (
            'labelShortAdj', 'symbolPack.prefixSymbols.0.symbol', 'symbolPack.suffixSymbols.0.symbol',
            'symbolPack.wholeNameSymbols.0.symbol')}
        self.assertEqual(len(pack.group(source, {}, ['GeneDef'], False)), 4)

    def test_symbols_of_a_meme_with_the_same_english_are_apart(self):
        row = {'src': 'a', 'en': 'cannibal', 'kind': 'text', 'context': 'MemeDef'}
        source = {'ideology|def|MemeDef|Cannibal.symbolPacks.0.' + field: row for field in ('adjective', 'member', 'theme', 'ideoName')}
        self.assertEqual(len(pack.group(source, {}, ['MemeDef'], False)), 4)

    def test_female_with_the_same_english_is_apart(self):
        items = pack.group(self.BACKSTORY, {}, ['BackstoryDef:title'], names=False)
        self.assertEqual([[k.rsplit('.', 1)[-1] for k in i['keys']] for i in items],
                         [['title', 'titleShort'], ['titleFemale', 'titleShortFemale']])

    def test_context_narrowed_to_fields(self):
        items = pack.group(self.BACKSTORY, {}, ['BackstoryDef:description'], names=False)
        self.assertEqual([i['en'] for i in items], ['[PAWN_nameDef] wrote code.'])

    def test_context_narrowed_to_defs(self):
        source = {'core|def|RulePackDef|%s.rulePack.rulesStrings' % d: {'src': 'a', 'en': 'r->' + d, 'kind': 'list', 'context': 'RulePackDef'}
                  for d in ('Combat_Hit', 'Damage_Cut', 'NamerLake')}
        items = pack.group(source, {}, ['RulePackDef@Combat_', 'RulePackDef@Damage_'], names=False)
        self.assertEqual([i['en'] for i in items], ['r->Combat_Hit', 'r->Damage_Cut'])

    def test_terms_of_a_mod_stay_with_the_mod(self):
        terms = [{'en': 'lamp', 'uk': 'лампа'}, {'en': 'shade', 'uk': 'абажур', 'set': 'lamps'}, {'en': 'light', 'uk': 'сяйво', 'set': 'other'}]
        found = lambda set_id: [t['en'] for t in pack.terms_for(terms, set_id, 'a lamp with a shade and light')]
        self.assertEqual(found('lamps'), ['lamp', 'shade'])
        self.assertEqual(found('core'), ['lamp'])

    def test_edge_spaces_come_back_from_the_english(self):
        # answers are read without them, and "Energy: " stands before a number
        items = [{'n': '1', 'en': 'Energy: ', 'keys': ['m|keyed|E'], 'kind': 'text'}, {'n': '2', 'en': ', ', 'keys': ['m|keyed|J'], 'kind': 'text'},
                 {'n': '3', 'en': 'a->b ', 'keys': ['m|def|RulePackDef|R.x'], 'kind': 'list'}]
        source = {k: {'src': 's', 'en': i['en']} for i in items for k in i['keys']}
        batch = pack.spread(items, {'1': ('Енергія:', ''), '2': (',', ''), '3': ('a->б', '')}, source)
        self.assertEqual(batch, ['m|keyed|E\tЕнергія: \ts', 'm|keyed|J\t, \ts', 'm|def|RulePackDef|R.x\ta->б\ts'])

    def test_word_list_is_a_context(self):
        source = {'core|str|Words/Nouns/Animals|cat': {'src': 'a', 'en': 'cat', 'kind': 'label', 'context': 'Words/Nouns/Animals'},
                  'core|str|Words/Adjectives/Large|huge': {'src': 'a', 'en': 'huge', 'kind': 'text', 'context': 'Words/Adjectives/Large'}}
        nouns = pack.group(source, {}, ['Words/Nouns/Animals'], names=True)
        self.assertEqual([(i['en'], i['forms']) for i in nouns], [('cat', True)])
        self.assertEqual(pack.siblings(nouns[0], source, {}), {})
        both = {'keys': ['core|str|Words/Nouns/Animals|bat', 'core|str|Words/Nouns/Weapons|bat']}
        self.assertEqual(pack.siblings(both, source, {}), {'files': ['Words/Nouns/Animals', 'Words/Nouns/Weapons']})
        self.assertEqual(len(pack.group(source, {}, ['Words/Adjectives/Large'], names=False)), 1)

    def test_reuse_same_english_in_the_same_field(self):
        core = {'core|def|HediffDef|Flu.label': {'src': 'f', 'en': 'flu', 'kind': 'label', 'context': 'HediffDef'},
                'core|def|HediffDef|A.label': {'src': 'x', 'en': 'cut', 'kind': 'label', 'context': 'HediffDef'},
                'core|def|HediffDef|B.label': {'src': 'x', 'en': 'cut', 'kind': 'label', 'context': 'HediffDef'}}
        done = {'core|def|HediffDef|Flu.label': {'src': 'f', 'uk': 'грип'}, 'core|def|HediffDef|Flu.label=forms': {'src': 'f', 'uk': FORMS},
                'core|def|HediffDef|A.label': {'src': 'x', 'uk': 'поріз'}, 'core|def|HediffDef|B.label': {'src': 'x', 'uk': 'різана рана'}}
        core['core|def|BackstoryDef|Fixer1.titleShort'] = {'src': 'z', 'en': 'fixer', 'kind': 'text', 'context': 'BackstoryDef'}
        done['core|def|BackstoryDef|Fixer1.titleShort'] = {'src': 'z', 'uk': 'ремонтник'}
        dlc = {'royalty|def|BackstoryDef|Fixer2.titleShort': {'src': 'z', 'en': 'fixer', 'kind': 'text', 'context': 'BackstoryDef'},
               'royalty|def|HediffDef|Flu2.label': {'src': 'f', 'en': 'flu', 'kind': 'label', 'context': 'HediffDef'},
               'royalty|def|ThingDef|Flu3.label': {'src': 'f', 'en': 'flu', 'kind': 'label', 'context': 'ThingDef'},
               'royalty|def|HediffDef|Cut.label': {'src': 'x', 'en': 'cut', 'kind': 'label', 'context': 'HediffDef'}}
        self.assertEqual(pack.reuse(dlc, {}, core, done),
                         ['royalty|def|HediffDef|Flu2.label\tгрип\tf', 'royalty|def|HediffDef|Flu2.label=forms\t%s\tf' % FORMS])

    def test_titles_show_the_start_of_the_description_once(self):
        items = pack.group(self.BACKSTORY, {}, ['BackstoryDef:title'], names=False)
        self.assertEqual([pack.siblings(i, self.BACKSTORY, {}) for i in items],
                         [{'about': '[PAWN_nameDef] wrote code.'}, {}])

    def test_description_shows_the_translated_titles(self):
        texts = {'core|def|BackstoryDef|Coder.title': {'src': 'a', 'status': 'ai', 'uk': 'програміст'},
                 'core|def|BackstoryDef|Coder.titleFemale': {'src': 'a', 'status': 'ai', 'uk': 'програмістка'}}
        item = pack.group(self.BACKSTORY, texts, ['BackstoryDef:description'], names=False)[0]
        self.assertEqual(pack.siblings(item, self.BACKSTORY, texts), {'title': 'програміст / програмістка'})

    def test_phrase_name_needs_no_forms(self):
        source = {'core|def|ThoughtDef|A.stages.a.label': {'src': 'a', 'en': 'ate raw food', 'kind': 'label', 'context': 'ThoughtDef'}}
        items = pack.group(source, {}, ['ThoughtDef'], names=True)
        self.assertEqual(pack.lint(items, {'1': ('їжа була сира', '')}), [])

    def test_forms_when_any_of_the_strings_needs_them(self):
        source = {'core|def|ThoughtDef|A.label': {'src': 'a', 'en': 'flu', 'kind': 'label', 'context': 'ThoughtDef'},
                  'core|def|HediffDef|Flu.label': {'src': 'a', 'en': 'flu', 'kind': 'label', 'context': 'HediffDef'}}
        items = pack.group(source, {}, ['ThoughtDef', 'HediffDef'], names=True)
        self.assertEqual([(len(i['keys']), i['forms']) for i in items], [(2, True)])

    def test_spread_to_every_key(self):
        items = pack.group(SOURCE, TEXTS, ['ThingDef'], names=True)
        batch = pack.spread(items, {'1': ('голова', FORMS)}, SOURCE)
        self.assertEqual(batch, [
            'core|def|ThingDef|Bear.tools.head.label\tголова\th',
            'core|def|ThingDef|Bear.tools.head.label=forms\t%s\th' % FORMS,
            'core|def|ThingDef|Cow.tools.head.label\tголова\th',
            'core|def|ThingDef|Cow.tools.head.label=forms\t%s\th' % FORMS,
        ])


if __name__ == '__main__':
    unittest.main()
