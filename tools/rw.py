# -*- coding: utf-8 -*-
"""Shared helpers: game paths, translation sets, TSV files, fingerprints.

Keys everywhere (TSV, Prima, build) look like:

    <set>|keyed|<Key>
    <set>|def|<DefType>|<path>

and a label's declension forms sit in a row of their own, "<key>=forms".
"""
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

RIMSORT_SETTINGS = Path.home() / 'Library' / 'Application Support' / 'RimSort' / 'settings.json'
ROOT = Path(__file__).resolve().parent.parent
LOCAL = ROOT / 'local'
TRANSLATION = ROOT / 'translation'

GAME_SETS = {
    'core': 'ludeon.rimworld',
    'royalty': 'ludeon.rimworld.royalty',
    'ideology': 'ludeon.rimworld.ideology',
    'biotech': 'ludeon.rimworld.biotech',
    'anomaly': 'ludeon.rimworld.anomaly',
    'odyssey': 'ludeon.rimworld.odyssey',
}

DLC_FOLDER = {
    'core': 'Core',
    'royalty': 'Royalty',
    'ideology': 'Ideology',
    'biotech': 'Biotech',
    'anomaly': 'Anomaly',
    'odyssey': 'Odyssey',
}

# Mods by set id: packageId, name, author, license, and whether their texts may be published
MODS = json.loads((Path(__file__).resolve().parent / 'mods.json').read_text(encoding='utf-8'))
SETS = {**GAME_SETS, **{set_id: mod['packageId'] for set_id, mod in MODS.items()}}

# Labels of these defs are phrases, verbs or adjectives the game shows by themselves and never
# puts into a sentence, so they carry no case forms.
PHRASE_DEFS = {
    'BeardDef', 'BillRepeatModeDef', 'BillStoreModeDef', 'ColorDef', 'ConceptDef', 'DebugTabMenuDef',
    'DesignationCategoryDef', 'DesignatorDropdownGroupDef', 'DifficultyDef', 'DrawStyleDef', 'DrugPolicyDef',
    'ExpansionDef', 'ExpectationDef', 'GeneCategoryDef', 'GeneTemplateDef', 'GoodwillSituationDef', 'HairDef',
    'HistoryAutoRecorderDef', 'HistoryAutoRecorderGroupDef', 'HistoryEventDef', 'IncidentDef', 'InspirationDef',
    'IssueDef', 'KeyBindingCategoryDef', 'KeyBindingDef', 'MainButtonDef', 'MechWeightClassDef',
    'OptionCategoryDef', 'PawnColumnDef', 'PreceptDef', 'PrisonerInteractionModeDef', 'RecipeDef', 'RecordDef',
    'ResearchTabDef', 'RitualOutcomeEffectDef', 'RoomStatDef', 'ScenPartDef', 'ScenarioDef',
    'SpecialThingFilterDef', 'StatCategoryDef', 'StatDef', 'StorytellerDef', 'StuffCategoryDef', 'TaleDef',
    'StyleItemCategoryDef', 'TattooDef', 'TerrainTemplateDef', 'ThoughtDef', 'TimeAssignmentDef',
    'TrainabilityDef', 'TraitDef', 'TransferableSorterDef', 'WeaponClassDef', 'WorkGiverDef', 'WorkTypeDef',
    'SongDef',
    # of mods: nodes of skill and upgrade trees, entries of settings
    'IsekaiLeveling.SkillTree.PassiveTreeDef', 'IsekaiLeveling.IsekaiTitleDef', 'RimHUD.CustomValueDef',
    'WVC_XenotypesAndGenes.SkillsGeneTemplateDef', 'Flourish.AnimationDef', 'Flourish.WeaponPoseDef', 'Flourish.AuraDef', 'Vehicles.UpgradeTreeDef',
}


def needs_forms(key):
    """whether a label must come with its case forms: nouns do, phrases and stages («помірний») do not"""
    parts = key.split('|')
    return len(parts) == 4 and parts[2] not in PHRASE_DEFS and '.stages.' not in parts[3]


# A rule list may carry the forms of its own words (a meme's concept, a planet's trade), for the
# Case table: uk_forms->ж: плоть; плоті; ... The game never sees these lines.
FORMS_RULE = re.compile(r'^\s*uk_forms\s*->\s*(.*)$', re.M)


UKRAINIAN_PREFIX = 'Ukrainian'


def game_folder(rimsort_settings=None):
    """the game folder RimSort's current instance points at"""
    path = Path(rimsort_settings or RIMSORT_SETTINGS)
    settings = json.loads(path.read_text(encoding='utf-8'))
    instance = settings['instances'][settings.get('current_instance', 'Default')]
    return Path(instance['game_folder'])


def game_data_dir(rimsort_settings=None):
    """the game's Data folder: inside RimWorld.app (1.7.5041+) or next to it"""
    folder = game_folder(rimsort_settings)
    candidates = [folder / 'Data', folder.parent / 'Data', folder / 'RimWorld.app' / 'Data']
    for candidate in candidates:
        if (candidate / 'Core').is_dir():
            return candidate
    sys.exit('no Data/Core next to the game folder %s; looked in: %s'
             % (folder, ', '.join(str(c) for c in candidates)))


def workshop_dir(rimsort_settings=None):
    """the Steam Workshop folder of RimSort's current instance"""
    settings = json.loads(Path(rimsort_settings or RIMSORT_SETTINGS).read_text(encoding='utf-8'))
    return Path(settings['instances'][settings.get('current_instance', 'Default')]['workshop_folder'])


def fingerprint(english):
    """8 hex characters identifying the English a line was translated from"""
    return hashlib.sha1(english.encode('utf-8')).hexdigest()[:8]


def esc(s):
    return s.replace('\\', '\\\\').replace('\n', '\\n').replace('\t', '\\t')


def unesc(s):
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == '\\' and i + 1 < len(s):
            nxt = s[i + 1]
            out.append({'n': '\n', 't': '\t', '\\': '\\'}.get(nxt, '\\' + nxt))
            i += 2
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def read_tsv(path):
    """{key: {column: value}} from a TSV with a header row; values unescaped"""
    rows = {}
    with open(path, encoding='utf-8', newline='') as f:
        reader = csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
        header = next(reader, None)
        if not header:
            return rows
        for line in reader:
            if not line:
                continue
            line += [''] * (len(header) - len(line))
            rows[line[0]] = {h: unesc(v) for h, v in zip(header[1:], line[1:])}
    return rows


def write_tsv(path, rows, columns):
    """write {key: {column: value}} sorted by key, with a header row"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(['key'] + list(columns)) + '\n')
        for key in sorted(rows):
            row = rows[key]
            f.write('\t'.join([key] + [esc(row.get(c, '')) for c in columns]) + '\n')
