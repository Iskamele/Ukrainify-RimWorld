# -*- coding: utf-8 -*-
"""Exchange with Prima: tables to upload, and exports turned into batches.

    python3 tools/prima.py upload [set ...]
        local/source/<set>.tsv -> local/prima/<set>.csv (key, context, source,
        forms), one Prima file per set

    python3 tools/prima.py batch <prima-export.csv> > batch.tsv
        Prima's export (its delimiter is the imported file's, "," or ";";
        columns found by header: key, translation|uk|ua, forms|відмінки) ->
        a batch for merge.py: key<TAB>text, and key=forms<TAB>forms, each
        with <TAB>src when the export kept the src column (the fingerprint of
        the English the translator saw)

Prima puts one quote before a cell starting with = + - @ so a spreadsheet does
not read it as a formula; that quote is taken off.
"""
import csv
import sys

import rw

TRANSLATION = ('translation', 'uk', 'ua')
FORMS = ('forms', 'відмінки')
FORMULA = '=+-@'


def write_upload(source, out):
    writer = csv.writer(out, lineterminator='\n')
    writer.writerow(['key', 'context', 'source', 'forms', 'src'])
    for key in sorted(source):
        row = source[key]
        writer.writerow([key, row.get('context', ''), row['en'], '', row['src']])


def unprotect(cell):
    return cell[1:] if cell[:1] == "'" and cell[1:2] and cell[1] in FORMULA else cell


def column(header, names):
    for i, h in enumerate(header):
        if h.strip().lower() in names:
            return i
    return None


def portion(f):
    """the lines of a batch from an open Prima export"""
    head = f.readline()
    f.seek(0)
    delimiter = ';' if head.count(';') > head.count(',') else ','
    rows = csv.reader(f, delimiter=delimiter)
    header = next(rows, [])
    key, uk, forms = column(header, ('key',)), column(header, TRANSLATION), column(header, FORMS)
    src = column(header, ('src',))
    if key is None or uk is None:
        raise SystemExit('need a "key" column and a "translation" (or "uk", "UA") one; got %s' % header)
    for row in rows:
        cell = lambda i: row[i] if i is not None and i < len(row) else ''
        k = cell(key).strip()
        if not k:
            continue
        text, spec = unprotect(cell(uk)), unprotect(cell(forms)).strip()
        stamp = '\t' + cell(src).strip() if cell(src).strip() else ''
        if text.strip():
            yield '%s\t%s%s' % (k, rw.esc(text), stamp)
        if spec:
            yield '%s=forms\t%s%s' % (k, rw.esc(spec), stamp)


def main():
    args = sys.argv[1:]
    if args[:1] == ['upload']:
        for set_id in args[1:] or list(rw.SETS):
            source = rw.read_tsv(rw.LOCAL / 'source' / ('%s.tsv' % set_id))
            path = rw.LOCAL / 'prima' / ('%s.csv' % set_id)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8', newline='') as out:
                write_upload(source, out)
            print('%s: %d rows' % (path, len(source)))
        return 0
    if args[:1] == ['batch'] and len(args) == 2:
        with open(args[1], encoding='utf-8-sig', newline='') as f:
            for line in portion(f):
                sys.stdout.write(line + '\n')
        return 0
    sys.exit(__doc__)


if __name__ == '__main__':
    sys.exit(main())
