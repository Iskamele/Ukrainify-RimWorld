# -*- coding: utf-8 -*-
"""Show the religions the game would make up: say.py for memes, planets and stories.

    ideo.py story [-n 6] [-m Cannibal,Raider] [-s TheistFounder] [-p Boccocarro] [--with <pack.json> <answer.tsv>]...
    ideo.py names [-n 12] [-m ...] [--with ...]...

story: a random structure, memes, planet and story pattern, put together segment by
segment as IdeoDescriptionUtility does. names: names of the religion, its leader,
roles, rituals, buildings, relics, deity. -m, -s, -p fix the memes, the pattern, the
planet. Translated rules come from the answers and translation/texts, the rest stays
English. ‹x› is a symbol nobody defines.
"""
import functools
import random
import re
import sys

import extract
import pack
import rw
import say

PATTERNS = {
    'TheistMyth': ('creation', 'episode', 'episode'), 'TheistFounder': ('intro', 'conflict', 'founderJoin', 'victory'),
    'IdeologicalFounder': ('setup', 'story', 'story'), 'IdeologicalLesson': ('lessonIntro', 'lesson', 'lessonReinforcement'),
    'ArchistDescription': ('archistBasis', 'archistFact', 'archistProphecy'),
    'AnimistDescription': ('animistBasis', 'animistFact', 'animistProphecy')}
STRUCTURES = {'TheistMyth': 'Structure_TheistAbstract', 'TheistFounder': 'Structure_TheistEmbodied',
              'IdeologicalFounder': 'Structure_Ideological', 'IdeologicalLesson': 'Structure_Ideological',
              'ArchistDescription': 'Structure_Archist', 'AnimistDescription': 'Structure_Animist'}
NAMERS = [('NamerIdeoGlobal', 'r_ideoName'), ('NamerIdeoGlobal', 'r_memberName'), ('NamerIdeoGlobal', 'r_ideoAdjective'),
          ('LeaderTitleMaker_GlobalStructure,LeaderTitleMaker_GenericContent', 'r_leaderTitle'),
          ('NamerRoleMoralist', 'r_roleName'), ('NamerRoleShooter', 'r_roleName'), ('NamerRoleMedicalSpecialist', 'r_roleName'),
          ('NamerRitualFestival,NamerFestivalGlobal', 'r_ritualName'), ('NamerRitualFuneral', 'r_ritualName'), ('NamerRitualSacrifice', 'r_ritualName'),
          ('NamerAltar', 'r_ideoBuildingName'), ('NamerIdeogram', 'r_ideoBuildingName'), ('NamerIdeoRelic', 'r_ideoRelicName')]


# say.py reads the game's defs and the tables anew for every list of rules; here there are dozens
_defs = functools.lru_cache(None)(lambda dirs: LOAD_DEFS(list(dirs)))
LOAD_DEFS, extract.load_defs = extract.load_defs, lambda dirs: _defs(tuple(dirs))
say.sets = functools.lru_cache(None)(say.sets)


def texts_with(answers):
    """{key: Ukrainian, or English while there is none} of every set that has memes"""
    out = {}
    for _set_id, source, texts in say.sets():
        out.update((k, texts[k]['uk'] if k in texts else r['en']) for k, r in source.items())
    for pack_path, answer_path in answers:
        answer = pack.read_answer(answer_path)
        for item in pack.full(pack_path):
            out.update((k, answer[item['n']][0]) for k in item['keys'] if item['n'] in answer)
    return out


def symbols(texts, meme):
    """the symbol packs of a meme: [{theme, adjective, member, ideoName}]"""
    packs = {}
    for key, uk in texts.items():
        m = re.search(r'\|MemeDef\|%s\.symbolPacks\.(\d+)\.(\w+)$' % re.escape(meme), key)
        if m:
            packs.setdefault(m[1], {})[m[2]] = uk
    return list(packs.values())


