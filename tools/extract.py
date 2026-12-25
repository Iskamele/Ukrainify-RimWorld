# -*- coding: utf-8 -*-
"""Extract the keys and English text of Core and every DLC into local/source/.

The key inventory is the official Ukrainian .tar of each package: every Keyed
and DefInjected key the game knows for Ukrainian. The English comes from the
game itself: Keyed from Languages/English/Keyed, DefInjected by resolving the
key's path against the Defs (with ParentName inheritance). Where a path does
not resolve, the tar's <!-- EN: ... --> comment is used and the row says so
(en_from=comment). Female backstory titles missing from the tar are added with
the English of the masculine ones, names of gods missing from it from the Defs
(en_from=derived). The official Ukrainian text itself is never read.

Word lists (Languages/English/Strings) are added by word_lists().

A mod has no official translation to list its keys. The game lists them: a build with
UKRAINIFY_DUMP writes local/dump/<packageId>.tsv, and mod_rows() reads it (en_from=game).

Output, one file per set: local/source/<set>.tsv with the columns
key, src, en, en_from, kind, context, weight. kind is keyed, label, text or list
(a full-list injection such as rulesStrings, items joined by line breaks).

Usage:
    python3 tools/extract.py [set ...]
"""
import copy
import re
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

import rw

COLUMNS = ['src', 'en', 'en_from', 'kind', 'context', 'weight']
LABEL_FIELDS = {'label', 'labelShort', 'labelPlural', 'labelNoun', 'pawnLabel',
                'labelMale', 'labelFemale', 'labelFemalePlural', 'labelMalePlural',
                'customLabel', 'pawnsPlural', 'pawnSingular'}
HANDLE_FIELDS = ('label', 'customLabel', 'def', 'defName', 'compClass', 'hediff', 'thought', 'skill', 'stat')


def parse_xml(data):
    """an XML tree with comments kept"""
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    parser.feed(data)
    return parser.close()


def items(node):
    return [c for c in node if c.tag == 'li']


def merge(parent, child):
    """child over a copy of parent, as RimWorld's XML inheritance does for text"""
    out = copy.deepcopy(parent)
    out.attrib.pop('Abstract', None)
    out.attrib.pop('Name', None)
    out.attrib.update({k: v for k, v in child.attrib.items() if k not in ('Abstract',)})
    for c in child:
        if not isinstance(c.tag, str):
            continue
        same = out.find(c.tag)
        if same is None:
            out.append(copy.deepcopy(c))
        elif items(c) and c.get('Inherit', '').lower() != 'false':
            for li in items(c):
                same.append(copy.deepcopy(li))
        elif len(c) and len(same) and not items(c):
            out.remove(same)
            out.append(merge(same, c))
        else:
            out.remove(same)
            out.append(copy.deepcopy(c))
    return out


def load_defs(dirs):
    """{(DefType, defName): element} from every Defs folder, inheritance applied"""
    named, concrete = {}, []
    for d in dirs:
        for f in sorted(Path(d).rglob('*.xml')):
            try:
                root = ET.parse(f).getroot()
            except ET.ParseError:
                continue
            for el in root:
                if not isinstance(el.tag, str):
                    continue
                if el.get('Name'):
                    named[el.get('Name')] = el
                if el.get('Abstract', '').lower() != 'true':
                    concrete.append(el)

    def resolved(el, depth=0):
        parent = named.get(el.get('ParentName', ''))
        if parent is None or depth > 30:
            return el
        return merge(resolved(parent, depth + 1), el)

    defs = {}
    for el in concrete:
        name = el.findtext('defName')
        if name:
            defs[(el.tag, name.strip())] = resolved(el)
    return defs


def normalize(s):
    """a list item's handle as the game writes it: placeholders dropped, words joined by _"""
    s = re.sub(r'\{[^}]*\}', ' ', s)
    return re.sub(r'[^\w]+', '_', s.strip()).strip('_')


