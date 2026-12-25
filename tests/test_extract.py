import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'tools'))
import rw  # noqa: E402
import extract  # noqa: E402

DEFS = '''<?xml version="1.0" encoding="utf-8"?>
<Defs>
  <ThingDef Name="DrinkBase" Abstract="True">
    <description>A generic drink.</description>
  </ThingDef>
  <ThingDef ParentName="DrinkBase">
    <defName>Beer</defName>
    <label>beer</label>
    <tools>
      <li><label>bottle</label></li>
    </tools>
    <ingestible><ingestCommandString>Drink {0}</ingestCommandString></ingestible>
  </ThingDef>
  <ThoughtDef>
    <defName>Banished</defName>
    <stages><li><label>bonded animal {0} banished</label></li></stages>
  </ThoughtDef>
  <ThingDef>
    <defName>Tank</defName>
    <comps>
      <li Class="CompProperties_MechGestatorTank"><triggeredMessage>Emerged.</triggeredMessage></li>
      <li Class="HediffCompProperties_GetsPermanent"><permanentLabel>scar</permanentLabel></li>
    </comps>
  </ThingDef>
  <ResearchProjectDef>
    <defName>ShipBasics</defName>
    <generalRules>
      <rulesStrings>
        <li>subject->starship structural engineering</li>
        <li>subject_gerund->constructing starship structures</li>
      </rulesStrings>
    </generalRules>
  </ResearchProjectDef>
</Defs>
'''

KEYED_EN = '''<?xml version="1.0" encoding="utf-8"?>
<LanguageData>
  <ClickToJumpToProblem>Click to jump to problem</ClickToJumpToProblem>
</LanguageData>
'''

UK_KEYED = '''<?xml version="1.0" encoding="UTF-8"?>
<LanguageData>
  <!-- EN: Click to jump to problem -->
  <ClickToJumpToProblem>Клацніть</ClickToJumpToProblem>
</LanguageData>
'''

UK_THINGS = '''<?xml version="1.0" encoding="UTF-8"?>
<LanguageData>
  <!-- EN: beer -->
  <Beer.label>пиво</Beer.label>
  <!-- EN: A generic drink. -->
  <Beer.description>Напій.</Beer.description>
  <!-- EN: bottle -->
  <Beer.tools.bottle.label>пляшка</Beer.tools.bottle.label>
  <!-- EN: Drink {0} -->
  <Beer.ingestible.ingestCommandString>Випити {0}</Beer.ingestible.ingestCommandString>
  <!-- EN: a gone thing -->
  <Gone.label>щось</Gone.label>
</LanguageData>
'''

UK_RESEARCH = '''<?xml version="1.0" encoding="UTF-8"?>
<LanguageData>
  <!-- EN:
    <li>subject->starship structural engineering</li>
    <li>subject_gerund->constructing starship structures</li>
  -->
  <ShipBasics.generalRules.rulesStrings>
    <li>subject->конструкції</li>
    <li>subject_gerund->будування</li>
  </ShipBasics.generalRules.rulesStrings>
</LanguageData>
'''

ROYALTY_KEYED_EN = '''<?xml version="1.0" encoding="utf-8"?>
<LanguageData><RoyalTitle>Royal title</RoyalTitle></LanguageData>
'''


def add(tar, name, text):
    import io
    data = text.encode('utf-8')
    info = tarfile.TarInfo(name)
    info.size = len(data)
    tar.addfile(info, io.BytesIO(data))


