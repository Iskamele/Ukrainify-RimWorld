# -*- coding: utf-8 -*-
"""Where each glossary term comes from: translation/glossary/origins.tsv.

Prima keeps one flat glossary per project. This table says for every term which set
it belongs to, so that the terms can be sorted once Prima has scopes: `origin` is the
first set whose English has the term (core, then the DLC, then the mods), `sets` all of
them with the number of strings; `how` is "name" when a name of that set is the term itself.

Usage:
    python3 tools/origins.py
"""
import json
import re
import sys

import pack
import rw

COLUMNS = ['uk', 'origin', 'how', 'sets']


def origins(terms, sources):
    """{English term: {uk, origin, how, sets}}; sources is {set: {key: row}} in order of precedence"""
    counts = {t['en']: {} for t in terms}
    names = {t['en']: {} for t in terms}
    patterns = {t['en']: re.compile(r'(?<![\w-])' + re.escape(t['en'].lower()) + r'(?:e?s)?(?![\w-])') for t in terms}
    for set_id, source in sources.items():
        lines = [row['en'].lower() for row in source.values()]
        whole = {row['en'].strip().lower() for key, row in source.items() if pack.is_name(key)}
        blob = '\0'.join(lines)
        for en, pattern in patterns.items():
            if en.lower() in whole:
                names[en][set_id] = True
            if en.lower() in blob:
                hits = {blob.count('\0', 0, m.start()) for m in pattern.finditer(blob)} if blob.count(en.lower()) < 200 else pattern.findall(blob)
                if hits:
                    counts[en][set_id] = len(hits)
    out = {}
    for t in terms:
        en = t['en']
        first = next(iter(names[en]), None) or next(iter(counts[en]), '')
        out[en] = {'uk': t['uk'], 'origin': first, 'how': 'name' if first in names[en] else 'text' if first else '',
                   'sets': ', '.join('%s %d' % kv for kv in counts[en].items())}
    return out


def main():
    terms = json.loads(pack.GLOSSARY.read_text(encoding='utf-8'))
    sources = {s: rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % s)) for s in rw.SETS
               if (rw.LOCAL / 'source' / ('%s.tsv' % s)).exists()}
    table = origins(terms, sources)
    rw.write_tsv(rw.TRANSLATION / 'glossary' / 'origins.tsv', table, COLUMNS)
    tally = {}
    for row in table.values():
        tally[row['origin'] or '(none)'] = tally.get(row['origin'] or '(none)', 0) + 1
    print(', '.join('%s %d' % kv for kv in sorted(tally.items(), key=lambda kv: -kv[1])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