CLASS_HANDLES = (
    ('HediffCompProperties_', 'HediffComp_'),
    ('CompProperties_Ability', 'CompAbilityEffect_'),
    ('CompProperties_', 'Comp'),
)


def class_handles(cls):
    """the comp class a CompProperties class stands for, when XML does not name it"""
    short = cls.split('.')[-1]
    out = [short]
    for prefix, comp in CLASS_HANDLES:
        if short.startswith(prefix):
            out.append(comp + short[len(prefix):])
    return out


def handles(li):
    out = []
    for field in HANDLE_FIELDS:
        v = li.findtext(field)
        if v:
            out.append(normalize(v))
    cls = li.get('Class')
    if cls:
        out.extend(class_handles(cls))
    if li.text and li.text.strip() and not len(li):
        out.append(normalize(li.text))
    return out


def step(node, seg):
    lis = items(node)
    if lis:
        if seg.isdigit():
            i = int(seg)
            return lis[i] if i < len(lis) else None
        m = re.fullmatch(r'(.+)-(\d+)', seg)
        name, nth = (m.group(1), int(m.group(2))) if m else (seg, 0)
        found = [li for li in lis if name in handles(li)]
        if m and not found:
            found = [li for li in lis if seg in handles(li)]
            nth = 0
        return found[nth] if nth < len(found) else None
    return node.find(seg)


def text_of(node):
    lis = items(node)
    if lis:
        return '\n'.join((li.text or '').strip() for li in lis)
    if len(node):
        return None
    return (node.text or '').strip()


def resolve_def_path(defs, def_type, path):
    """the English at a DefInjected path, or None"""
    segs = path.split('.')
    node = defs.get((def_type, segs[0]))
    for seg in segs[1:]:
        if node is None:
            return None
        node = step(node, seg)
    return None if node is None else text_of(node)


def comment_english(comment):
    text = comment.text.strip()
    if text.startswith('EN:'):
        text = text[3:].strip()
    if '<li>' in text:
        return '\n'.join(m.strip() for m in re.findall(r'<li>(.*?)</li>', text, re.S))
    return text


def entries(root):
    """(key, english from the comment before it, is_list) for each element"""
    last_comment = None
    for el in root:
        if el.tag is ET.Comment:
            last_comment = el
            continue
        yield el.tag, comment_english(last_comment) if last_comment is not None else None, bool(items(el))
        last_comment = None


def kind_of(path, is_list):
    if is_list:
        return 'list'
    return 'label' if path.split('.')[-1] in LABEL_FIELDS else 'text'


def english_keyed(folder):
    out = {}
    for f in sorted((folder / 'Languages' / 'English' / 'Keyed').rglob('*.xml')):
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError:
            continue
        for el in root:
            if isinstance(el.tag, str):
                out[el.tag] = ((el.text or '').strip(), f.stem)
    return out


def ukrainian_tar(folder):
    for p in (folder / 'Languages').glob('*.tar'):
        if p.name.startswith(rw.UKRAINIAN_PREFIX):
            return p
    return None


def extract_set(set_id, data_dir):
    folder = Path(data_dir) / rw.DLC_FOLDER[set_id]
    tar_path = ukrainian_tar(folder)
    if tar_path is None:
        return {}
    def_dirs = [Path(data_dir) / 'Core' / 'Defs']
    if set_id != 'core':
        def_dirs.append(folder / 'Defs')
    defs = load_defs([d for d in def_dirs if d.is_dir()])
    keyed_en = english_keyed(folder)
    rows = {}
    with tarfile.open(tar_path) as tar:
        for member in tar.getmembers():
            parts = member.name.replace('\\', '/').split('/')
            if not member.isfile() or not member.name.endswith('.xml') or len(parts) < 2:
                continue
            section = parts[0]
            if section not in ('Keyed', 'DefInjected'):
                continue
            root = parse_xml(tar.extractfile(member).read())
            for key, comment, is_list in entries(root):
                if section == 'Keyed':
                    en, context = keyed_en.get(key, (None, Path(parts[-1]).stem))
                    full, kind = '%s|keyed|%s' % (set_id, key), 'keyed'
                else:
                    def_type = parts[1]
                    en, context = resolve_def_path(defs, def_type, key), def_type
                    full, kind = '%s|def|%s|%s' % (set_id, def_type, key), kind_of(key, is_list)
                en_from = 'source'
                if en is None or en == '':
                    en, en_from = comment, 'comment'
                if en is None:
                    continue
                rows[full] = {'src': rw.fingerprint(en), 'en': en, 'en_from': en_from,
                              'kind': kind, 'context': context}
    rows = add_deity_names(rows, defs)
    rows.update(word_lists(set_id, folder))
    return rows