def main():
    args, answers, given, count, mode = sys.argv[1:], [], {}, 0, ''
    while args:
        a = args.pop(0)
        if a == '--with':
            answers.append((args.pop(0), args.pop(0)))
        elif a in ('-n', '-m', '-s', '-p'):
            given[a] = args.pop(0)
        else:
            mode = a
    if mode not in ('story', 'names'):
        sys.exit(__doc__)
    rng, texts, case = random.Random(), texts_with(answers), say.case_table(answers)
    find = lambda def_type: sorted({k.split('|')[3].split('.')[0] for k in texts if '|def|%s|' % def_type in k})
    memes = [m for m in find('MemeDef') if not m.startswith('Structure_') and symbols(texts, m)]
    for _ in range(int(given.get('-n', 6 if mode == 'story' else 3))):
        pattern = given.get('-s') or rng.choice(list(PATTERNS))
        chosen = given['-m'].split(',') if '-m' in given else rng.sample(memes, 2)
        place = given.get('-p') or rng.choice(find('PlaceDef'))
        structure = STRUCTURES[pattern]
        theme = rng.choice([p for m in chosen + [structure] for p in symbols(texts, m)] or [{}])
        member = theme.get('member', '‹member›')
        table = case.get(member.lower())
        plural = next((v[0] for spec in texts.values() if 'uk_forms' in spec for f in rw.FORMS_RULE.findall(spec)
                       for g, s, v in [say.check.parse_forms(f)] if v and s[0].lower() == member.lower()), None)
        he = rng.random() < 0.5
        god_he = rng.random() < 0.5
        constants = dict(say.CONSTANTS, **{
            'memberName': member, 'memberNamePlural': plural or member + '‹pl›', 'adjective': theme.get('adjective', ''),
            'packTheme': theme.get('theme', ''), 'packAdjective': theme.get('adjective', ''), 'packMember': member,
            'packIdeoName': theme.get('ideoName') or theme.get('theme', ''), 'packIdeoNameStructure': theme.get('ideoName') or theme.get('theme', ''),
            'chosenTheme': theme.get('theme', ''), 'chosenAdjective': theme.get('adjective', ''), 'chosenIdeoName': theme.get('theme', ''),
            'keyDeity': 'Ерун', 'deity0_name': 'Ерун' if god_he else 'Мавілла', 'deity0_gender': 'Male' if god_he else 'Female',
            'deity0_type': 'бог полювання', 'founder_nameFull': 'Тарас' if he else 'Марія', 'founder_label': 'Тарас' if he else 'Марія',
            'founder_gender': 'Male' if he else 'Female', 'foeLeader_gender': 'Male', 'believer_nameFull': 'Остап', 'believer_gender': 'Male',
            'relic0_name': 'Зоретлум', 'relic1_name': 'Кровоклик', 'relic0_thingDef_label': 'довгий меч', 'thingLabel': 'довгий меч',
            'animal0_thingDef_label': 'вовк', 'animal1_thingDef_label': 'кіт', 'animal2_thingDef_label': 'корова',
            'ritual0_name': 'Криваве свято', 'altar0_name': 'Вівтар крові', 'altarRoomLabel': texts.get('ideology|def|MemeDef|%s.worshipRoomLabel' % structure, 'храм'),
            'leaderTitle': 'верховний провидець'})
        for who, male in (('founder', he), ('deity0', god_he), ('foeLeader', True), ('believer', True)):
            constants.update({who + '_pronoun': 'він' if male else 'вона', who + '_possessive': 'його' if male else 'її',
                              who + '_objective': 'його' if male else 'її'})
        names = ['MemeDef:' + m for m in chosen + [structure]] + ['PlaceDef:' + place]
        head = '%s, %s, %s' % (pattern, '+'.join(chosen), place)
        if mode == 'names':
            print('#', '+'.join(chosen), place, '|', theme)
            for defs, root in NAMERS:
                grammar = say.Grammar(say.load_rules(defs.split(',') + ['NamerIdeoBuilding', 'CultureSpacer', 'PlaceMakerCommon'] + names, answers), constants, case, rng)
                print('  %s: %s' % (root[2:] + '/' + defs.split(',')[0][5:], '; '.join(dict.fromkeys(grammar.say(root) for _ in range(6)))))
            continue
        rules = say.load_rules(['IdeoStoryPatternDef:' + pattern, 'PlaceMakerCommon'] + names, answers)
        # segments tagged with a meme go first
        rules = [(k, c, w * (6 if any('meme_' in x for x in c) else 1), p, t) for k, c, w, p, t in rules]
        grammar = say.Grammar(rules, constants, case, rng)
        for pinned in ('foeSoldiers', 'foeLeader', 'memeConcept'):
            source = pinned if pinned == 'memeConcept' else 'place_' + pinned
            if pinned != 'memeConcept':
                constants[pinned] = grammar.symbol(source, 0)
        for name in ('attributionSource', 'memeConference', 'memeHyphenPrefix'):
            constants[name + '_titleCase'] = grammar.say(name) if any(r[0] == name for r in rules) else ''
        parts = [grammar.say(segment) for segment in PATTERNS[pattern]]
        if pattern == 'IdeologicalLesson':
            parts[1] = parts[1][:1].lower() + parts[1][1:]
            parts = ['«%s %s. %s»' % tuple(parts), '-', grammar.say('lessonAttribution')]
        print('# %s\n%s\n' % (head, ' '.join(parts)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
