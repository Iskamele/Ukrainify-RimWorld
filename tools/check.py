# -*- coding: utf-8 -*-
"""Check translation/texts/*.tsv against local/source/*.tsv.

Errors (exit 1): placeholders, grammar symbols, markup or line breaks that differ
from the English; list rules whose keywords differ; a label without its
declension forms; forms that do not parse; a key the game does not have.
Stale rows (translated from English that has since changed) are counted, not
errors: the build leaves them out.

Forms of a label, in the row "<key>=forms":

    <gender>: n; g; d; a; i; l | n; g; d; a; i; l

gender is ч, ж, с or мн; six singular cases, then, optionally, six plural ones.

Usage:
    python3 tools/check.py [-v]
"""
import re
import sys
from collections import Counter

import rw

GENDERS = ('ч', 'ж', 'с', 'мн')
SIMPLE = re.compile(r'\{([A-Za-z0-9_]+(?::[A-Za-z0-9_]+)?)\}')
LOOKUP = re.compile(r'\{lookup:\s*(\{[^{}]*\}|[^;{}]*?)\s*;\s*([^;{}]*?)\s*;\s*([^;{}]*?)\s*\}')
CONDITIONAL = re.compile(r'\{([A-Za-z0-9]+)_([A-Za-z0-9_]+)\s*\?')
PRONOUNS = ('pronoun', 'possessive', 'objective')
LOOKUP_TABLES = {'Case': range(0, 6), 'rules': range(1, 12)}
SYMBOL = re.compile(r'\[([A-Za-z0-9_]+)\]')
# [YES], [Guild]: a word in brackets for the reader, not a symbol of the grammar; [DATE] is one the game fills in
SHOUT = re.compile(r'\[(?!DATE\])(?:[A-Z]+|Guild)\]')
TARGET = re.compile(r'\b(Target[ABC])\b')
TAG = re.compile(r'</?(?:color|b|i|size)\b[^>]*>')
KEYWORD = re.compile(r'^\s*([A-Za-z0-9_]+)(?:\([^)]*\))?\s*->', re.M)
CONDITIONS = re.compile(r'^\s*[A-Za-z0-9_]+\(([^)]*)\)\s*->', re.M)
HELPER = 'uk_'  # a translator's own rule in a list: uk_name->...


def parse_forms(spec):
    """'ж: 6 forms | 6 forms' -> (gender, singular, plural); ValueError if malformed"""
    if ':' not in spec:
        raise ValueError('forms need a gender first: "%s"' % spec)
    gender, rest = spec.split(':', 1)
    gender = gender.strip()
    if gender not in GENDERS:
        raise ValueError('unknown gender "%s" (one of %s)' % (gender, ', '.join(GENDERS)))
    halves = rest.split('|')
    if len(halves) > 2:
        raise ValueError('more than one "|" in forms')
    singular = [f.strip() for f in halves[0].split(';')]
    plural = [f.strip() for f in halves[1].split(';')] if len(halves) == 2 else []
    for name, forms in (('singular', singular), ('plural', plural)):
        if forms and (len(forms) != 6 or not all(forms)):
            raise ValueError('%s needs 6 non-empty forms, got %d' % (name, len(forms)))
    return gender, singular, plural


def tags(s):
    """markup tags by name, attributes dropped: <color=#fff> counts as <color"""
    return Counter(t.split('=')[0].rstrip('>') for t in TAG.findall(s))


def breaks(s, kind):
    """line breaks, written \\n or real: the game shows them alike; in a list a real one parts the items"""
    return s.count('\\n') + (0 if kind == 'list' else s.count('\n'))


CODE = re.compile(r'\{[^{}]*\{[^{}]*\}[^{}]*\}|\{[^{}]*\}|\[[^\]]*\]|<[^>]*>|\\n')
RULE_HEAD = re.compile(r'^\s*\w+(?:\([^)]*\))?\s*->', re.M)
LATIN = re.compile(r'(?<![\w$./])[A-Za-z]+(?!\w)')
LATIN_ALLOWED = {'Shift', 'Alt', 'Ctrl', 'http', 'def'}


def stray_latin(en, uk):
    """Latin words of the translation that the English does not have: a lost placeholder, a typo"""
    found = set(LATIN.findall(RULE_HEAD.sub(' ', CODE.sub(' ', uk))))
    known = {word.lower() for word in re.findall(r'[A-Za-z]+', en.replace('\\n', ' '))}
    return {word for word in found if word.lower() not in known} - LATIN_ALLOWED


def conditions(s):
    """the conditions of the rules, chances (p=2) and priorities aside"""
    found = {c.strip() for group in CONDITIONS.findall(s) for c in group.split(',')}
    return {c for c in found if not re.match(r'(p|priority)\s*=[^=]', c)}


