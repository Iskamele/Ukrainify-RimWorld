# -*- coding: utf-8 -*-
"""Work packs for translators: untranslated strings in, a checked batch out.

    pack.py make <set> <context,...> names|texts <name> [parts]
        local/packs/<name>[-N].json: `items` (n, en, one example key, how many
        strings share the English), `terms` (the glossary entries that occur,
        from translation/glossary/prima.json) and `names`: how the names in them are
        already translated. Equal English is asked once. A context may be narrowed
        to fields: BackstoryDef:title takes title, titleShort and their female
        ones. A title shows the start of its description (`about`), a description
        its translated titles (`title`). RulePackDef@Combat_ takes the defs whose
        names start so. A word list is a context too: Words/Nouns/Animals.

    pack.py lint <pack.json> <answer.tsv>
        The answer: n<TAB>translation[<TAB>forms], line breaks as in the pack.
        Forms as in check.py. Exit 1 and a list when something is wrong.

    pack.py reuse <set>
        A batch for a DLC: strings whose English stands in the same field of the same
        def type in core, where it has exactly one translation.

    pack.py batch <pack.json> <answer.tsv> ...
        The answers spread to every string, as a batch for merge.py.

    pack.py fill <set>
        local/prima/<set>-filled.csv: the whole table with every translation of
        translation/texts, for a Prima import (which fills empty strings only).
"""
import csv
import json
import re
import sys
from pathlib import Path

import check
import rw
from extract import LABEL_FIELDS

NAME_FIELDS = LABEL_FIELDS | {'stuffAdjective', 'meatLabel', 'labelNoLocation', 'fuelLabel'}
PACKS = rw.LOCAL / 'packs'
GLOSSARY = rw.TRANSLATION / 'glossary' / 'prima.json'


def is_name(key):
    return ('|def|' in key and key.rsplit('.', 1)[-1] in NAME_FIELDS) or '|str|Words/Nouns/' in key


def wanted(key, context, contexts):
    """contexts: "Type", "Type:field prefix" or "Type@def name prefix" """
    name, field = key.rsplit('|', 1)[-1], key.rsplit('.', 1)[-1]
    for c in contexts:
        wanted_type, sign, prefix = re.match(r'([^:@]*)([:@]?)(.*)$', c).groups()
        if context == wanted_type and (name if sign == '@' else field).startswith(prefix):
            return True
    return False


def group(source, texts, contexts, names):
    """untranslated strings of the contexts, one item per distinct English"""
    items = {}
    for key in sorted(source):
        row = source[key]
        if wanted(key, row['context'], contexts) and is_name(key) == names and key not in texts and row['en'].strip():
            field = key.rsplit('.', 1)[-1]
            # deer, deer; programmer, programmer; the pieces of a xenotype's name: a prefix is no suffix
            # "cannibal" of a religion is a noun for the member, an adjective for the rest
            apart = (field.endswith('Plural'), 'Female' in field, ''.join(re.findall(r'\.(\w+)Symbols\.', key)),
                     field if '.symbolPacks.' in key else '')
            items.setdefault((row['en'], row['kind'] == 'list', apart), []).append(key)
    return [{'n': str(n), 'en': en, 'keys': keys, 'name': names, 'forms': names and any(map(rw.needs_forms, keys)),
             'kind': 'list' if is_list else 'keyed' if all(source[k]['kind'] == 'keyed' for k in keys) else 'text'}
            for n, ((en, is_list, _apart), keys) in enumerate(items.items(), 1)]


def siblings(item, source, texts):
    """what the translator has to see besides the string itself: a backstory's other half, a word's lists"""
    if '|str|' in item['keys'][0]:
        files = sorted({key.split('|')[2] for key in item['keys']})
        return {'files': files} if len(files) > 1 else {}
    base, _, field = item['keys'][0].rpartition('.')
    if field == 'title' and base + '.description' in source:
        return {'about': source[base + '.description']['en'][:250]}
    if field == 'description':
        titles = [texts[k]['uk'] for k in (base + '.title', base + '.titleFemale') if k in texts]
        return {'title': ' / '.join(titles)} if titles else {}
    return {}


