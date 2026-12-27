"""What a conversion step made from each arcade file last time, so an unchanged file is not converted again.

Kept in <out>/.<name>.json: per source file name, its size and date, a fingerprint of the converter code (and of any
other input, such as EMPRESS's own cover), a print of its content, and the step's result for it. A file whose stamp
differs is converted again, but for one that only got another date: a copy of the arcade data has the same prints. Files
no longer converted drop out when the step saves."""
import hashlib
import json
from pathlib import Path


PIECES, PIECE = 16, 4096


def content_print(src):
    """The names and sizes of a file's or song folder's files and PIECES pieces spread over each: reading hundreds of
    megabytes would take as long as converting."""
    src, h = Path(src), hashlib.sha256()
    for f in sorted(p for p in src.iterdir() if p.is_file() and not p.name.startswith('.')) if src.is_dir() else [src]:
        size = f.stat().st_size
        h.update(b'%s %d\n' % (f.name.lower().encode(), size))
        with open(f, 'rb') as data:
            for at in sorted({max(0, size - PIECE) * n // (PIECES - 1) for n in range(PIECES)}):
                data.seek(at)
                h.update(data.read(PIECE))
    return h.hexdigest()[:16]


class Stamps:
    def __init__(self, folder, name, code, extra=b'', same=()):
        """code: the converter files (paths) whose change makes every output stale; extra: other inputs (bytes);
        same: fingerprints of earlier converters whose results are still the same."""
        self.path = Path(folder) / ('.%s.json' % name)
        try:
            self.old = json.loads(self.path.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.old = {}
        self.new = {}
        h = hashlib.sha256(extra)
        for f in sorted(str(c) for c in code):
            h.update(Path(f).read_bytes())
        self.code = h.hexdigest()[:16]
        self.same = set(same)

    def stamp(self, src):
        st = Path(src).stat()
        return '%d %d %s' % (st.st_size, st.st_mtime_ns, self.code)

    def get(self, src):
        """The result kept for src when it and the converters are unchanged (and kept again for this run), else None."""
        old = self.old.get(Path(src).name)
        if not old:
            return None
        stamp = self.stamp(src)
        file, _, code = old.get('stamp', '').rpartition(' ')
        if code not in self.same | {self.code}:
            return None
        dated = file == stamp.rpartition(' ')[0]
        if not dated and 'print' not in old:
            return None
        content = old.get('print') if dated else content_print(src)
        if not dated and content != old['print']:
            return None
        self.new[Path(src).name] = {'stamp': stamp, 'print': content or content_print(src), 'result': old['result']}
        return old['result']

    def put(self, src, result):
        kept = self.new.get(Path(src).name, {})
        stamp = self.stamp(src)
        content = kept['print'] if kept.get('stamp') == stamp else content_print(src)
        self.new[Path(src).name] = {'stamp': stamp, 'print': content, 'result': result}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.new, indent=0, sort_keys=True), encoding='utf-8')
        tmp.replace(self.path)
