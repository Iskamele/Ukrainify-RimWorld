# -*- coding: utf-8 -*-
"""Show what the game would say: sentences generated from rule lists.

    say.py <def,...> [keyword] [-n 15] [-c name=value]... [--with <pack.json> <answer.tsv>]...

The defs (RulePackDef, or TaleDef:Name, QuestScriptDef:Name) of core and the DLC with everything they include. Rules come from the answers
given, then translation/texts, then the English of the game, so a half translated
pack shows English pieces. Symbols the game fills in (names, weapons, body parts)
come from CONSTANTS; -c changes or adds one. Word lists ([Animal], [SylE]) come from
the answers and texts too, and from CONSTANTS while nobody has translated them. A symbol nobody defines is shown as ‹symbol›.

    say.py Maneuver_Slash_MeleeHit,Damage_Cut
    say.py QuestScriptDef:Hospitality_Refugee questDescription
    say.py ArtDescription_Sculpture,ArtDescriptionRoot_HasTale,ArtDescriptionUtility_Global,GlobalUtility,TaleDef:Drunk r_art_description
"""
import random
import re
import sys

import check
import extract
import pack
import rw

RULE = re.compile(r'^\s*([A-Za-z0-9_]+)(?:\(([^)]*)\))?\s*->(.*)$', re.S)
LOOKUP = re.compile(r'\{lookup:\s*([^;{}]*?)\s*;\s*Case\s*;\s*(\d)\s*\}')
GENDER = re.compile(r'\{([A-Za-z0-9]+)_gender\s*\?\s*([^{}]*?)\s*:\s*([^{}]*?)\s*\}')
WORDS = {'less_than': '<', 'greater_than': '>', 'less_equal': '<=', 'greater_equal': '>='}
PARTS = ['ліва рука', 'праве око', 'тулуб', 'ніс', 'ліва нога', 'щелепа', 'права легеня', 'шия']
CONSTANTS = {
    'WEAPON_label': 'довгий меч', 'TOOL_label': 'лезо', 'WEAPON_projectile_label': 'куля', 'PROJECTILE_label': 'куля',
    'IMPLEMENTOWNER_type': 'weapon', 'COVER_definite': 'дерево', 'ORIGINALTARGET_definite': 'Остап', 'DATE': '5 вересня 5503',
    'INITIATOR_skill': '7', 'recipient_part_count': '1', 'recipient_part_destroyed_count': '1',
    'recipient_part_damaged_count': '2', 'ORIGINALTARGET_mobile': 'True', 'deflected': 'False',
    'CULPRITHEDIFF_labelNoun': 'рана від порізу', 'CULPRITHEDIFF_labelNounPretty': 'рана від порізу',
    'CULPRITHEDIFF_label': 'поріз', 'MATERIAL_label': 'сталь', 'OBJECT_label': 'табурет', 'SKILL_label': 'кулінарія',
    'ILLNESS_label': 'грип', 'PROJECT_label': 'електрика', 'THING_label': 'табурет', 'THING_indefinite': 'табурет',
    'THING_definite': 'табурет', 'THING_title': '«Зимова казка»', 'quality': '3', 'worldname': 'Ксандрія', 'volNumeral': 'II',
    'subject_primary': 'електрика', 'subject_secondary': 'кулінарія', 'has_subject_secondary': 'true',
    'length_subject_primary': '9', 'length_subject_secondary': '9', 'ANYPAWN_nameIndef': 'Соломія',
    'ANYPAWN_label': 'Соломія', 'NamePerson': 'Соломія', 'date': '5503',
    'subject': 'електрика', 'subject_story': 'приборкує блискавку', 'subject_gerund': 'приборкання струму',
    'subject_primary_story': 'приборкує блискавку', 'subject_secondary_story': 'годує цілу колонію',
    'subject_primary_gerund': 'приборкання струму', 'subject_secondary_gerund': 'приготування їжі',
    'Animal': 'кіт', 'AnimalBadass': 'вовк', 'AnimalGroup': 'зграя', 'Weapon': 'довгий меч', 'Vegetable': 'картопля',
    'TerrainFeature': 'печера', 'TreeType': 'дуб', 'PersonJob': 'кухар', 'PersonFamily': 'сестра', 'PersonAlly': 'друг',
    'PersonBadass': 'воїн', 'Enemy': 'пірат', 'Apparel': 'куртка', 'Gore': 'кров', 'Mechanoid': 'механоїд',
    'Community': 'поселення', 'Color': 'червоний', 'ColorBadass': 'чорний', 'ConceptPositive': 'надія', 'ConceptBadass': 'лють',
    'ConceptAngsty': 'самотність', 'AdjectiveLarge': 'величезний', 'AdjectiveBadass': 'грізний', 'AdjectiveAngsty': 'похмурий',
    'AdjectiveFriendly': 'лагідний', 'AdjectiveNatural': 'дикий', 'Game': 'шахи', 'NaturalObject': 'камінь', 'Artwork': 'портрет',
}
PEOPLE = {'INITIATOR': ('Тарас', 'Male'), 'RECIPIENT': ('Марія', 'Female'), 'SUBJECT': ('Марія', 'Female')}
OTHERS = [('Тарас', 'Male'), ('Марія', 'Female'), ('Остап', 'Male'), ('Соломія', 'Female')]


