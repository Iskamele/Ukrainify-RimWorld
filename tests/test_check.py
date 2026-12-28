import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import check  # noqa: E402

FORMS = 'ж: пляшка; пляшки; пляшці; пляшку; пляшкою; пляшці | пляшки; пляшок; пляшкам; пляшки; пляшками; пляшках'


class CheckStoryTest(unittest.TestCase):
    def test_no_gender_switch_in_stories_of_religions(self):
        # IdeoDescriptionUtility resolves these twice, the second time without genders: the game crashes
        row = {'src': 'a', 'en': 'story->[founder_nameFull] sang', 'kind': 'list', 'context': 'MemeDef'}
        uk = {'src': 'a', 'status': 'ai', 'uk': 'story->[founder_nameFull] {founder_gender ? співав : співала}'}
        for def_type, wrong in (('MemeDef', 1), ('IdeoStoryPatternDef', 1), ('RulePackDef', 0)):
            key = 'ideology|def|%s|X.rules.rulesStrings' % def_type
            self.assertEqual(len(check.check_set({key: uk}, {key: row})[0]), wrong, def_type)


class PlainFormatTest(unittest.TestCase):
    def errors(self, key, en, uk):
        return check.check_set({key: {'src': 'a', 'status': 'ai', 'uk': uk}}, {key: {'src': 'a', 'en': en, 'kind': 'text'}})[0]

    def test_string_format_takes_only_numbers(self):
        # string.Format throws on these, and a raid that throws starts again on every tick
        for path in ('PawnsArrivalModeDef|EdgeWalkIn.textEnemy', 'PawnsArrivalModeDef|EdgeWalkIn.textFriendly',
                     'Vehicles.AerialVehicleArrivalModeDef|EdgeDrop.textEnemy', 'MentalStateDef|Binging.baseInspectLine',
                     'ThingDef|Beer.ingestible.ingestCommandString', 'StatDef|Mass.formatString',
                     'IncidentDef|HerdMigration.letterText'):
            key = 'core|def|' + path
            self.assertEqual(len(self.errors(key, 'Some {0}', 'Загін {lookup: {0}; Case; 1}')), 1, key)
            self.assertEqual(self.errors(key, 'Some {0}', 'Загін ({0})'), [], key)
            self.assertEqual(len(self.errors(key, 'Some {0}', 'Загін {0} {')), 1, key)
        self.assertEqual(len(self.errors('core|keyed|AlertHeatstrokeDesc', 'Some {0}', 'Є {lookup: {0}; Case; 1}')), 1)

    def test_other_texts_keep_their_cases(self):
        for key in ('core|def|PawnsArrivalModeDef|EdgeWalkIn.textWillArrive', 'core|keyed|DrinkThing'):
            self.assertEqual(self.errors(key, 'Some {0}', 'Загін {lookup: {0}; Case; 1}'), [], key)


