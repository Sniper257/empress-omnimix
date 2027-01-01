"""The Builder as the player gets it: no function uses a name that its file does not have, every module that a packed one imports is packed,
and the window opens on each tab."""
import builtins
import dis
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import types
from importlib.machinery import SourceFileLoader
from pathlib import Path

import pytest

import pack_release

HERE = Path(__file__).resolve().parent
FILES = [HERE / 'omnimix_builder.pyw', *(HERE / name for name in pack_release.ARCADE if name.endswith('.py') and '/' not in name),
         *(HERE / name for name in ('builder_core.py', 'builder_text.py', 'discs.py', 'home_games.py', 'cache_builder.py', 'megamix.py'))]


def codes(code):
    yield code
    for c in code.co_consts:
        if isinstance(c, types.CodeType):
            yield from codes(c)


@pytest.mark.parametrize('path', FILES, ids=lambda p: p.name)
def test_every_name_is_there(path):
    name = 'whole_' + path.stem
    loader = SourceFileLoader(name, str(path))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    sys.modules[name] = module
    try:
        loader.exec_module(module)
    finally:
        del sys.modules[name]
    uses = [i for c in codes(compile(path.read_text(encoding='utf-8-sig'), str(path), 'exec')) for i in dis.get_instructions(c)]
    known = {*vars(module), *dir(builtins), *(i.argval for i in uses if i.opname == 'STORE_GLOBAL')}
    assert not {i.argval for i in uses if i.opname == 'LOAD_GLOBAL'} - known


def test_what_is_packed_is_whole():
    known = {name: HERE / name for name in pack_release.ARCADE if name.endswith('.py')}
    del known['lincle_courses.py']
    assert 'lincle_courses' in pack_release.left_out(known)


def with_tk():
    for python in (sys.executable, '/usr/bin/python3', *map(str, Path('/usr/bin').glob('python3.[0-9]*[0-9]'))):
        if shutil.which('xvfb-run') and not subprocess.run([python, '-c', 'import tkinter'], capture_output=True).returncode:
            return python


@pytest.mark.skipif(not with_tk(), reason='no Tk or no xvfb here')
@pytest.mark.parametrize('tab', ['omnimix', 'sirius', 'resort_anthem', 'lincle'])
def test_the_window_opens(tab, tmp_path):
    """With a player's settings, whose paths are not all there any more."""
    (tmp_path / 'OMNIMIX').mkdir()
    gone = str(tmp_path / 'gone')
    (tmp_path / 'OMNIMIX' / 'builder.json').write_text(json.dumps({'tab': tab, 'contents': gone, 'older': gone, 'resort': gone, 'sirius': gone, 'sirius_arcade': gone}))
    (tmp_path / 'open.py').write_text("""import sys
from importlib.machinery import SourceFileLoader
import importlib.util
import tkinter as tk
import tkinter.font
sys.path.insert(0, %r)
loader = SourceFileLoader('builder', %r)
builder = importlib.util.module_from_spec(importlib.util.spec_from_loader('builder', loader))
loader.exec_module(builder)
root, failed = tk.Tk(), []
builder.Builder.tell = lambda self, *a, **k: failed.append(a)
window = builder.Builder(root)
kept = window.callback_error
root.report_callback_exception = lambda *a: failed.append(a)
root.after(2500, root.destroy)
root.mainloop()
assert window.tab == %r, window.tab
assert not failed, failed
""" % (str(HERE), str(HERE / 'omnimix_builder.pyw'), tab))
    env = {**os.environ, 'APPDATA': str(tmp_path), 'XDG_CONFIG_HOME': str(tmp_path)}
    done = subprocess.run(['xvfb-run', '-a', with_tk(), '-B', str(tmp_path / 'open.py')], env=env, capture_output=True, text=True, timeout=60)
    assert not done.returncode, done.stdout + done.stderr
