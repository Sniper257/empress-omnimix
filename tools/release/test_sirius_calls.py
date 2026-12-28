"""The SIRIUS parts get sirius_menus as `tools`: what they call there exists and takes what they pass."""
import ast
import inspect
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
    import sirius_menus
except ImportError:
    sirius_menus = None


@unittest.skipIf(sirius_menus is None, 'Pillow is not installed')
class Calls(unittest.TestCase):
    def test_every_call_fits(self):
        found = 0
        for path in sorted(Path(__file__).resolve().parent.glob('sirius_*.py')):
            for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and getattr(node.func.value, 'id', '') == 'tools'):
                    continue
                found += 1
                if any(isinstance(a, ast.Starred) for a in node.args) or any(k.arg is None for k in node.keywords):
                    continue
                with self.subTest('%s:%d' % (path.name, node.lineno)):
                    inspect.signature(getattr(sirius_menus, node.func.attr)).bind(*node.args, **{k.arg: k for k in node.keywords})
        self.assertGreater(found, 20)


if __name__ == '__main__':
    unittest.main()