class CheckRowTest(unittest.TestCase):
    def test_placeholder_mismatch(self):
        self.assertNotEqual(check.check_row('Drink {0}', 'Випити'), [])
        self.assertNotEqual(check.check_row('{PAWN_labelShort} ate', 'Поїв'), [])
        self.assertNotEqual(check.check_row('[PAWN_nameDef] ate', 'Поїв'), [])
        self.assertNotEqual(check.check_row('<color=#fff>Hot</color>', 'Гаряче'), [])
        self.assertNotEqual(check.check_row('A\\nB', 'А Б'), [])
        self.assertNotEqual(check.check_row('Drink', 'Випити {1}'), [])

    def test_brand_may_get_the_capital_the_english_forgot(self):
        self.assertEqual(check.check_row('gestate talus mk02', 'виростити Talus Mk02'), [])
        self.assertNotEqual(check.check_row('gestate talus', 'виростити Tallus'), [])

    def test_a_shouted_word_in_brackets_is_no_symbol(self):
        self.assertEqual(check.check_row('It answers [YES], [REDACTED].', 'Відповідь: [ТАК], [ВИЛУЧЕНО].'), [])
        self.assertEqual(check.check_row('[ACME] Paid.', '[ACME] Сплачено.', 'keyed'), [])
        self.assertTrue(check.check_row('Paid.', '[PAWN_nameDef] платить.', 'keyed'))
        self.assertEqual(check.check_row('[Error] No fuel', '[Помилка] Немає пального', 'keyed'), [])
        self.assertTrue(check.check_row('[PAWN_nameDef] left', 'Гість іде', 'keyed'))
        self.assertEqual(check.check_row('[Overloaded]', '[Перевантажено]', 'keyed'), [])
        self.assertEqual(check.check_row('Economy [set]', 'Економ [задано]', 'keyed'), [])
        self.assertEqual(check.check_row('[Guild] A new hunt', '[Гільдія] Нове полювання', 'keyed'), [])
        self.assertNotEqual(check.check_row('r->[YES] [x]', 'r->[ТАК] [x]', 'list'), [])
        self.assertNotEqual(check.check_row('[PAWN_nameDef] ate', 'Їсть'), [])

    def test_latin_right_after_a_written_line_break_is_known(self):
        self.assertEqual(check.check_row('Bounty:\\nSS-Rank', 'Винагорода:\\nранг SS'), [])

    def test_lookup_allowed(self):
        self.assertEqual(check.check_row('Drink {0}', 'Випити {lookup: {0}; Case; 3}'), [])

    def test_gender_conditional_allowed(self):
        self.assertEqual(check.check_row('[PAWN_nameDef] ate',
                                         '[PAWN_nameDef] {PAWN_gender ? поїв : поїла}'), [])

    def test_pronoun_replaced_by_gender_conditional(self):
        self.assertEqual(check.check_row('{PAWN_nameDef} lost {PAWN_possessive} arm.',
                                         '{PAWN_nameDef} {PAWN_gender ? втратив : втратила} свою руку.'), [])

    def test_pronoun_may_be_dropped(self):
        # Ukrainian says it with a reflexive or leaves it out
        self.assertEqual(check.check_row('{PAWN_nameDef} lost {PAWN_possessive} arm.',
                                         '{PAWN_nameDef} втрачає свою руку.'), [])

    def test_pronoun_kept_next_to_gender_conditional(self):
        self.assertEqual(check.check_row('{PAWN_nameDef} says {PAWN_pronoun} is happy.',
                                         '{PAWN_nameDef} каже, що {PAWN_pronoun} {PAWN_gender ? щасливий : щаслива}.'), [])

    def test_pronoun_not_in_english(self):
        self.assertNotEqual(check.check_row('{PAWN_nameDef} is happy.', '{PAWN_pronoun} радіє, {PAWN_nameDef}.'), [])

    def test_lookup_table_name(self):
        self.assertNotEqual(check.check_row('Drink {0}', 'Випити {lookup: {0}; Сase; 3}'), [])  # Cyrillic С
        self.assertEqual(check.check_row('Drink {0}', 'Випити {lookup: {0}; rules; 9}'), [])

    def test_lookup_case_index(self):
        self.assertNotEqual(check.check_row('Drink {0}', 'Випити {lookup: {0}; Case; 9}'), [])

    def test_gender_prefix_must_exist(self):
        self.assertNotEqual(check.check_row('[PAWN_nameDef] ate',
                                            '[PAWN_nameDef] {PAWN_gendr ? поїв : поїла}'), [])
        self.assertNotEqual(check.check_row('[PAWN_nameDef] ate',
                                            '[PAWN_nameDef] {OTHER_gender ? поїв : поїла}'), [])

    def test_key_placeholder(self):
        self.assertNotEqual(check.check_row('Press {Key:TogglePause}', 'Натисніть'), [])
        self.assertEqual(check.check_row('Press {Key:TogglePause}', 'Натисніть {Key:TogglePause}'), [])

    def test_real_and_escaped_line_breaks_are_equal(self):
        self.assertEqual(check.check_row('A!\n\\nB', 'А!\\n\\nБ'), [])

    def test_job_target_kept(self):
        self.assertNotEqual(check.check_row('hauling TargetA to TargetB.', 'переносить TargetA.'), [])
        self.assertEqual(check.check_row('hauling TargetA.', 'переносить {lookup: TargetA; Case; 3}.'), [])

    def test_list_keywords(self):
        en = 'subject->engineering\nsubject_gerund->building'
        self.assertEqual(check.check_row(en, 'subject->інженерія\nsubject_gerund->будування', 'list'), [])
        self.assertNotEqual(check.check_row(en, 'subject->інженерія', 'list'), [])

    def test_forms_parse(self):
        gender, singular, plural = check.parse_forms(FORMS)
        self.assertEqual(gender, 'ж')
        self.assertEqual(singular, ['пляшка', 'пляшки', 'пляшці', 'пляшку', 'пляшкою', 'пляшці'])
        self.assertEqual(len(plural), 6)

    def test_forms_singular_only(self):
        self.assertEqual(check.parse_forms('с: пиво; пива; пиву; пиво; пивом; пиві')[2], [])

    def test_forms_bad(self):
        for bad in ('пляшка; пляшки', 'x: a; b; c; d; e; f', 'ж: a; b; c'):
            with self.assertRaises(ValueError):
                check.parse_forms(bad)