LEFT_STRINGS = {'Words/Misc/Numbers_SmallRoman'}


def word_lists(set_id, folder):
    """rows of the word lists the game's grammar draws from: Languages/English/Strings

    A word of Words/ is a row of its own, <set>|str|<file>|<word>, and weight says how
    many times the file repeats it (that makes it more frequent); nouns need case
    forms. Names, syllables and invented words go as one list per file.
    """
    top, rows = folder / 'Languages' / 'English' / 'Strings', {}
    for path in sorted(top.rglob('*.txt')):
        name = path.relative_to(top).with_suffix('').as_posix()
        lines = [line.strip() for line in path.read_text(encoding='utf-8-sig').splitlines()]
        lines = [line for line in lines if line and not line.startswith('//')]
        if not lines or name in LEFT_STRINGS:
            continue
        row = lambda en, kind: {'src': rw.fingerprint(en), 'en': en, 'en_from': 'source', 'kind': kind, 'context': name}
        if name.startswith('Words/') and not name.startswith('Words/Foreign/'):
            kind = 'label' if name.startswith('Words/Nouns/') else 'text'
            for word in dict.fromkeys(lines):
                rows['%s|str|%s|%s' % (set_id, name, word)] = dict(row(word, kind), weight=str(lines.count(word)))
        else:
            rows['%s|str|%s' % (set_id, name)] = row('\n'.join(lines), 'list')
    return rows


def add_female_titles(rows):
    """a titleFemale and titleShortFemale for every backstory

    The English Defs have hardly any, so the tar knows only those its translators
    added. The game shows a woman the masculine title where the key is absent.
    """
    out = dict(rows)
    for key, row in rows.items():
        if row['context'] == 'BackstoryDef' and key.rsplit('.', 1)[-1] in ('title', 'titleShort'):
            out.setdefault(key + 'Female', dict(row, en_from='derived'))
    return out


def add_deity_names(rows, defs):
    """the names of gods whose types alone the tar knows (fixedDeityNameTypes of a MemeDef)"""
    out = dict(rows)
    for key, row in rows.items():
        if re.search(r'\.fixedDeityNameTypes\.\d+\.type$', key):
            name = key[:-len('type')] + 'name'
            en = resolve_def_path(defs, row['context'], name.split('|', 3)[3])
            if en:
                out.setdefault(name, dict(row, en=en, src=rw.fingerprint(en), en_from='derived'))
    return out


DERIVED_DEFS = re.compile(r'(Blueprint|Frame)_')  # the game names them after the thing itself
CYRILLIC = re.compile('[А-Яа-яІіЇїЄєҐґ]')