def reuse(source, texts, core, core_texts):
    """batch lines for the strings core has already, in the same def type and field"""
    place = lambda key, row: (row['en'], row['context'], row['kind'], re.split(r'[.|]', key)[-1])
    known = {}
    for key, row in core.items():
        if key in core_texts:
            known.setdefault(place(key, row), set()).add((core_texts[key]['uk'], core_texts.get(key + '=forms', {}).get('uk', '')))
    out = []
    for key in sorted(source):
        found = known.get(place(key, source[key]), ())
        if key in texts or len(found) != 1 or source[key]['context'] == 'BackstoryDef':  # a title follows its story
            continue
        (uk, forms), src = next(iter(found)), source[key]['src']
        out.append('%s\t%s\t%s' % (key, rw.esc(uk), src))
        if forms:
            out.append('%s=forms\t%s\t%s' % (key, forms, src))
    return out


def occurs(word, corpus):
    # the plain search first: it is much faster, and most names are not there
    return word.lower() in corpus and re.search(r'(?<![\w-])' + re.escape(word.lower()) + r'(?:e?s)?(?![\w-])', corpus) is not None


def known_names(source, texts, items):
    """{English name: translation} for the translated names that occur in the items"""
    corpus = '\n'.join(i['en'] for i in items).lower()
    known = {}
    for key, row in texts.items():
        if is_name(key) and key in source and len(source[key]['en']) > 2:
            known.setdefault(source[key]['en'], row['uk'])
    return {en: uk for en, uk in sorted(known.items()) if occurs(en, corpus)}


def lint(items, answer):
    problems, by_n = [], {i['n']: i for i in items}
    for n in answer:
        if n not in by_n:
            problems.append('%s: no such item' % n)
    for n, item in by_n.items():
        if n not in answer:
            problems.append('%s: missing (%s)' % (n, item['en'][:50]))
            continue
        uk, forms = answer[n]
        problems += ['%s: %s' % (n, p) for p in check.check_row(item['en'], uk, item['kind'])]
        if not item['forms'] and not forms:
            continue
        try:
            _gender, singular, _plural = check.parse_forms(forms)
            if singular[0].lower() != uk.strip().lower():
                problems.append('%s: first form "%s" is not the translation "%s"' % (n, singular[0], uk))
        except ValueError as e:
            problems.append('%s: %s' % (n, e))
    return problems


def spread(items, answer, source):
    out = []
    for item in items:
        if item['n'] not in answer:
            continue
        uk, forms = answer[item['n']]
        if item['kind'] != 'list':
            en = item['en']  # the answer is read without the spaces at its ends
            uk = en[:len(en) - len(en.lstrip(' '))] + uk.strip(' ') + en[len(en.rstrip(' ')):]
        for key in item['keys']:
            out.append('%s\t%s\t%s' % (key, rw.esc(uk), source[key]['src']))
            if forms:
                out.append('%s=forms\t%s\t%s' % (key, forms, source[key]['src']))
    return out


def read_answer(path):
    answer = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        if line.strip():
            cells = [c.strip() for c in line.split('\t')] + ['', '']
            # the pack shows a real line break as ⏎; \n stays the game's two characters
            answer[cells[0]] = (cells[1].replace('⏎', '\n'), cells[2])
    return answer


def terms_for(terms, set_id, corpus):
    """the glossary entries that occur; a term of a mod (`set`) only in that mod"""
    return [t for t in terms if t.get('set', set_id) == set_id and occurs(t['en'], corpus)]