class CheckSetTest(unittest.TestCase):
    source = {
        'core|def|ThingDef|Beer.label': {'src': 'aaaa0001', 'en': 'beer', 'kind': 'label'},
        'core|def|ThingDef|Beer.description': {'src': 'aaaa0002', 'en': 'Drink {0}', 'kind': 'text'},
    }

    def test_label_without_forms_rejected(self):
        texts = {'core|def|ThingDef|Beer.label': {'src': 'aaaa0001', 'status': 'ai', 'uk': 'пиво'}}
        errors, stale = check.check_set(texts, self.source)
        self.assertTrue(any('forms' in e for e in errors))

    def test_label_with_forms_ok(self):
        texts = {
            'core|def|ThingDef|Beer.label': {'src': 'aaaa0001', 'status': 'ai', 'uk': 'пиво'},
            'core|def|ThingDef|Beer.label=forms': {'src': 'aaaa0001', 'status': 'ai',
                                                    'uk': 'с: пиво; пива; пиву; пиво; пивом; пиві'},
        }
        self.assertEqual(check.check_set(texts, self.source), ([], []))

    def test_phrase_label_needs_no_forms(self):
        key = 'core|def|RecipeDef|MakeWort.label'
        source = {key: {'src': 'a', 'en': 'make wort', 'kind': 'label'}}
        self.assertEqual(check.check_set({key: {'src': 'a', 'status': 'ai', 'uk': 'зварити сусло'}}, source), ([], []))

    def test_stale_reported_not_error(self):
        texts = {'core|def|ThingDef|Beer.description': {'src': 'ffff0000', 'status': 'ai', 'uk': 'Пий'}}
        errors, stale = check.check_set(texts, self.source)
        self.assertEqual(errors, [])
        self.assertEqual(stale, ['core|def|ThingDef|Beer.description'])

    def test_unknown_key_error(self):
        texts = {'core|keyed|Nope': {'src': 'x', 'status': 'ai', 'uk': 'х'}}
        self.assertNotEqual(check.check_set(texts, self.source)[0], [])


class LatinTest(unittest.TestCase):
    def test_a_latin_word_the_english_lacks(self):
        self.assertEqual(len(check.check_row('[P_nameDef] ran. [P_nameDef] fell.', '[P_nameDef] біжить. N падає.')), 1)

    def test_words_of_the_english_and_keys_are_fine(self):
        self.assertEqual(check.check_row('VR of {0}', 'VR: {lookup: {0}; Case; 1}'), [])
        self.assertEqual(check.check_row('Hold {Key:Queue}', 'Тримайте {Key:Queue} або Shift'), [])
        self.assertEqual(check.check_row('a(p=2)->x', 'a(p=2)->ікс [uk_b]\nuk_b->ігрек', 'list'), [])


class RuleListTest(unittest.TestCase):
    EN = 'r(p=2,A_flesh!=Mechanoid)->[A_nameDef] [hit]\nhit->hits'

    def rows(self, uk):
        return check.check_row(self.EN, uk, 'list')

    def test_helper_rules_with_the_uk_prefix_are_allowed(self):
        self.assertEqual(self.rows('r(p=2,A_flesh!=Mechanoid)->[A_nameDef] [hit] [uk_how]\nhit->б’є\nuk_how->сильно'), [])

    def test_other_new_rules_and_symbols_are_not(self):
        self.assertEqual(len(self.rows('r(p=2,A_flesh!=Mechanoid)->[A_nameDef] [hit] [how]\nhit->б’є\nhow->сильно')), 2)

    def test_a_helper_symbol_needs_its_rule(self):
        self.assertEqual(len(self.rows('r(p=2,A_flesh!=Mechanoid)->[A_nameDef] [hit] [uk_how]\nhit->б’є')), 1)

    def test_forms_in_a_list_must_parse(self):
        good = 'r->а\nuk_forms->ж: плоть; плоті; плоті; плоть; плоттю; плоті'
        self.assertEqual(check.check_row('r->a', good, 'list'), [])
        self.assertEqual(len(check.check_row('r->a', 'r->а\nuk_forms->ж: плоть; плоті', 'list')), 1)

    def test_conditions_stay(self):
        self.assertEqual(len(self.rows('r(p=2,A_flesh!=Механоїд)->[A_nameDef] [hit]\nhit->б’є')), 1)
        self.assertEqual(len(self.rows('r(p=2)->[A_nameDef] [hit]\nhit->б’є')), 1)


if __name__ == '__main__':
    unittest.main()
