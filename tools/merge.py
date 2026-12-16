# -*- coding: utf-8 -*-
"""Merge a batch of translated lines into translation/texts/<set>.tsv.

A batch is UTF-8 text, one entry per line, key and text split by a tab, line
breaks written as \\n (prima.py writes batches from Prima's export):

    core|keyed|ClickToJumpToProblem<TAB>Клацніть, щоб перейти до проблеми
    core|def|ThingDef|Beer.label<TAB>пиво
    core|def|ThingDef|Beer.label=forms<TAB>с: пиво; пива; пиву; пиво; пивом; пиві

A third field, when present, is the fingerprint of the English the translator
saw (Prima carries it in the src column); otherwise the current English's is
used. A row whose fingerprint differs from the game's is stale and not shipped.
Lines starting with # and empty lines are skipped. A key the
game does not have rejects the whole batch. An approved line is never replaced
by an unapproved one.

Usage:
    python3 tools/merge.py <batch file> --status approved|ai
"""
import sys
from pathlib import Path

import rw

COLUMNS = ['src', 'status', 'uk']
STATUSES = ('approved', 'ai')


def parse(lines):
    for n, line in enumerate(lines, 1):
        line = line.rstrip('\r\n')
        if not line.strip() or line.startswith('#'):
            continue
        if '\t' not in line:
            yield n, None, line, ''
            continue
        parts = line.split('\t')
        yield n, parts[0].strip(), rw.unesc(parts[1]), (parts[2].strip() if len(parts) > 2 else '')


def merge_batch(lines, status, source_dir, texts_dir):
    """merge lines into texts_dir/<set>.tsv; returns errors (nothing written if any)"""
    if status not in STATUSES:
        return ['status must be one of %s' % ', '.join(STATUSES)]
    errors, entries, sources = [], [], {}
    for n, key, text, batch_src in parse(lines):
        if key is None:
            errors.append('line %d: no tab between key and text' % n)
            continue
        set_id = key.split('|', 1)[0]
        if set_id not in rw.SETS:
            errors.append('line %d: unknown set in %s' % (n, key))
            continue
        if set_id not in sources:
            path = Path(source_dir) / ('%s.tsv' % set_id)
            sources[set_id] = rw.read_tsv(path) if path.exists() else {}
        base = key[:-len('=forms')] if key.endswith('=forms') else key
        if base not in sources[set_id]:
            errors.append('line %d: no such key in the game: %s' % (n, key))
            continue
        entries.append((set_id, key, batch_src or sources[set_id][base]['src'], text))
    if errors:
        return errors
    by_set = {}
    for set_id, key, src, text in entries:
        by_set.setdefault(set_id, []).append((key, src, text))
    for set_id, rows in by_set.items():
        path = Path(texts_dir) / ('%s.tsv' % set_id)
        texts = rw.read_tsv(path) if path.exists() else {}
        for key, src, text in rows:
            old = texts.get(key)
            if old and old.get('status') == 'approved' and status != 'approved' and old.get('src') == src:
                continue
            texts[key] = {'src': src, 'status': status, 'uk': text}
        rw.write_tsv(path, texts, COLUMNS)
    return []


def main():
    args = sys.argv[1:]
    if '--status' not in args or len(args) < 3:
        sys.exit(__doc__)
    i = args.index('--status')
    status = args[i + 1]
    files = args[:i] + args[i + 2:]
    lines = []
    for f in files:
        with open(f, encoding='utf-8-sig') as fh:
            lines += fh.readlines()
    errors = merge_batch(lines, status, rw.LOCAL / 'source', rw.TRANSLATION / 'texts')
    for e in errors:
        print(e, file=sys.stderr)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
