# -*- coding: utf-8 -*-
"""Build the mod folder build/Ukrainify/ from the translation.

For each set: build/Ukrainify/Sets/<set>/ with
    set.xml          packageId, name and counts
    Keyed.xml        <li k="Key">text</li>
    DefInjected.xml  <li t="DefType" p="path">text</li>, full lists as <li ...><v>item</v>...</li>
    Strings.xml      <li f="Words/Nouns/Animals"><v>word</v>...</li>: word lists, each only when complete
    Case.txt         label;n;g;d;a;i;l   (the game's Case lookup table)
    Plural.txt       label;nominative plural;genitive plural, where the forms have a plural
    Gender/<Male|Female|Neuter|Plural>.txt   one label per line

A line ships when its English has not changed since it was translated and it is
approved (with --unreviewed, also Claude's unreviewed lines: personal builds
only). A label ships only with its declension forms. mod/ is copied in; the C#
assembly is built into build/Ukrainify/1.7/Assemblies by dotnet and left alone.

Usage:
    python3 tools/build.py [--unreviewed] [--install]

--install links build/Ukrainify into the Mods folder next to the game's Data
(since 1.7.5041 that is RimWorld.app/Mods on macOS).
"""
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from collections import namedtuple
from pathlib import Path

import check
import rw

OUT = rw.ROOT / 'build' / 'Ukrainify'
GENDER_FILES = {'ч': 'Male', 'ж': 'Female', 'с': 'Neuter', 'мн': 'Plural'}

Built = namedtuple('Built', 'keyed defs lists case genders strings plurals')


def ships(row, source_row, unreviewed):
    if source_row is None or row.get('src') != source_row['src']:
        return False
    return row.get('status') == 'approved' or (unreviewed and row.get('status') == 'ai')


def shipped_forms(forms_row, source_row, unreviewed):
    """(gender, six singular forms, six plural ones or none) of a name, or None"""
    if not forms_row or not ships(forms_row, source_row, unreviewed):
        return None
    try:
        return check.parse_forms(forms_row['uk'])
    except ValueError:
        return None


RULE = re.compile(r'^\s*\w+(?:\([^)]*\))?\s*->')


def list_items(text):
    """the items of a list; in a list of rules a line without "keyword->" goes on with the rule before it"""
    lines = text.split('\n')
    if not any(map(RULE.match, lines)):
        return [line for line in lines if line.strip()]
    items = []
    for line in lines:
        if RULE.match(line) or not items:
            items.append(line)
        else:
            items[-1] += '\n' + line
    return [item.rstrip('\n') for item in items if item.strip()]


def build_set(texts, source, unreviewed):
    keyed, defs, lists, case, genders, words, plurals, plural_case = {}, [], [], {}, {}, {}, {}, {}
    list_forms = {}  # word -> forms written in a rule list
    list_parts = {}  # list key -> {part number: items}, for lists split by extract.split_long_lists
    for key in sorted(texts):
        if key.endswith('=forms'):
            continue
        row, src = texts[key], source.get(key)
        if not ships(row, src, unreviewed):
            continue
        parts = key.split('|')
        forms = shipped_forms(texts.get(key + '=forms'), src, unreviewed)
        if src.get('kind') == 'label' and rw.needs_forms(key) and not forms:
            continue
        if forms:
            gender, singular, plural = forms
            name = row['uk'].strip().lower()
            case[name] = singular
            if plural:
                plurals[name] = plural[:2]
                plural_case[plural[0].lower()] = plural
            labels = genders.setdefault(GENDER_FILES[gender], [])
            if name not in labels:
                labels.append(name)
        if parts[1] == 'str':
            words[key] = row['uk']
            continue
        if parts[1] == 'keyed':
            keyed[parts[2]] = row['uk']
            continue
        def_type, path = parts[2], parts[3]
        if src.get('kind') == 'list':
            items = rw.FORMS_RULE.sub('', row['uk'])
            for spec in rw.FORMS_RULE.findall(row['uk']):
                _gender, singular, plural = check.parse_forms(spec)
                list_forms.setdefault(singular[0].lower(), (singular, plural))
            if '#' in path:
                base, n = path.rsplit('#', 1)
                parts_of = list_parts.setdefault((parts[0], def_type, base), {})
                parts_of[int(n)] = items
            else:
                lists.append((def_type, path, list_items(items)))
            continue
        defs.append((def_type, path, row['uk']))
    for (set_id, def_type, base), got in sorted(list_parts.items()):
        prefix = '%s|def|%s|%s#' % (set_id, def_type, base)
        expected = sum(1 for k in source if k.startswith(prefix))
        if expected and len(got) == expected:
            lists.append((def_type, base, list_items('\n'.join(got[n] for n in sorted(got)))))
    for word, (singular, plural) in list_forms.items():
        case.setdefault(word, singular)
        if plural:
            plurals.setdefault(word, plural[:2])
            plural_case.setdefault(plural[0].lower(), plural)
    for singular, forms in plural_case.items():
        case.setdefault(singular, forms)
    return Built(keyed, defs, lists, case, genders, word_lists(words, source), plurals)


