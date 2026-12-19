"""What a conversion step made from each arcade file last time, so an unchanged file is not converted again.

Kept in <out>/.<name>.json: per source file name, its size and date, a fingerprint of the converter code (and of any
other input, such as EMPRESS's own cover), and the step's result for it. A file whose stamp differs is converted again;
files no longer converted drop out when the step saves."""
import hashlib
import json
from pathlib import Path


class Stamps:
    def __init__(self, folder, name, code, extra=b''):
        """code: the converter files (paths) whose change makes every output stale; extra: other inputs (bytes)."""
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

    def stamp(self, src):
        st = Path(src).stat()
        return '%d %d %s' % (st.st_size, st.st_mtime_ns, self.code)

    def get(self, src):
        """The result kept for src when it and the converters are unchanged (and kept again for this run), else None."""
        old = self.old.get(Path(src).name)
        if old and old.get('stamp') == self.stamp(src):
            self.new[Path(src).name] = old
            return old['result']
        return None

    def put(self, src, result):
        self.new[Path(src).name] = {'stamp': self.stamp(src), 'result': result}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.new, indent=0, sort_keys=True), encoding='utf-8')
        tmp.replace(self.path)