def write_pack(path, items, names, source, texts):
    corpus = '\n'.join(i['en'] for i in items).lower()
    terms = terms_for(json.loads(GLOSSARY.read_text(encoding='utf-8')), items[0]['keys'][0].split('|', 1)[0], corpus)
    line = lambda x: json.dumps(x, ensure_ascii=False)
    shown = [dict({'n': i['n'], 'en': i['en'].replace('\n', '⏎'), 'key': i['keys'][0].split('|', 2)[2]},
                  **siblings(i, source, texts),
                  **({'strings': len(i['keys'])} if len(i['keys']) > 1 else {}),
                  **({'forms': False} if i['name'] and not i['forms'] else {})) for i in items]
    path.parent.mkdir(parents=True, exist_ok=True)
    text = '{"terms":[\n%s\n],\n"names":[\n%s\n],\n"items":[\n%s\n]}\n' % (
        ',\n'.join(map(line, terms)), ',\n'.join(line(list(p)) for p in names.items()), ',\n'.join(map(line, shown)))
    path.write_text(text, encoding='utf-8')
    path.with_suffix('.full').write_text(json.dumps(items, ensure_ascii=False), encoding='utf-8')
    print('%s: %d items, %d terms, %d names, %d characters' % (path, len(items), len(terms), len(names), len(text)))


def load(set_id):
    texts = rw.TRANSLATION / 'texts' / ('%s.tsv' % set_id)
    return rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % set_id)), rw.read_tsv(texts) if texts.exists() else {}


def load_with_core(set_id):
    """as load, with core behind a DLC, the whole game behind a mod: for the names a translator has to know"""
    source, texts = load(set_id)
    if set_id == 'core':
        return source, texts
    # the set itself first: known_names keeps the first translation it meets
    behind = ['core'] if set_id in rw.GAME_SETS else list(rw.GAME_SETS)
    for other in behind:
        other_source, other_texts = load(other)
        source, texts = {**source, **other_source}, {**texts, **other_texts}
    return source, texts


def full(pack_path):
    return json.loads(Path(pack_path).with_suffix('.full').read_text(encoding='utf-8'))


def main():
    args = sys.argv[1:]
    if args[:1] == ['make'] and len(args) in (5, 6):
        source, texts = load(args[1])
        all_source, all_texts = load_with_core(args[1])
        items = group(source, texts, args[2].split(','), args[3] == 'names')
        total, parts = sum(len(i['en']) + 60 for i in items), int(args[5]) if len(args) == 6 else 1
        chunks, size = [[]], 0
        for item in items:
            if size > total / parts and len(chunks) < parts:
                chunks.append([])
                size = 0
            chunks[-1].append(item)
            size += len(item['en']) + 60
        for n, chunk in enumerate(chunks, 1):
            name = args[4] if parts == 1 else '%s-%d' % (args[4], n)
            write_pack(PACKS / (name + '.json'), chunk, known_names(all_source, all_texts, chunk), source, texts)
        return 0
    if args[:1] == ['lint'] and len(args) == 3:
        items = full(args[1])
        problems = lint(items, read_answer(args[2]))
        print('\n'.join(problems) or 'OK: %d items' % len(items))
        return 1 if problems else 0
    if args[:1] == ['batch'] and len(args) >= 3:
        for pack_path, answer in zip(args[1::2], args[2::2]):
            items = full(pack_path)
            source, _texts = load(items[0]['keys'][0].split('|', 1)[0])
            print('\n'.join(spread(items, read_answer(answer), source)))
        return 0
    if args[:1] == ['reuse'] and len(args) == 2:
        print('\n'.join(reuse(*load(args[1]), *load('core'))))
        return 0
    if args[:1] == ['fill'] and len(args) == 2:
        source, texts = load(args[1])
        path = rw.LOCAL / 'prima' / ('%s-filled.csv' % args[1])
        with open(path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(['key', 'context', 'source', 'forms', 'src', 'translation'])
            for key in sorted(source):
                row, value = source[key], lambda k: texts.get(k, {}).get('uk', '')
                writer.writerow([key, row['context'], row['en'], value(key + '=forms'), row['src'], value(key)])
        print(path)
        return 0
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main())
