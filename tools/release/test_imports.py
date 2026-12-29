"""What one tool imports from another is there: many imports only run with an arcade's files at hand."""
import ast
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def defined(tree):
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out |= {(a.asname or a.name).split('.')[0] for a in n.names}
    return out


class Imports(unittest.TestCase):
    def test_every_name_taken_from_a_tool_is_in_it(self):
        trees = {p: ast.parse(p.read_text(encoding='utf-8')) for p in HERE.glob('*.py*') if p.suffix in ('.py', '.pyw')}
        names = {p.stem: defined(t) for p, t in trees.items()}
        missing = ['%s: %s.%s' % (p.name, n.module, a.name) for p, t in trees.items() for n in ast.walk(t)
                   if isinstance(n, ast.ImportFrom) and n.module in names for a in n.names if a.name != '*' and a.name not in names[n.module]]
        self.assertEqual(missing, [])


if __name__ == '__main__':
    unittest.main()