def parse(lines):
    """[(keyword, conditions, weight, priority, text)]"""
    rules = []
    for line in lines:
        m = RULE.match(line)
        if not m:
            if rules:  # a rule of several lines
                rules[-1] = rules[-1][:4] + (rules[-1][4] + '\n' + line,)
            continue
        weight, priority, conditions = 1.0, 0.0, []
        for c in filter(None, (c.strip() for c in (m[2] or '').split(','))):
            special = re.match(r'(p|priority)\s*=\s*([-\d.]+)$', c)
            if special:
                weight, priority = (float(special[2]), priority) if special[1] == 'p' else (weight, float(special[2]))
            else:
                conditions.append(c)
        rules.append((m[1], conditions, weight, priority, m[3]))
    return rules


class Grammar:
    def __init__(self, rules, constants, case, rng):
        self.rules, self.constants, self.case, self.rng = rules, constants, case, rng

    def holds(self, condition):
        for word, sign in WORDS.items():
            condition = condition.replace('[%s]' % word, sign)
        m = re.match(r'(\w+)\s*(==|!=|<=|>=|<|>)\s*(.*)$', condition)
        if not m:
            return True
        have, want = str(self.constants.get(m[1], '')), m[3].strip()
        if m[2] in ('==', '!='):
            return (have.lower() == want.lower()) == (m[2] == '==')
        try:
            a, b = float(have), float(want)
        except ValueError:
            return False
        return {'<=': a <= b, '>=': a >= b, '<': a < b, '>': a > b}[m[2]]

    def person(self, symbol):
        prefix, _, field = symbol.rpartition('_')
        if not prefix.isupper() and not re.match(r'^[A-Z0-9]+$', prefix):
            return None
        name, gender = PEOPLE.get(prefix, OTHERS[sum(map(ord, prefix)) % len(OTHERS)])
        gender = self.constants.get(prefix + '_gender', gender)
        return {'nameDef': name, 'nameFull': name, 'definite': name, 'indefinite': name, 'label': name, 'gender': gender,
                'pronoun': 'він' if gender == 'Male' else 'вона',
                'possessive': 'його' if gender == 'Male' else 'її',
                'objective': 'його' if gender == 'Male' else 'її'}.get(field)

    def symbol(self, name, depth):
        options = [r for r in self.rules if r[0] == name and all(map(self.holds, r[1]))]
        if options and depth < 30:
            top = max(r[3] for r in options)
            options = [r for r in options if r[3] == top]
            text = self.rng.choices(options, [max(r[2], 0.0001) for r in options])[0][4]
            return re.sub(r'\[(\w+)\]', lambda m: self.symbol(m[1], depth + 1), text)
        if name in self.constants:
            return str(self.constants[name])
        if re.match(r'recipient_part\w*\d_label$', name):
            return self.rng.choice(PARTS)
        return self.person(name) or '‹%s›' % name

    def say(self, keyword):
        text = self.symbol(keyword, 0)
        text = GENDER.sub(lambda m: m[2] if (self.constants.get(m[1] + '_gender') or self.person(m[1] + '_gender')) == 'Male' else m[3], text)
        before = None
        while before != text:
            before, text = text, LOOKUP.sub(lambda m: self.case.get(m[1].lower(), [m[1]] * 6)[int(m[2])], text)
        text = re.sub(r' +', ' ', text.replace('\\n', '\n')).strip()
        text = re.sub(r'\n[ \t]+', '\n', text)
        text = re.sub(r'↑+([^\w↑]*)(\w?)', lambda m: m[1] + m[2].upper(), text)  # CapitalMark.cs
        # as the game does: a capital letter at the start of a sentence
        return re.sub(r'(^|[.!?]\s+|\n)([а-яіїєґa-z])', lambda m: m[1] + m[2].upper(), text)