def mod_rows(set_id, lines, defs=None, skip=None, taken=()):
    """rows of a mod from what the game itself found translatable (src/Ukrainify/Dump.cs):
    kind, def type or keyed file, path or key, English

    A mod may replace a def of the game; the game has then put its own translation in, and the
    English comes from the mod's files (defs). skip = {'key': regex, 'text': regex}: what we leave in English.
    taken = keyed names of the game: a mod that redefines one must not change the word everywhere
    """
    skipped = lambda path, en: skip and (re.search(skip['key'], path) or re.search(skip['text'], en))
    rows, lists = {}, set()
    for line in lines:
        kind, context, path, en = (rw.unesc(cell) for cell in line.rstrip('\n').split('\t'))
        if kind != 'keyed' and DERIVED_DEFS.match(path) or kind == 'keyed' and path in taken or skipped(path, en):
            continue
        if CYRILLIC.search(en):
            en = resolve_def_path(defs or {}, context, path) or ''
        if kind != 'list':
            en = en.replace('\n', '\\n')
        full = '%s|keyed|%s' % (set_id, path) if kind == 'keyed' else '%s|def|%s|%s' % (set_id, context, path)
        if kind == 'list':
            lists.add(full)
        if en.strip():
            rows[full] = {'src': rw.fingerprint(en), 'en': en, 'en_from': 'game',
                          'kind': 'keyed' if kind == 'keyed' else kind_of(path, kind == 'list'), 'context': context}
    # the items of a list that is translated whole
    return {key: row for key, row in rows.items() if not any(key.startswith(whole + '.') for whole in lists)}


LIST_PART_LIMIT = 1500


def split_long_lists(rows, limit=LIST_PART_LIMIT):
    """lists longer than limit characters become parts <key>#1, #2, ... split between rules

    A rule list of tens of thousands of characters cannot be translated in one
    cell, and Prima's index on the source refuses such rows (Postgres B-tree
    entries stay under ~2.7 KB). The build joins the parts back.
    """
    out = {}
    for key, row in rows.items():
        if row['kind'] != 'list' or len(row['en']) <= limit:
            out[key] = row
            continue
        parts, current = [], []
        for line in row['en'].split('\n'):
            if current and len('\n'.join(current + [line])) > limit:
                parts.append(current)
                current = []
            current.append(line)
        parts.append(current)
        for n, lines in enumerate(parts, 1):
            en = '\n'.join(lines)
            out['%s#%d' % (key, n)] = dict(row, en=en, src=rw.fingerprint(en))
    return out


def game_keys(overrides=None):
    """keyed names of the game and its DLC, but for those a mod rewrites on purpose (overrides: a regex)"""
    names = {key.split('|')[-1] for s in rw.GAME_SETS for key in rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % s)) if '|keyed|' in key}
    return {name for name in names if not (overrides and re.fullmatch(overrides, name))}


def main():
    data_dir = rw.game_data_dir()
    dump = rw.LOCAL / 'dump'
    for set_id in sys.argv[1:] or rw.SETS:
        if set_id in rw.MODS:
            path = dump / ('%s.tsv' % rw.SETS[set_id])
            if not path.exists():
                print('%-9s no %s: run the game with the UKRAINIFY_DUMP build' % (set_id, path))
                continue
            mod_dir = rw.workshop_dir() / str(rw.MODS[set_id]['workshop'])
            mod_defs = load_defs([data_dir / 'Core' / 'Defs'] + sorted(d for d in mod_dir.rglob('Defs') if d.is_dir() and not re.search(r'/1\.[0-6]/', str(d))))
            mod = rw.MODS[set_id]
            rows = mod_rows(set_id, path.read_text(encoding='utf-8').splitlines(), mod_defs, mod.get('skip'), game_keys(mod.get('overrides')))
        else:
            rows = extract_set(set_id, data_dir)
        rows = split_long_lists(add_female_titles(rows))
        rw.write_tsv(rw.LOCAL / 'source' / ('%s.tsv' % set_id), rows, COLUMNS)
        comment = sum(1 for r in rows.values() if r['en_from'] == 'comment')
        print('%-9s keys %6d  from Defs/Keyed %6d  from comment %5d (%.1f%%)'
              % (set_id, len(rows), len(rows) - comment, comment, 100.0 * comment / max(len(rows), 1)))


if __name__ == '__main__':
    sys.exit(main())
