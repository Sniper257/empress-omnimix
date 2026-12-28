"""Every name a tool's function uses is there: a missing import otherwise shows only when that step runs."""
import ast
import builtins
import dis
import unittest
from pathlib import Path


def used(module):
    """The global names that a module's functions read."""
    return ((i.argval, code.co_name) for code in functions(module) for i in dis.get_instructions(code) if i.opname == 'LOAD_GLOBAL')


def defined(module):
    return {'__file__', '__name__', '__doc__', *dir(builtins), *(i.argval for i in dis.get_instructions(module) if i.opname in ('STORE_NAME', 'STORE_GLOBAL')),
            *(name for code in functions(module) for name in stored(code))}


def functions(code):
    for inner in code.co_consts:
        if hasattr(inner, 'co_code'):
            yield inner
            yield from functions(inner)


def stored(code):
    return (i.argval for i in dis.get_instructions(code) if i.opname == 'STORE_GLOBAL')


class Names(unittest.TestCase):
    def test_every_name_is_defined(self):
        for path in sorted(Path(__file__).resolve().parent.glob('*.py')):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            if any(isinstance(n, ast.ImportFrom) and n.names[0].name == '*' for n in ast.walk(tree)):
                continue
            module = compile(tree, str(path), 'exec')
            there = defined(module)
            self.assertEqual([u for u in used(module) if u[0] not in there], [], path.name)


if __name__ == '__main__':
    unittest.main()