def check_row(en, uk, kind='text'):
    """a list of problems of one translation against its English"""
    problems = []
    if not uk.strip():
        return ['empty translation']
    conditionals = CONDITIONAL.findall(uk)
    for name, pattern in (('placeholders', SIMPLE), ('symbols', SYMBOL), ('job targets', TARGET)):
        want, got = set(pattern.findall(en if kind == 'list' else SHOUT.sub('', en))), set(pattern.findall(uk))
        if kind != 'list':  # a tag of the author, [ACME], may stay as it is
            got -= set(pattern.findall(en)) - want
        if kind == 'keyed' and name == 'symbols':  # in the interface a word in brackets is text: only [PAWN_x] is a symbol
            want, got = {w for w in want if '_' in w}, {w for w in got if '_' in w}
        if kind == 'list' and name == 'symbols':
            got -= {k for k in KEYWORD.findall(uk) if k.startswith(HELPER)}
        # a pronoun may be left out: Ukrainian uses a reflexive, {X_gender ? ... : ...} or nothing
        missing = {w for w in want - got if w.rsplit('_', 1)[-1] not in PRONOUNS}
        if missing:
            problems.append('%s missing: %s' % (name, ', '.join(sorted(missing))))
        if got - want:
            problems.append('%s not in English: %s' % (name, ', '.join(sorted(got - want))))
    prefixes = {t.split('_', 1)[0] for t in SIMPLE.findall(en) + SYMBOL.findall(en) if '_' in t}
    for prefix, field in conditionals:
        if field != 'gender':
            problems.append('unknown condition {%s_%s ?}: only _gender' % (prefix, field))
        elif prefix not in prefixes:
            problems.append('{%s_gender ?}: %s is not in the English' % (prefix, prefix))
    if uk.count('{lookup:') != len(LOOKUP.findall(uk)):
        problems.append('malformed {lookup: word; table; index}')
    for _word, table, index in LOOKUP.findall(uk):
        if table not in LOOKUP_TABLES:
            problems.append('unknown lookup table "%s" (one of %s)' % (table, ', '.join(LOOKUP_TABLES)))
        elif not index.isdigit() or int(index) not in LOOKUP_TABLES[table]:
            problems.append('lookup %s index %s out of range' % (table, index))
    latin = stray_latin(en, uk)
    if latin:
        problems.append('Latin not in the English: %s' % ', '.join(sorted(latin)))
    if tags(en) != tags(uk):
        problems.append('markup differs from English')
    want, got = breaks(en, kind), breaks(uk, kind)
    if want != got:
        problems.append('line breaks (\\n): English %d, translation %d' % (want, got))
    if kind == 'list':
        for spec in rw.FORMS_RULE.findall(uk):
            try:
                parse_forms(spec)
            except ValueError as e:
                problems.append('uk_forms: %s' % e)
        want = set(KEYWORD.findall(en))
        got = {k for k in KEYWORD.findall(uk) if not k.startswith(HELPER)}
        if want != got:
            problems.append('rule keywords differ: missing %s, not in English %s' % (sorted(want - got), sorted(got - want)))
        want, got = conditions(en), conditions(uk)
        if want != got:
            problems.append('rule conditions differ: missing %s, not in English %s' % (sorted(want - got), sorted(got - want)))
    return problems


# IdeoDescriptionUtility resolves their rules twice, the second time without the genders
STORY_TYPES = {'MemeDef', 'IdeoStoryPatternDef'}


# the game (or a common mod) puts these through string.Format, which knows {0} and throws on
# {lookup: ...} and {X_gender ? ...}; a raid whose letter throws starts again on every tick
PLAIN_FORMAT = re.compile(
    r'ArrivalModeDef\|.*\.text(?:Enemy|Friendly)$|\.baseInspectLine$|\.ingestCommandString$'
    r'|\.formatString(?:Unfinalized)?$|\.discoverLetter(?:Label|Text)$|\|HerdMigration\.letter(?:Label|Text)$'
    r'|\|keyed\|(?:AlertHeatstrokeDesc|AlertEmergingPitGateDesc)$')
NUMBERED = re.compile(r'\{\d+(?::[^{}]*)?\}')


def row_type(key):
    """the def type of a key, or '' """
    parts = key.split('|')
    return parts[2] if len(parts) > 3 and parts[1] == 'def' else ''


def check_set(texts, source):
    """(errors, stale keys) of one set"""
    errors, stale = [], []
    for key in sorted(texts):
        row = texts[key]
        base, is_forms = (key[:-len('=forms')], True) if key.endswith('=forms') else (key, False)
        src = source.get(base)
        if src is None:
            errors.append('%s: no such key in the game' % key)
            continue
        if row.get('src') != src['src']:
            stale.append(key)
            continue
        if is_forms:
            try:
                parse_forms(row['uk'])
            except ValueError as e:
                errors.append('%s: %s' % (key, e))
            continue
        if row_type(base) in STORY_TYPES and CONDITIONAL.search(row['uk']):
            errors.append('%s: {X_gender ? } crashes the game in the story of a religion' % key)
        if PLAIN_FORMAT.search(base) and re.search(r'[{}]', NUMBERED.sub('', row['uk'])):
            errors.append('%s: only {0}, {1} here: string.Format throws on anything else in braces' % key)
        errors += ['%s: %s' % (key, p) for p in check_row(src['en'], row['uk'], src.get('kind', 'text'))]
        if src.get('kind') == 'label' and rw.needs_forms(base) and base + '=forms' not in texts:
            errors.append('%s: a label needs its forms (row %s=forms)' % (key, base))
    return errors, stale


def main():
    verbose = '-v' in sys.argv
    total_errors = 0
    for set_id in rw.SETS:
        texts_path = rw.TRANSLATION / 'texts' / ('%s.tsv' % set_id)
        if not texts_path.exists():
            continue
        source = rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % set_id))
        texts = rw.read_tsv(texts_path)
        errors, stale = check_set(texts, source)
        total_errors += len(errors)
        translated = sum(1 for k in texts if not k.endswith('=forms'))
        approved = sum(1 for k, r in texts.items() if not k.endswith('=forms') and r.get('status') == 'approved')
        print('%-9s %6d of %6d translated, %6d approved, %4d stale, %4d errors'
              % (set_id, translated, len(source), approved, len(stale), len(errors)))
        if verbose:
            for e in errors:
                print('  ' + e)
    return 1 if total_errors else 0


if __name__ == '__main__':
    sys.exit(main())