def word_lists(words, source):
    """{file: words} of the files translated completely; a mix with the official ones helps nobody"""
    files = {}
    for key in source:
        parts = key.split('|')
        if parts[1] == 'str':
            files.setdefault(parts[2].partition('#')[0], []).append(key)
    out = {}
    for name, keys in files.items():
        if not all(key in words for key in keys):
            continue
        keys.sort(key=lambda k: int(k.partition('#')[2] or 0) if source[k]['kind'] == 'list' else 0)
        out[name] = [word.strip() for key in keys for _ in range(int(source[key].get('weight') or 1))
                     for word in words[key].split('\n') if word.strip()]
    return out


def write_xml(root, path):
    ET.indent(root, space='  ')
    ET.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def write_set(out, set_id, built):
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    (out / 'Gender').mkdir(parents=True)
    info = ET.Element('Set')
    for tag, value in (('id', set_id), ('packageId', rw.SETS[set_id]),
                       ('name', rw.MODS[set_id]['name'] if set_id in rw.MODS else rw.DLC_FOLDER[set_id]), ('keyed', len(built.keyed)),
                       ('defs', len(built.defs) + len(built.lists)), ('labels', len(built.case))):
        ET.SubElement(info, tag).text = str(value)
    write_xml(info, out / 'set.xml')
    keyed = ET.Element('Keyed')
    for k in sorted(built.keyed):
        ET.SubElement(keyed, 'li', k=k).text = built.keyed[k]
    write_xml(keyed, out / 'Keyed.xml')
    defs = ET.Element('DefInjected')
    for def_type, path, text in built.defs:
        ET.SubElement(defs, 'li', t=def_type, p=path).text = text
    for def_type, path, items in built.lists:
        li = ET.SubElement(defs, 'li', t=def_type, p=path)
        for item in items:
            ET.SubElement(li, 'v').text = item
    write_xml(defs, out / 'DefInjected.xml')
    strings = ET.Element('Strings')
    for name in sorted(built.strings):
        li = ET.SubElement(strings, 'li', f=name)
        for word in built.strings[name]:
            ET.SubElement(li, 'v').text = word
    write_xml(strings, out / 'Strings.xml')
    with open(out / 'Case.txt', 'w', encoding='utf-8') as f:
        for label in sorted(built.case):
            f.write(';'.join([label] + built.case[label]) + '\n')
    with open(out / 'Plural.txt', 'w', encoding='utf-8') as f:
        for label in sorted(built.plurals):
            f.write(';'.join([label] + built.plurals[label]) + '\n')
    for name, labels in built.genders.items():
        (out / 'Gender' / ('%s.txt' % name)).write_text('\n'.join(labels) + '\n', encoding='utf-8')


def shipped_sets(unreviewed):
    """a public build has only the mods whose authors allow a translation to be published"""
    return [s for s in rw.SETS if unreviewed or s not in rw.MODS or rw.MODS[s]['publish']]


def install():
    mods = rw.game_data_dir().parent / 'Mods'
    mods.mkdir(exist_ok=True)
    link = mods / 'Ukrainify'
    if link.is_symlink() or link.exists():
        if not link.is_symlink():
            sys.exit('%s exists and is not a link; not touching it' % link)
        link.unlink()
    link.symlink_to(OUT)
    print('linked %s -> %s' % (link, OUT))


def main():
    unreviewed = '--unreviewed' in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ('About', 'Languages'):
        src = rw.ROOT / 'mod' / name
        if src.exists():
            shutil.rmtree(OUT / name, ignore_errors=True)
            shutil.copytree(src, OUT / name)
    shutil.rmtree(OUT / 'Sets', ignore_errors=True)
    for set_id in shipped_sets(unreviewed):
        texts_path = rw.TRANSLATION / 'texts' / ('%s.tsv' % set_id)
        if not texts_path.exists():
            continue
        source = rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % set_id))
        built = build_set(rw.read_tsv(texts_path), source, unreviewed)
        write_set(OUT / 'Sets' / set_id, set_id, built)
        print('%-9s keyed %5d  defs %5d  lists %4d  labels %4d  word lists %3d'
              % (set_id, len(built.keyed), len(built.defs), len(built.lists), len(built.case),
                 len(built.strings)))
    if '--install' in sys.argv:
        install()
    return 0


if __name__ == '__main__':
    sys.exit(main())