def sets():
    """[(set, source, texts)] of core and every DLC that has a source table"""
    return [(s,) + pack.load(s) for s in rw.SETS if (rw.LOCAL / 'source' / ('%s.tsv' % s)).exists()]


def load_rules(names, answers):
    """the rules of the defs and of all they include, translated where a translation exists"""
    data = rw.game_data_dir()
    defs = extract.load_defs([d for d in (data / folder / 'Defs' for folder in rw.DLC_FOLDER.values()) if d.is_dir()])
    source, texts = {}, {}
    for _set_id, set_source, set_texts in sets():
        source.update(set_source)
        texts.update((k, r['uk']) for k, r in set_texts.items())
    for pack_path, answer_path in answers:
        answer = pack.read_answer(answer_path)
        for item in pack.full(pack_path):
            for key in item['keys'] if item['n'] in answer else ():
                texts[key] = answer[item['n']][0]
    lists, rule_lists = {}, {}
    for key, row in source.items():
        parts = key.split('|')
        if parts[1] == 'str' and key in texts:
            lists.setdefault(parts[2].partition('#')[0], []).extend(texts[key].split('\n'))
        elif parts[1] == 'def' and row['kind'] == 'list' and not key.partition('#')[0].endswith('rulesFiles'):
            rule_lists.setdefault((parts[2], parts[3].split('.')[0]), []).append(key)
    rules, seen, queue = [], set(), list(names)
    while queue:
        name = queue.pop(0)
        if name in seen:
            continue
        seen.add(name)
        def_type, _, def_name = name.rpartition(':')
        def_type = def_type or 'RulePackDef'
        node = defs.get((def_type, def_name))
        if node is None:
            sys.exit('no such def: %s' % name)
        for li in node.iter('include'):
            queue += [(i.text or '').strip() for i in li.findall('li')]
        for li in node.findall('./rulePack/rulesFiles/li'):
            keyword, _, file = (li.text or '').partition('->')
            rules += ['%s->%s' % (keyword, word) for word in lists.get(file.strip(), []) if word.strip()]
        for key in sorted(rule_lists.get((def_type, def_name), []), key=lambda k: (k.partition('#')[0], int(k.partition('#')[2] or 0))):
            rules += texts.get(key, source[key]['en']).split('\n')
    return parse(rules)


def case_table(answers=()):
    texts, table = {}, {}
    for _set_id, _source, set_texts in reversed(sets()):
        texts.update(set_texts)
    lists = [row['uk'] for row in texts.values()]
    for pack_path, answer_path in answers:
        for uk, forms in pack.read_answer(answer_path).values():
            lists.append(uk)
            if forms:
                table[uk.lower()] = [f.strip() for f in forms.split(':', 1)[1].split('|')[0].split(';')]
    for key, row in texts.items():
        if key.endswith('=forms') and key[:-6] in texts:
            halves = row['uk'].split(':', 1)[1].split('|')
            table[texts[key[:-6]]['uk'].lower()] = [f.strip() for f in halves[0].split(';')]
            if len(halves) == 2:
                plural = [f.strip() for f in halves[1].split(';')]
                table.setdefault(plural[0].lower(), plural)
    for text in lists:
        for spec in rw.FORMS_RULE.findall(text) if 'uk_forms' in text else ():
            _gender, singular, plural = check.parse_forms(spec)
            table.setdefault(singular[0].lower(), singular)
            if plural:
                table.setdefault(plural[0].lower(), plural)
    return table


def main():
    args, answers, constants, count, plain = sys.argv[1:], [], dict(CONSTANTS), 15, []
    while args:
        a = args.pop(0)
        if a == '--with':
            answers.append((args.pop(0), args.pop(0)))
        elif a == '-n':
            count = int(args.pop(0))
        elif a == '-c':
            name, _, value = args.pop(0).partition('=')
            constants[name] = value
        else:
            plain.append(a)
    if not plain:
        sys.exit(__doc__)
    rules = load_rules(plain[0].split(','), answers)
    keyword = plain[1] if len(plain) > 1 else 'r_logentry'
    grammar = Grammar(rules, constants, case_table(answers), random.Random())
    for text in dict.fromkeys(grammar.say(keyword) for _ in range(count)):
        print('-', text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