def make_game(root: Path) -> Path:
    data = root / 'Data'
    core = data / 'Core'
    (core / 'Defs').mkdir(parents=True)
    (core / 'Defs' / 'Things.xml').write_text(DEFS, encoding='utf-8')
    (core / 'Languages' / 'English' / 'Keyed').mkdir(parents=True)
    (core / 'Languages' / 'English' / 'Keyed' / 'Alerts.xml').write_text(KEYED_EN, encoding='utf-8')
    strings = core / 'Languages' / 'English' / 'Strings'
    for name, text in (('Words/Nouns/Animals', '\ufeffcat\nwolf\ncat\n\n// note\n'), ('Words/Adjectives/Large', 'huge\n'),
                       ('Words/Misc/Numbers_SmallRoman', 'I\nII\n'), ('Names/Animal_Male', 'Abel\nAjax\nAbel\n')):
        (strings / name).parent.mkdir(parents=True, exist_ok=True)
        (strings / (name + '.txt')).write_text(text, encoding='utf-8')
    with tarfile.open(core / 'Languages' / 'Ukrainian (Українська).tar', 'w') as tar:
        add(tar, 'Keyed/Alerts.xml', UK_KEYED)
        add(tar, 'DefInjected/ThingDef/Drinks.xml', UK_THINGS)
        add(tar, 'DefInjected/ResearchProjectDef/Ship.xml', UK_RESEARCH)
    royalty = data / 'Royalty'
    (royalty / 'Languages' / 'English' / 'Keyed').mkdir(parents=True)
    (royalty / 'Languages' / 'English' / 'Keyed' / 'Titles.xml').write_text(ROYALTY_KEYED_EN, encoding='utf-8')
    with tarfile.open(royalty / 'Languages' / 'Ukrainian (Українська).tar', 'w') as tar:
        add(tar, 'Keyed/Titles.xml', UK_KEYED.replace('ClickToJumpToProblem', 'RoyalTitle'))
    return data


class ExtractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.data = make_game(Path(cls.tmp.name))
        cls.core = extract.extract_set('core', cls.data)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_keyed_english(self):
        row = self.core['core|keyed|ClickToJumpToProblem']
        self.assertEqual(row['en'], 'Click to jump to problem')
        self.assertEqual(row['kind'], 'keyed')
        self.assertEqual(row['en_from'], 'source')
        self.assertEqual(row['context'], 'Alerts')

    def test_def_label(self):
        row = self.core['core|def|ThingDef|Beer.label']
        self.assertEqual(row['en'], 'beer')
        self.assertEqual(row['kind'], 'label')
        self.assertEqual(row['context'], 'ThingDef')

    def test_inherited_description(self):
        row = self.core['core|def|ThingDef|Beer.description']
        self.assertEqual(row['en'], 'A generic drink.')
        self.assertEqual(row['en_from'], 'source')
        self.assertEqual(row['kind'], 'text')

    def test_list_handle_path(self):
        self.assertEqual(self.core['core|def|ThingDef|Beer.tools.bottle.label']['en'], 'bottle')

    def test_full_list(self):
        row = self.core['core|def|ResearchProjectDef|ShipBasics.generalRules.rulesStrings']
        self.assertEqual(row['en'], 'subject->starship structural engineering\n'
                                    'subject_gerund->constructing starship structures')
        self.assertEqual(row['kind'], 'list')

    def test_unresolved_uses_comment(self):
        row = self.core['core|def|ThingDef|Gone.label']
        self.assertEqual(row['en'], 'a gone thing')
        self.assertEqual(row['en_from'], 'comment')

    def test_src_is_fingerprint_of_english(self):
        row = self.core['core|def|ThingDef|Beer.label']
        self.assertEqual(row['src'], extract.rw.fingerprint('beer'))

    def test_dlc_set_separate(self):
        royalty = extract.extract_set('royalty', self.data)
        self.assertEqual(list(royalty), ['royalty|keyed|RoyalTitle'])
        self.assertNotIn('royalty|keyed|RoyalTitle', self.core)

    def test_handle_ignores_placeholders(self):
        defs = extract.load_defs([self.data / 'Core' / 'Defs'])
        self.assertEqual(extract.resolve_def_path(
            defs, 'ThoughtDef', 'Banished.stages.bonded_animal_banished.label'), 'bonded animal {0} banished')

    def test_comp_handle_from_properties_class(self):
        defs = extract.load_defs([self.data / 'Core' / 'Defs'])
        self.assertEqual(extract.resolve_def_path(
            defs, 'ThingDef', 'Tank.comps.CompMechGestatorTank.triggeredMessage'), 'Emerged.')
        self.assertEqual(extract.resolve_def_path(
            defs, 'ThingDef', 'Tank.comps.HediffComp_GetsPermanent.permanentLabel'), 'scar')

    def test_words_one_row_each_with_their_weight(self):
        cat = self.core['core|str|Words/Nouns/Animals|cat']
        self.assertEqual((cat['en'], cat['kind'], cat['context'], cat['weight']), ('cat', 'label', 'Words/Nouns/Animals', '2'))
        self.assertEqual(self.core['core|str|Words/Nouns/Animals|wolf']['weight'], '1')
        self.assertEqual(self.core['core|str|Words/Adjectives/Large|huge']['kind'], 'text')
        self.assertFalse([k for k in self.core if 'note' in k or k.endswith('|')])

    def test_names_are_a_list_and_roman_numerals_are_left(self):
        names = self.core['core|str|Names/Animal_Male']
        self.assertEqual((names['en'], names['kind']), ('Abel\nAjax\nAbel', 'list'))
        self.assertFalse([k for k in self.core if 'Roman' in k])

    def test_every_backstory_gets_female_titles(self):
        row = {'src': 'a', 'en': 'blacksmith', 'en_from': 'source', 'kind': 'text', 'context': 'BackstoryDef'}
        rows = extract.add_female_titles({
            'core|def|BackstoryDef|Smith7.title': row,
            'core|def|BackstoryDef|Smith7.titleShort': dict(row, en='smith', src='b'),
            'core|def|BackstoryDef|Maid1.title': dict(row, en='servant'),
            'core|def|BackstoryDef|Maid1.titleFemale': dict(row, en='maid'),
            'core|def|RoyalTitleDef|Knight.title': dict(row, context='RoyalTitleDef')})
        self.assertEqual(rows['core|def|BackstoryDef|Smith7.titleFemale'], dict(row, en_from='derived'))
        self.assertEqual(rows['core|def|BackstoryDef|Smith7.titleShortFemale'],
                         dict(row, en='smith', src='b', en_from='derived'))
        self.assertEqual(rows['core|def|BackstoryDef|Maid1.titleFemale']['en'], 'maid')
        self.assertEqual(len(rows), 7)

    def test_mod_rows_from_the_dump_of_the_game(self):
        lines = ['text\tThingDef\tLamp.label\tstone lamp', 'text\tThingDef\tLamp.description\tLight.\\n\\nWarm.',
                 'list\tRulePackDef\tNamer.rulePack.rulesStrings\tr_name->a\\nr_name->b',
                 'text\tRulePackDef\tNamer.rulePack.rulesStrings.0\tr_name->a',
                 'text\tMy.Mod.FooDef\tX.label\tfoo', 'keyed\tSettings\tMod_Key\tTurn {0} on']
        rows = extract.mod_rows('lamps', lines)
        self.assertEqual(sorted(rows), ['lamps|def|My.Mod.FooDef|X.label', 'lamps|def|RulePackDef|Namer.rulePack.rulesStrings',
                                        'lamps|def|ThingDef|Lamp.description', 'lamps|def|ThingDef|Lamp.label', 'lamps|keyed|Mod_Key'])
        self.assertEqual(rows['lamps|def|ThingDef|Lamp.label'], {'src': rw.fingerprint('stone lamp'), 'en': 'stone lamp',
                                                                 'en_from': 'game', 'kind': 'label', 'context': 'ThingDef'})
        self.assertEqual(rows['lamps|def|ThingDef|Lamp.description']['en'], 'Light.\\n\\nWarm.')  # as in the DLC tables
        self.assertEqual(rows['lamps|def|RulePackDef|Namer.rulePack.rulesStrings']['en'], 'r_name->a\nr_name->b')
        self.assertEqual((rows['lamps|keyed|Mod_Key']['kind'], rows['lamps|keyed|Mod_Key']['context']), ('keyed', 'Settings'))

    def test_mod_rows_leave_out_what_the_game_derives(self):
        rows = extract.mod_rows('lamps', ['text\tThingDef\tBlueprint_Install_Lamp.label\tlamp(проєкт)',
                                          'text\tThingDef\tFrame_Lamp.label\tlamp (building)', 'text\tThingDef\tLamp.label\tlamp'])
        self.assertEqual(list(rows), ['lamps|def|ThingDef|Lamp.label'])

    def test_a_key_of_the_game_stays_the_games(self):
        rows = extract.mod_rows('cars', ['keyed\tMain\tNotAllowed\tDisabled', 'keyed\tMain\tCars\tCars'], taken={'NotAllowed'})
        self.assertEqual(list(rows), ['cars|keyed|Cars'])

    def test_mod_rows_leave_out_what_we_do_not_translate(self):
        lines = ['keyed\tK\tDialect_Sub_1\tafraid|feart', 'keyed\tK\tAdult\tNeeds OtherMod.', 'keyed\tK\tRoom\tRoom']
        rows = extract.mod_rows('hotel', lines, skip={'key': '_Sub_', 'text': 'OtherMod'})
        self.assertEqual(list(rows), ['hotel|keyed|Room'])

    def test_text_the_game_already_translated_is_read_from_the_defs(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 't.xml').write_text('<Defs><ThingDef><defName>Beam</defName><label>ship beam</label></ThingDef></Defs>', encoding='utf-8')
            defs = extract.load_defs([Path(folder)])
        rows = extract.mod_rows('sos', ['text\tThingDef\tBeam.label\tбалка', 'text\tThingDef\tGone.label\tщось'], defs)
        self.assertEqual({k: (r['en'], r['src']) for k, r in rows.items()},
                         {'sos|def|ThingDef|Beam.label': ('ship beam', rw.fingerprint('ship beam'))})

    def test_deities_with_a_fixed_type_get_their_names(self):
        defs = extract.load_defs([])
        xml = '<Defs><MemeDef><defName>Hindu</defName><fixedDeityNameTypes><li><name>Shiva</name><type>God</type></li></fixedDeityNameTypes></MemeDef></Defs>'
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, 'm.xml').write_text(xml, encoding='utf-8')
            defs = extract.load_defs([Path(folder)])
        row = {'src': 'a', 'en': 'God', 'en_from': 'source', 'kind': 'text', 'context': 'MemeDef'}
        rows = extract.add_deity_names({'i|def|MemeDef|Hindu.fixedDeityNameTypes.0.type': row}, defs)
        self.assertEqual(rows['i|def|MemeDef|Hindu.fixedDeityNameTypes.0.name'],
                         dict(row, en='Shiva', src=rw.fingerprint('Shiva'), en_from='derived'))

    def test_long_list_split_into_parts(self):
        rows = {'core|def|RulePackDef|R.rulePack.rulesStrings': {
            'src': 'x', 'en': '\n'.join('r%d->%s' % (i, 'word ' * 40) for i in range(30)),
            'en_from': 'source', 'kind': 'list', 'context': 'RulePackDef'}}
        parts = extract.split_long_lists(rows, limit=1000)
        keys = sorted(parts)
        self.assertGreater(len(keys), 1)
        self.assertTrue(all(k.startswith('core|def|RulePackDef|R.rulePack.rulesStrings#') for k in keys))
        self.assertTrue(all(len(parts[k]['en']) <= 1000 for k in keys))
        joined = '\n'.join(parts[k]['en'] for k in sorted(keys, key=lambda k: int(k.rsplit('#', 1)[1])))
        self.assertEqual(joined, rows['core|def|RulePackDef|R.rulePack.rulesStrings']['en'])
        self.assertEqual(parts[keys[0]]['src'], extract.rw.fingerprint(parts[keys[0]]['en']))

    def test_short_list_kept_whole(self):
        rows = {'core|def|X|Y.rulesStrings': {'src': 'x', 'en': 'a->b', 'en_from': 'source',
                                               'kind': 'list', 'context': 'X'}}
        self.assertEqual(extract.split_long_lists(rows, limit=1000), rows)

    def test_resolve_def_path_index(self):
        defs = extract.load_defs([self.data / 'Core' / 'Defs'])
        self.assertEqual(extract.resolve_def_path(defs, 'ThingDef', 'Beer.tools.0.label'), 'bottle')
        self.assertIsNone(extract.resolve_def_path(defs, 'ThingDef', 'Beer.nothing'))


if __name__ == '__main__':
    unittest.main()
