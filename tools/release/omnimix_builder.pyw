"""OMNIMIX Builder: everything the README does, in one window.

Double-click to run (Windows: pythonw). Tabs, each with a folder of its own. OMNIMIX: a home page with one button for each
job: update, add songs, settings, copy to the PS2 storage, set up. SIRIUS CS and RESORT ANTHEM CS (home_games.py): one job
each, up to its ISO, which can also be made alone. A job's page shows its files, what will happen and what is still missing, then its progress. The work
is done by the command line tools beside this file; builder_core.py decides which, builder_text.py holds the texts.
"""
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import arcade_import
import arcade_voices
import lincle_qpro_own
import older_sounds
import select_music
import title_colours as TC
from arcade_import import contents_folder, sirius_graphics
from builder_core import *  # noqa: F401,F403
from builder_text import FONTS, LANGUAGES, TEXT

try:
    import winsound                    # the select music's play buttons: Windows only
except ImportError:
    winsound = None
PLAY, STOP = '\u25b6', '\u25a0'
LABEL_WIDTH = 330                       # of a file's name, so that its box always has room
COVER_WIDTH = 334                       # omnimix_preview's tall lane cover (arcade 434 x 726), with a little room
PATHS = ('release', 'megamix', 'iso', 'contents', 'older', 'resort', 'lincle_notes', 'infinitas', 'picture', 'sprites', 'qpro_pictures', 'work', 'remod', 'copy_to', 'image', 'readme', 'beta_name')
FLAGS = {'movies': True, 'skins': True, 'previews': True, 'discs': True, 'dvd': True, 'best': False, 'dual': False, 'disc': True}
OWN_PATHS = [own for names in OWN.values() for name, own in names.items() if name in PATHS]
OWN_FLAGS = {own: FLAGS[name] for names in OWN.values() for name, own in names.items() if name in FLAGS}
TABS = 'omnimix', *BY_KEY
ISO_READY = 'ISO ready: '                # disc_image.py's last line: where it is
BACK, CARD, HOVER, EDGE, INK, QUIET, ACCENT = '#f4f5f8', '#ffffff', '#eaf1fe', '#d9dde5', '#1f2329', '#667080', '#1d5fd1'
MARKS = {'run': ('\u25cb', QUIET), 'skip': ('\u2013', QUIET), 'need': ('!', '#c62828'), 'warn': ('!', '#b26a00'),
         'running': ('\u25b8', ACCENT), 'done': ('\u2713', '#2e7d32'), 'failed': ('\u2717', '#c62828')}


def arrow_keys(box):
    """UP / DOWN step a read-only drop-down through its choices in place (no list to open), as a change by hand."""
    def step(delta):
        values = list(box['values'])
        if values:
            at = values.index(box.get()) if box.get() in values else 0
            box.set(values[min(max(at + delta, 0), len(values) - 1)])
            box.event_generate('<<ComboboxSelected>>')
        return 'break'
    box.bind('<Up>', lambda e: step(-1))
    box.bind('<Down>', lambda e: step(1))


class Builder:
    def __init__(self, root, job=None, release=None):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk, self.root = tk, ttk, root
        self.playing = None                      # the play button whose music winsound is playing
        self.settings = self.moved(self.load())
        self.tab = self.settings.get('tab', TABS[0])
        self.lang = self.settings.get('language') or system_language()
        self.events = queue.Queue()
        self.proc = self.worker = self.logfile = self.scan = self.tools = self.later = None
        self.cancel = threading.Event()
        self.log_path = config_file().with_name('builder.log')
        self.lines = []                          # the log, kept while its page is not shown
        self.vars = {n: tk.StringVar(value='' if n == 'release' else self.settings.get(n, '')) for n in (*PATHS, *OWN_PATHS)}
        if self.settings.get('step_copy') is False:      # settings of an older Builder with copying switched off
            self.vars['copy_to'].set('')
        self.flags = {n: tk.BooleanVar(value=self.settings.get(n, on)) for n, on in {**FLAGS, **OWN_FLAGS}.items()}
        self.extras = {n: tk.BooleanVar() for n in EXTRAS}        # what an 'extras' run adds: ticked anew each time
        self.names = {}                          # {version newer than this release: its name}
        self.revived = self.settings.get('revived', 'console')
        self.songs = self.settings.get('songs', 'all')
        chosen = self.settings.get('steps', CUSTOM)
        self.steps = {n: tk.BooleanVar(value=n in chosen) for n in CUSTOM}
        self.kept = {tab: self.settings.get('kept', {}).get(tab, {}) for tab in TABS}
        self.job, self.rows, self.result = None, [], None
        for x in (*self.vars.values(), *self.flags.values(), *self.steps.values(), *self.extras.values()):
            x.trace_add('write', lambda *_: self.changed())
        self.style()
        root.geometry('860x%d' % min(760, root.winfo_screenheight() - 120))
        self.frame()
        self.root.protocol('WM_DELETE_WINDOW', self.quit)
        self.root.report_callback_exception = self.callback_error
        self.root.after(100, self.pump)
        threading.Thread(target=lambda: self.events.put(('tools', look_up_tools(self.env()))), daemon=True).start()
        if release:
            self.vars['release'].set(release)
            self.show(None if self.game else 'update')
        elif job:                                # opened again by its own update: the rest of it, at once
            self.show(job)
            self.resume = True

    resume = False

    def callback_error(self, kind, error, trace):
        """A failure in a window: into the log and builder.log, its window's grab released, and said."""
        import traceback
        text = ''.join(traceback.format_exception(kind, error, trace))
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, 'a', encoding='utf-8') as f:
                f.write(text)
        except OSError:
            pass
        self.write(text.rstrip())
        grab = self.root.grab_current()
        if grab:
            grab.grab_release()
        self.tell(self.t('crashed', error=error))

    def t(self, key, **kw):
        return TEXT[self.lang].get(key, TEXT['en'][key]).format(**kw)

    def load(self):
        try:
            return json.loads(config_file().read_text(encoding='utf-8'))
        except (OSError, ValueError):
            return {}

    @staticmethod
    def moved(settings):
        """Settings of an older Builder, where SIRIUS as a PS2 game was a choice of the one MEGAMIX folder and Resort Anthem none."""
        arcade = OWN[RESORT.key]['older']
        settings[arcade] = settings.get(arcade) or settings.get('resort', '')
        if settings.get('megamix') and 'sirius' not in settings and alone(settings['megamix']) is SIRIUS:
            older = older_folders(settings)
            settings.update(sirius=settings['megamix'], sirius_copy=settings.get('copy_to', ''), megamix='', copy_to='', tab='sirius',
                            sirius_arcade=next((p for p in older if sirius_graphics(p)), ''))
        if settings.get('songs') not in LISTS:
            settings['songs'] = LISTS[0]
        return settings

    @property
    def game(self):
        """The arcade that this tab makes a PS2 game of, None on OMNIMIX's."""
        return BY_KEY.get(self.tab)

    def own(self, name):
        """The settings' name for a page's file or tick: a home game's tab has some of its own."""
        return OWN.get(self.tab, {}).get(name, name)

    @property
    def pending_options(self):
        """Settings that wait for the PS2 storage, as rebuild is a saved choice that waits for the next cache: each tab's own."""
        return self.kept[self.tab].get('options')

    @pending_options.setter
    def pending_options(self, options):
        self.kept[self.tab]['options'] = options

    @property
    def rebuild(self):
        return self.kept[self.tab].get('rebuild', False)

    @rebuild.setter
    def rebuild(self, on):
        self.kept[self.tab]['rebuild'] = on

    def save(self):
        data = {n: v.get() for n, v in self.vars.items() if n != 'release'}
        data.update({n: v.get() for n, v in self.flags.items()}, steps=[n for n, v in self.steps.items() if v.get()],
                    revived=self.revived, songs=self.songs, names={str(n): v.get() for n, v in self.names.items()}, language=self.lang, tab=self.tab, kept=self.kept)
        try:
            config_file().parent.mkdir(parents=True, exist_ok=True)
            config_file().write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding='utf-8')
        except OSError:
            pass

    def paths(self):
        """The chosen paths, quotes and all left out; the work folder's own default stays empty."""
        named = {n: v.get().strip().strip('"') for n, v in self.vars.items()}
        shown = FIELDS[self.tab] + MORE[self.tab] if self.game else ('picture',)
        named.update({n: '' for n in SPECIAL if n not in shown})
        named['contents'] = named['contents'] and str(contents_folder(named['contents']))
        home = {'work_name': self.game.work, 'images': self.game.images} if self.game else {}
        return dict({n: named[self.own(n)] for n in PATHS}, names={n: v.get() for n, v in self.names.items()}, dual=self.flags[self.own('dual')].get(), **home)

    def options_of_job(self):
        out = dict({n: self.flags[self.own(n)].get() for n in FLAGS}, extras=[n for n, v in self.extras.items() if v.get()], revived=self.revived, songs=self.songs, steps=[n for n, v in self.steps.items() if v.get()])
        return dict(out, songs=self.tab, revived='console', skins=True) if self.game else out

    # -- the window: a header, and one page under it (home, or a job)
    def style(self):
        tk, ttk, root = self.tk, self.ttk, self.root
        style = ttk.Style(root)
        if not WINDOWS and 'clam' in style.theme_names():
            style.theme_use('clam')
        family = self.family = FONTS[self.lang] if WINDOWS else 'TkDefaultFont'
        for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
            try:
                tk.font.nametofont(name).configure(family=FONTS[self.lang] if WINDOWS else tk.font.nametofont(name).cget('family'), size=10)
            except tk.TclError:
                pass
        root.configure(background=BACK)
        for kind in ('TFrame', 'TLabel', 'TCheckbutton', 'TRadiobutton', 'TLabelframe', 'TLabelframe.Label'):
            style.configure(kind, background=BACK)
        style.map('TCheckbutton', background=[('active', BACK)])
        style.configure('Start.TButton', font=(family, 11, 'bold'), padding=(24, 6))
        style.configure('Quiet.TLabel', foreground=QUIET)

    def frame(self):
        ttk, root = self.ttk, self.root
        for w in root.winfo_children():
            w.destroy()
        title = self.t('title') + (' BETA' if is_beta() else '')
        root.title(title)
        root.minsize(760, 560)
        top = ttk.Frame(root, padding=(16, 12, 16, 0))
        top.pack(fill='x')
        ttk.Label(top, text=title, font=(self.family, 15, 'bold')).pack(side='left')
        lang = self.lang_box = ttk.Combobox(top, values=[n for _, n in LANGUAGES], state='readonly', width=9)
        lang.set(dict(LANGUAGES)[self.lang])
        lang.bind('<<ComboboxSelected>>', lambda e: self.switch([c for c, n in LANGUAGES if n == lang.get()][0]))
        arrow_keys(lang)
        lang.pack(side='right')
        self.tabs()
        self.page = ttk.Frame(root, padding=(16, 8, 16, 14))
        self.page.pack(fill='both', expand=True)
        self.show(self.job)

    def tabs(self):
        tk = self.tk
        row = tk.Frame(self.root, background=BACK)
        row.pack(fill='x', padx=16, pady=(10, 0))
        for tab in TABS:
            chosen = tab == self.tab
            box = tk.Frame(row, background=ACCENT if chosen else EDGE)
            box.pack(side='left', padx=(0, 4))
            label = tk.Label(box, text=BY_KEY[tab].tab if tab in BY_KEY else self.t('tab_' + tab), font=(self.family, 11, 'bold'), background=CARD if chosen else BACK, foreground=ACCENT if chosen else QUIET,
                             cursor='hand2', takefocus=1, padx=18, pady=5)
            label.pack(pady=(3 if chosen else 1, 0), padx=1)
            for key in ('<Button-1>', '<Return>', '<space>'):
                label.bind(key, lambda e, tab=tab: self.turn(tab))
        tk.Frame(self.root, background=EDGE, height=1).pack(fill='x', padx=16)

    def turn(self, tab):
        if not self.worker and tab != self.tab:
            self.tab, self.job = tab, None
            self.frame()
            self.save()

    def switch(self, lang):
        if self.worker:
            self.lang_box.set(dict(LANGUAGES)[self.lang])
            return
        self.lang = lang
        self.style()
        self.frame()
        self.save()

    def show(self, job=None):
        """The home page, or a job's. A home game's tab has only its job."""
        job = job or (self.game and self.tab)
        for w in self.page.winfo_children():
            w.destroy()
        self.job, self.result, self.log, self.start_button, self.rest = job, None, None, None, []
        self.plan_box, self.names_shown = None, []
        if job:
            self.job_page(job)
        else:
            self.home()

    # -- home
    def home(self):
        v = self.paths()
        ready = is_megamix(v['megamix'])
        if ready:
            state = self.t('home_state', path=v['megamix'], songs='{:,}'.format(song_count(v['megamix'])),
                           remod=self.t('home_remod') if (Path(v['megamix']) / 'remod' / REMOD_NAME).is_file() else '')
        else:
            state = self.t('home_gone', path=v['megamix']) if v['megamix'] else self.t('home_none')
        self.ttk.Label(self.page, text=state, style='Quiet.TLabel').pack(anchor='w', pady=(0, 10))
        order = ('update', 'songs', 'extras', 'settings', 'copy', 'full') if ready else ('full', 'update', 'songs', 'extras', 'settings', 'copy')
        for job in order:
            self.card(job, main=job == order[0])
        self.link(self.page, self.t('j_custom') + '  \u2014  ' + self.t('d_custom'), lambda: self.show('custom')).pack(anchor='w', pady=(8, 0))

    def card(self, job, main):
        """A whole row to press, by mouse or keyboard."""
        tk = self.tk
        card = tk.Frame(self.page, background=CARD, highlightthickness=1, highlightbackground=EDGE, highlightcolor=ACCENT,
                        cursor='hand2', takefocus=1, padx=16, pady=9)
        card.pack(fill='x', pady=4)
        words = tk.Frame(card, background=CARD)
        words.pack(side='left', fill='x', expand=True)
        parts = [card, words, tk.Label(words, text=self.t('j_' + job), font=(self.family, 13 if main else 11, 'bold'), background=CARD,
                                       foreground=ACCENT if main else INK, anchor='w'),
                 tk.Label(words, text=self.t('d_' + job), background=CARD, foreground=QUIET, anchor='w', justify='left', wraplength=740),
                 tk.Label(card, text='\u203a', font=(self.family, 16), background=CARD, foreground=QUIET)]
        parts[2].pack(fill='x')
        parts[3].pack(fill='x')
        parts[4].pack(side='right')

        def paint(colour):
            for w in parts:
                w.configure(background=colour)

        def go(*_):
            self.settings_job() if job == 'settings' else self.show(job)
        card.bind('<Enter>', lambda e: paint(HOVER))
        card.bind('<Leave>', lambda e: paint(CARD))
        for key in ('<Return>', '<space>'):
            card.bind(key, go)
        for w in parts:
            w.bind('<Button-1>', go)
        return card

    def link(self, parent, text, command):
        label = self.tk.Label(parent, text=text, background=BACK, foreground=ACCENT, cursor='hand2', takefocus=1)
        for key in ('<Button-1>', '<Return>', '<space>'):
            label.bind(key, lambda e: command())
        return label

    # -- a job's page: its files and options, the plan as it stands, then its progress
    def job_page(self, job):
        ttk, page = self.ttk, self.page
        if (job == 'update' or job in BY_KEY) and not self.vars['release'].get():
            found = newer_release([Path.home() / 'Downloads', HERE.parent, HERE])
            if found:
                self.vars['release'].set(str(found))
        bar = ttk.Frame(page)                    # at the bottom and packed first: in view however small the window
        bar.pack(side='bottom', fill='x', pady=(12, 0))
        self.progress = ttk.Progressbar(page, mode='determinate', maximum=1000)
        head = ttk.Frame(page)
        head.pack(fill='x', pady=(0, 8))
        self.head = head
        self.back = ttk.Button(head, text='\u2039 ' + self.t('home'), command=self.show)
        if job not in BY_KEY:
            self.back.pack(side='left', padx=(0, 12))
        ttk.Label(head, text=self.game.tab if job in BY_KEY else self.t('j_' + job), font=(self.family, 13, 'bold')).pack(side='left')
        if job in BY_KEY and is_megamix(self.paths()['megamix']):
            ttk.Button(head, text=self.t('j_settings'), command=self.settings_job).pack(side='right')
            ttk.Button(head, text=self.t('j_iso'), command=lambda: self.show('iso')).pack(side='right', padx=6)
        self.form = ttk.Frame(page)
        self.form.pack(fill='x')
        if job != 'settings':
            ttk.Label(self.form, text=self.t('d_' + job), style='Quiet.TLabel', wraplength=800, justify='left').pack(anchor='w', pady=(0, 8))
            files = self.files_box = ttk.Frame(self.form)
            files.pack(fill='x')
            files.columnconfigure(1, weight=1)
            for row, name in enumerate(FIELDS[job]):
                self.path_row(files, row, name)
            if job in MORE:
                more = self.link(self.form, self.t('more'), lambda: self.more_files(more, job))
                more.pack(anchor='w', pady=(4, 0))
            self.names_box = ttk.Frame(self.form)
            self.job_options(job)
        ttk.Label(page, text=self.t('will'), font=(self.family, 10, 'bold')).pack(anchor='w', pady=(12, 2))
        self.plan_box = ttk.Frame(page)
        self.plan_box.pack(fill='x')
        self.start_button = ttk.Button(bar, text=self.t('start'), style='Start.TButton', command=self.start)
        self.start_button.pack(side='left')
        self.stop_button = ttk.Button(bar, text=self.t('stop'), command=self.stop)
        self.status = ttk.Label(bar, text='', wraplength=480, justify='left')
        self.status.pack(side='left', padx=14)
        ttk.Button(bar, text=self.t('open_log'), command=self.open_log).pack(side='right')
        self.log_button = ttk.Button(bar, text=self.t('show_log'), command=self.toggle_log)
        self.log_button.pack(side='right', padx=6)
        self.log_frame = ttk.Frame(page)
        self.plan_now()

    def more_files(self, link, job):
        link.destroy()
        for row, name in enumerate(MORE[job], len(FIELDS[job])):
            self.path_row(self.files_box, row, name)
        self.root.update_idletasks()             # as high as it needs, where the screen has room
        high = min(self.root.winfo_reqheight(), self.root.winfo_screenheight() - 120)
        self.root.geometry('%dx%d' % (self.root.winfo_width(), max(high, self.root.winfo_height())))

    def path_row(self, parent, row, name):
        ttk = self.ttk
        optional, own = name in OPTIONAL and (self.job, name) not in REQUIRED, self.own(name)
        ttk.Label(parent, text=self.file_label(name) + (' (%s)' % self.t('optional') if optional else ''), wraplength=LABEL_WIDTH).grid(row=2 * row, column=0, sticky='w')
        ttk.Entry(parent, textvariable=self.vars[own]).grid(row=2 * row, column=1, sticky='ew', padx=8, pady=2)
        ttk.Button(parent, text=self.t('choose'), command=lambda: self.browse(name)).grid(row=2 * row, column=2)
        if name == 'qpro_pictures':
            ttk.Button(parent, text=self.t('q_open'), command=self.qpro_window).grid(row=2 * row + 1, column=1, columnspan=2, sticky='w', padx=8, pady=(0, 4))

    def file_label(self, name):
        if self.game and name in ('megamix', 'older'):
            return self.t('home_' + name, name=self.game.name, tab=self.game.tab)
        return self.t(name)

    def name_rows(self):
        """A box for the name of each version newer than this release, while the plan imports one."""
        v = self.paths()
        found = new_versions(v['contents'], work_folder(v)) if any(r.step == 'import' and r.state == 'run' for r in self.rows) else []
        if found == self.names_shown:
            return
        self.names_shown = found
        for w in self.names_box.winfo_children():
            w.destroy()
        self.names_box.pack_forget()
        for row, n in enumerate(found):
            if n not in self.names:
                self.names[n] = self.tk.StringVar(value=self.settings.get('names', {}).get(str(n), ''))
                self.names[n].trace_add('write', lambda *_: self.changed())
            self.ttk.Label(self.names_box, text=self.t('style_name', n=n)).grid(row=row, column=0, sticky='w')
            self.ttk.Entry(self.names_box, textvariable=self.names[n], width=28).grid(row=row, column=1, sticky='w', padx=8, pady=3)
        if found:
            self.names_box.pack(fill='x', pady=(6, 0), after=self.files_box)

    def job_options(self, job):
        ttk = self.ttk
        if is_beta():
            row = ttk.Frame(self.form)
            row.pack(anchor='w', pady=(6, 0))
            ttk.Label(row, text=self.t('beta_name')).pack(side='left', padx=(0, 6))
            ttk.Entry(row, textvariable=self.vars['beta_name'], width=BETA_NAME + 4).pack(side='left')
        if job == 'extras':
            for key in EXTRAS:
                ttk.Checkbutton(self.form, text=self.t('e_' + key), variable=self.extras[key]).pack(anchor='w', pady=(6 if key == 'movies' else 1, 0))
        if job == 'custom':
            ticks = ttk.Frame(self.form)
            ticks.pack(anchor='w', pady=(8, 0))
            for i, step in enumerate(CUSTOM):
                ttk.Checkbutton(ticks, text=self.t('s_' + step), variable=self.steps[step]).grid(row=i % 3, column=i // 3, sticky='w', padx=(0, 24), pady=1)
        if job in ('songs', 'full'):
            ttk.Checkbutton(self.form, text=self.t('discs'), variable=self.flags['discs']).pack(anchor='w', pady=(8, 0))
        if job in BY_KEY:
            for row in (('best',), ('dual',), ('dvd', 'disc'), ('movies', 'previews')):
                ticks = ttk.Frame(self.form)
                ticks.pack(anchor='w', pady=(6, 0))
                for key in row:
                    ttk.Checkbutton(ticks, text=self.t(key + '_' + job if key == 'dual' else key), variable=self.flags[self.own(key)]).pack(side='left', padx=(0, 14))
        if job in ('songs', 'full', 'custom'):
            self.choice('songs', LISTS, 62)
            extras = ttk.Frame(self.form)
            extras.pack(anchor='w', pady=(6, 0))
            for key in ('movies', 'skins', 'previews'):
                ttk.Checkbutton(extras, text=self.t(key), variable=self.flags[key]).pack(side='left', padx=(0, 14))
            self.choice('revived', ('console', 'arcade'), 18)

    def choice(self, name, keys, width):
        """A label and a drop-down for self.<name>, its texts <name>_<key>."""
        ttk = self.ttk
        row = ttk.Frame(self.form)
        row.pack(anchor='w', pady=(6, 0))
        ttk.Label(row, text=self.t('c_' + name)).pack(side='left', padx=(0, 6))
        texts = {self.t('c_%s_%s' % (name, k)): k for k in keys}
        box = ttk.Combobox(row, values=list(texts), state='readonly', width=width)
        box.set(self.t('c_%s_%s' % (name, getattr(self, name))))

        def chosen(event):
            setattr(self, name, texts[box.get()])
            self.changed()
        box.bind('<<ComboboxSelected>>', chosen)
        arrow_keys(box)
        box.pack(side='left')

    def browse(self, name):
        from tkinter import filedialog
        own = self.own(name)
        chosen = older_folders(self.paths()) if own == 'older' else []
        start = chosen[-1] if chosen else self.vars[own].get() or self.paths()['megamix'] or str(Path.home())
        start = start if Path(start).is_dir() else str(Path(start).parent)
        kinds = {'iso': ('ISO', '*.iso'), 'remod': ('ReMOD', '*.zip *.pnach'), 'release': ('OMNIMIX', '*.zip'), 'picture': ('PNG', '*.png'), 'infinitas': ('PNG', '*.png'), 'readme': ('TXT', '*.txt *.nfo *.md')}
        if name == 'image':
            now = Path(image_file(self.paths()) or self.game.images[0])
            picked = filedialog.asksaveasfilename(initialdir=str(now.parent), initialfile=now.name, title=self.t(name), defaultextension='.iso', filetypes=[('ISO', '*.iso')])
        elif name in kinds:
            picked = filedialog.askopenfilename(initialdir=start, title=self.t(name), filetypes=[kinds[name], ('*', '*.*')])
        else:
            picked = filedialog.askdirectory(initialdir=start, title=self.t(name))
        if picked:                               # the older arcades' folders add up
            picked = str(Path(picked))
            self.vars[own].set('; '.join([p for p in chosen if p != picked] + [picked]))

    def changed(self):
        """Something was chosen: the plan again, once the typing pauses."""
        if self.later:
            self.root.after_cancel(self.later)
        self.later = self.root.after(250, self.plan_now)

    def plan_now(self):
        self.later = None
        if not self.plan_box or self.worker or self.result:
            return
        self.rows = check(self.job, self.paths(), self.options_of_job(), self.tools)
        if self.job != 'settings':
            self.name_rows()
        self.draw_plan({})
        wrong = any(r.state == 'need' for r in self.rows) or not any(r.state == 'run' for r in self.rows)
        self.start_button.configure(state='disabled' if wrong or not self.tools else 'normal')
        if self.tools and self.resume:
            self.resume = False
            if not wrong:
                self.start()

    def draw_plan(self, done):
        """The plan's lines; done: {step: running, done or failed} once started."""
        tk, ttk = self.tk, self.ttk
        for w in self.plan_box.winfo_children():
            w.destroy()
        for i, r in enumerate(sorted(self.rows, key=lambda r: r.state != 'need')):
            state = done.get(r.step, r.state)
            mark, colour = MARKS[state]
            tk.Label(self.plan_box, text=mark, foreground=colour, background=BACK, width=2).grid(row=i, column=0, sticky='n')
            name = self.t('s_' + r.step) if r.step else ''
            note = self.t(r.text, **r.values) if r.text else ''
            text = '%s  \u2014  %s' % (name, note) if name and note else name or note
            tk.Label(self.plan_box, text=text, background=BACK, foreground=QUIET if state == 'skip' else INK, justify='left', wraplength=620,
                     anchor='w', font=(self.family, 10, 'bold') if state == 'running' else (self.family, 10)).grid(row=i, column=1, sticky='w', pady=1)
            if r.state == 'need' and r.field and not done:
                ttk.Button(self.plan_box, text=self.t('choose'), command=lambda f=r.field: self.browse(f)).grid(row=i, column=2, padx=8)

    # -- the log: kept in memory, shown on request and when a step fails
    def toggle_log(self, on=None):
        on = self.log is None if on is None else on
        if on == (self.log is not None):
            return
        self.log_button.configure(text=self.t('hide_log' if on else 'show_log'))
        if not on:
            for w in self.log_frame.winfo_children():
                w.destroy()
            self.log_frame.pack_forget()
            self.log = None
            return
        tk = self.tk
        self.log_frame.pack(fill='both', expand=True, pady=(10, 0))
        scroll = self.ttk.Scrollbar(self.log_frame)
        scroll.pack(side='right', fill='y')
        self.log = tk.Text(self.log_frame, height=11, wrap='word', font=('Consolas' if WINDOWS else 'TkFixedFont', 9), yscrollcommand=scroll.set)
        scroll.configure(command=self.log.yview)
        self.log.pack(side='left', fill='both', expand=True)
        self.log.insert('end', ''.join(x + '\n' for x in self.lines))
        self.log.see('end')
        self.log.configure(state='disabled')

    def write(self, text):
        self.lines = self.lines[-5000:] + [text]
        if self.log:
            following = self.log.yview()[1] >= 0.999       # scrolled up: stay put until scrolled back to the bottom
            self.log.configure(state='normal')
            self.log.insert('end', text + '\n')
            if following:
                self.log.see('end')
            self.log.configure(state='disabled')

    def open_log(self):
        """The last run's log; before any run, what this window has said."""
        try:
            if not self.log_path.is_file():
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                self.log_path.write_text('\n'.join(self.lines), encoding='utf-8')
            if WINDOWS:
                os.startfile(self.log_path)
            else:
                subprocess.Popen(['xdg-open', str(self.log_path)])
        except OSError as e:
            self.tell(self.t('log_failed', path=self.log_path, error=e))

    # -- settings
    def option_folders(self):
        """(PC MEGAMIX folder, the PS2 storage's game folder when it is connected and set up)."""
        v = self.paths()
        card = copy_target(v['copy_to'], v['megamix']) if v['copy_to'] and v['megamix'] else None
        return Path(v['megamix']), card if card and (card / 'launcher.cfg').is_file() else None

    def settings_job(self):
        """The settings window: at once, unless the arcade folder has to be read (its skins and style folders, with
        previews): the first time, after it changed and after an update."""
        v = self.paths()
        if self.worker:
            return
        if not is_megamix(v['megamix']):
            return self.show(None if self.game else 'full') if not v['megamix'] else self.tell(self.t('x_not_megamix', path=v['megamix']))
        contents = v['contents']
        if not contents or not (Path(contents) / 'data').is_dir():
            return self.options_window(None)
        index = scanned_index(contents)
        if index:
            return self.options_window(index)
        cmds = self.packages_first()
        folder = preview_folder(contents)
        cmds.append([python_exe(), str(HERE / 'omnimix_preview.py'), contents, str(folder)])
        tk, ttk = self.tk, self.ttk
        self.scan = win = tk.Toplevel(self.root, background=BACK)
        win.title(self.t('o_title'))
        win.transient(self.root)
        win.resizable(False, False)
        win.protocol('WM_DELETE_WINDOW', lambda: None)
        ttk.Label(win, text=self.t('scanning'), padding=(16, 14, 16, 6)).pack(anchor='w')
        self.scan_bar = ttk.Progressbar(win, mode='determinate', maximum=1000, length=360)
        self.scan_bar.pack(padx=16, pady=(0, 16))
        self.place(win)
        win.grab_set()

        def run():
            code = next((c for c in (self.execute(cmd, self.env()) for cmd in cmds) if c), 0)
            if not code:
                (folder / 'stamp').write_text(scan_stamp(contents))
            self.events.put(('scanned', contents))
        self.work(run)

    def packages_first(self):
        """The command that installs what pictures need, where something of it is missing."""
        if not any(n in ('numpy', 'PIL') for n in (self.tools or look_up_tools(self.env()))['missing']):
            return []
        return [[python_exe(), '-m', 'pip', 'install', '--disable-pip-version-check', '-r', str(HERE / 'requirements-arcade.txt')]]

    def work(self, run):
        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()

    def place(self, win):
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
        win.geometry('+%d+%d' % (max(x, 0), max(self.root.winfo_rooty() + 40, 0)))

    def scanned(self, contents):
        self.worker = None
        self.scan.grab_release()
        self.scan.destroy()
        self.scan = None
        index = scanned_index(contents)
        if not index:
            self.write(self.t('failed', step=self.t('scanning')))
        self.options_window(index)

    def stale(self):
        """A choice the song list is built with has changed."""
        self.rebuild = True
        self.save()

    def settings_saved(self):
        """Nothing more to do, or the cache (and the copy) now; after the menu music when that is still converting."""
        if self.rebuild and not self.worker:
            self.show('settings')
            self.status.configure(text=self.t('o_saved_rebuild'))
            self.resume = True
            self.plan_now()
        elif not self.worker:
            self.tell(self.t('done_settings'), 'showinfo')
        else:
            self.waiting = True

    # -- running
    def start(self):
        if self.worker:
            return
        v, o = self.paths(), self.options_of_job()
        rows = self.rows if self.rest else check(self.job, v, o, self.tools)
        if any(r.state == 'need' for r in rows):
            self.result = None
            return self.plan_now()
        if self.job == 'extras':                 # added now: later updates and imports keep them up to date
            for key in set(self.flags) & set(o['extras']):
                self.flags[key].set(True)
        self.save()
        self.rows, self.result, self.image = rows, 'running', ''
        self.done = {s: x for s, x in self.done.items() if x == 'done'} if self.rest else {}
        actions, self.rest = self.rest or self.actions(rows, v, o), []
        self.cancel.clear()
        self.lines = []
        self.form.pack_forget()                  # the choices are made: room for the progress
        self.back.configure(state='disabled')
        self.start_button.pack_forget()
        self.stop_button.pack(side='left', before=self.status)
        self.progress.pack(side='bottom', fill='x', pady=(10, 0), before=self.head)
        self.progress['value'] = 0
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            if self.log_path.exists():
                os.replace(self.log_path, self.log_path.with_name('builder.old.log'))
        except OSError:
            pass
        self.work(lambda: self.run(actions))

    def actions(self, rows, v, o):
        """[(step, command line or function)] of the plan's running steps."""
        megamix, cmds = Path(v['megamix']), commands(rows, v, o)
        own = {'release': lambda: apply_release(v['release']),
               'remod': lambda: self.emit('ReMOD: %s' % remod_install(v['remod'], megamix)),
               'copy': lambda: self.copy(megamix, copy_target(v['copy_to'], megamix))}
        out = [(r.step, own.get(r.step) or cmds[r.step]) for r in rows if r.state == 'run']
        if any(s == 'copy' for s, _ in out) and self.pending_options:
            out.insert(next(i for i, (s, _) in enumerate(out) if s in ('cache', 'copy')), (None, lambda: self.settle(copy_target(v['copy_to'], megamix))))
        if self.game and 'import' in cmds and not settings_mark(megamix, self.game).is_file():
            out.insert(next(i for i, (s, _) in enumerate(out) if s == 'import') + 1, (None, self.home_settings))
        made = next((i for i, (s, _) in enumerate(out) if s in ('cache', 'image', 'copy')), None)
        if made is not None:
            out.insert(made, (None, lambda: title_marks(v)))
        off = megamix_remod_off(megamix)
        if off:
            out.insert(0, (None, lambda: [self.emit(self.t('remod_off', dir=d, name=REMOD_NAME)) for d in off]))
        return out

    def settle(self, target):
        """Settings saved while the PS2 storage was away: onto it now (a new copy takes the PC folder's launcher.cfg)."""
        if (target / 'launcher.cfg').is_file():
            try:
                write_options(target, lambda text: apply_options(text, self.pending_options))
            except RuntimeError as e:
                raise RuntimeError(self.t('o_busy', path=e)) from None
        self.pending_options = None

    def run(self, actions):
        steps, result = [s for s, _ in actions if s], 'done'
        with open(self.log_path, 'a', encoding='utf-8', errors='replace') as log:
            self.logfile = log
            for n, (step, action) in enumerate(actions):
                if step:
                    self.events.put(('step', steps.index(step), len(steps), step))
                    self.emit('== %s' % self.t('s_' + step))
                try:
                    if callable(action):
                        action()
                        code = 0
                    else:
                        code = self.execute(action, self.env(find_ffmpeg(os.environ.get('PATH', ''))))
                except Exception as e:
                    self.emit('%s: %s' % (type(e).__name__, e))
                    code = 1
                if self.cancel.is_set():
                    result = 'stopped'
                    break
                if code:
                    result, self.rest = 'failed', actions[n:]        # what Try again does
                    break
                if step == 'cache':
                    self.rebuild = False
                if step == 'release':
                    result = 'restart'
                    break
            dvd = dvd_state(self.paths()['megamix']) if result == 'done' and 'cache' in steps else None
            if dvd:
                self.emit(self.t(dvd[0], **dvd[1]))
            self.logfile = None
        self.events.put(('end', result))

    def ended(self, result):
        self.worker, self.result = None, result
        running = next((s for s, x in self.done.items() if x == 'running'), None)
        if running:
            self.done[running] = 'done' if result in ('done', 'restart') else 'failed'
        self.draw_plan(self.done)
        self.save()
        if result == 'restart':
            return self.restart()
        self.stop_button.pack_forget()
        self.back.configure(state='normal')
        if result == 'done':
            self.progress['value'] = 1000
            self.status.configure(text=' '.join((self.t('done'), self.image)))
        else:
            self.start_button.configure(text=self.t('again'), state='normal')
            self.start_button.pack(side='left', before=self.status)
            self.status.configure(text=self.t('failed', step=self.t('s_' + running)) if result == 'failed' and running else self.t('stopped'))
            if result == 'failed':
                self.toggle_log(True)
        self.root.bell()
        self.work_tools()
        if result == 'failed' and running == 'image':
            why = next((line for line in reversed(self.lines) if line.strip()), '')
            if self.retry(self.t('iso_failed', error=why)):
                self.start()
        elif result == 'done' and self.image:
            self.iso_in_place()

    def iso_in_place(self):
        """The new ISO has a name of its own when the old one was open: in its place, once that is closed."""
        from disc_image import moved
        made, wanted = Path(self.image.rpartition(' (')[0]), Path(image_file(self.paths())).absolute()
        while made != wanted and made.is_file():
            if not self.retry(self.t('iso_open', name=wanted.name, made=made.name)):
                return
            try:
                moved(made, wanted)
            except PermissionError:
                continue
            self.status.configure(text='%s %s' % (self.t('done'), wanted))
            return

    def work_tools(self):
        """Looked up again: a step may have installed some."""
        threading.Thread(target=lambda: self.events.put(('tools', look_up_tools(self.env()))), daemon=True).start()

    def restart(self):
        """The updated Builder instead of this one, to do the rest."""
        self.status.configure(text=self.t('restarting'))
        self.root.update_idletasks()
        subprocess.Popen([sys.executable, str(HERE / BUILDER), '--resume', self.job], cwd=HERE)
        self.root.destroy()

    def options_window(self, scan):
        tk, ttk = self.tk, self.ttk
        megamix, card = self.option_folders()
        choices = launcher_choices(megamix, scan, older_folders(self.paths()))
        source = (card or megamix) / 'launcher.cfg'
        current = read_options(source.read_text(encoding='utf-8', errors='replace') if source.is_file() else '')
        win = tk.Toplevel(self.root, background=BACK)
        win.title(self.t('o_title'))
        win.transient(self.root)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)
        ttk.Label(body, text=self.t('o_note'), wraplength=900, justify='left').grid(row=0, column=0, columnspan=3,
                                                                                  sticky='w', pady=(0, 10))
        boxes, tenths = {}, {}
        left = ttk.Frame(body)
        left.grid(row=1, column=0, sticky='nsew')
        main = ttk.LabelFrame(left, text=self.t('o_main'), padding=8)
        main.pack(fill='x')
        skin = ttk.LabelFrame(body, text=self.t('o_skin'), padding=8)
        skin.grid(row=1, column=1, sticky='nsew', padx=(10, 0))
        shown = ttk.Frame(body)
        shown.grid(row=2, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        self.previews = {}

        def pick(form, key, label, items, value):
            values, pictured = [x[1] for x in items], any(len(x) > 2 for x in items)
            if pictured:                                # a picture to show: the choice goes above its preview
                if key == 'coverpack':
                    column = ttk.Frame(body)
                    column.grid(row=1, column=2, rowspan=2, sticky='ns', padx=(10, 0))
                    holder = tk.Frame(column, background='#101218', width=COVER_WIDTH)
                else:
                    column = ttk.Frame(shown)
                    at = shown.grid_size()[0]
                    column.grid(row=0, column=at, sticky='ew', padx=(10 if at else 0, 0))
                    shown.columnconfigure(at, weight=1, uniform='preview')
                    holder = tk.Frame(column, background='#101218', width=250, height=156)
                ttk.Label(column, text=self.t(label)).pack(anchor='w')
                box = ttk.Combobox(column, values=values, state='readonly', width=1)
                box.pack(fill='x', pady=(2, 4))
                holder.pack_propagate(False)
                holder.pack(fill='both', expand=True)
            else:
                row = form.grid_size()[1]
                ttk.Label(form, text=self.t(label)).grid(row=row, column=0, sticky='w', pady=2)
                box = ttk.Combobox(form, values=values, state='readonly', width=38 if form is main else 30)
                box.grid(row=row, column=1, sticky='w', padx=8, pady=2)
            arrow_keys(box)
            box.set(next((x[1] for x in items if x[0] == value), items[0][1]))
            boxes[key] = (box, items)
            if pictured:
                view = tk.Label(holder, background='#101218', foreground='#9aa0ab')
                view.pack(fill='both', expand=True)

                def show(*_):
                    item = next(x for x in items if x[1] == box.get())
                    if len(item) > 2 and Path(item[2]).is_file():
                        if item[2] not in self.previews:
                            self.previews[item[2]] = tk.PhotoImage(file=str(item[2]))
                        view.configure(image=self.previews[item[2]], text='')
                    else:
                        view.configure(image='', text=self.t('no_preview') if not item[0] and key not in ('bombpack', 'coverpack', 'beampack') else item[1])
                box.bind('<<ComboboxSelected>>', show)
                show()

        def listen_button(form, box, megamix, sources):
            """A play button beside the select music choice: plays the chosen one; pressed again, stops."""
            button = ttk.Button(form, text=PLAY, width=3)
            button.grid(row=int(box.grid_info()['row']), column=2, sticky='w')
            button.configure(command=lambda: self.listen(button, lambda: sources.get(box.get()) or
                                                          select_music.empress(megamix)))
            box.bind('<<ComboboxSelected>>', lambda *_: self.listen(None, None), add='+')

        def number(form, key):
            row = form.grid_size()[1]
            ttk.Label(form, text=self.t(key)).grid(row=row, column=0, sticky='w', pady=2)
            tenths[key] = tk.StringVar(value='%.1f' % (current[key] / 10))
            ttk.Spinbox(form, textvariable=tenths[key], from_=TENTHS[key][0] / 10, to=TENTHS[key][1] / 10,
                        increment=0.1, format='%.1f', state='readonly', width=6).grid(row=row, column=1, sticky='w',
                                                                                     padx=8, pady=2)

        # in the launcher's own order: its main menu, then its Skin settings
        pick(main, 'video', 'video', list(enumerate(VIDEO)), current['video'])
        pick(main, 'savebatch', 'autosave', [(0, self.t('autosave_native')), (1, self.t('autosave_batch'))],
             current['savebatch'])
        pick(main, 'autoboot', 'autoboot', [(0, self.t('autoboot_off')), (1, self.t('autoboot_on'))], current['autoboot'])
        if self.remod_coming(megamix):
            pick(main, 'remodgas', 'gas', [(1, self.t('on')), (0, self.t('off'))], current['remodgas'])
        if choices['voices']:
            pick(main, 'foldervoice', 'voices', [(0, self.t('voices_empress'))] +
                 [(n, self.t('voices_arcade_%d' % n)) for n in (1, 2, 3)], current['foldervoice'])
            if winsound:
                ttk.Button(main, text=self.t('voices_listen'), command=lambda: self.voices_window(megamix, win)).grid(
                    row=int(boxes['foldervoice'][0].grid_info()['row']), column=2, sticky='w')
        number(skin, 'lanebright')
        number(skin, 'beamlen')
        pick(skin, 'noteskin', 'notes', [('', self.t('empress'))] + choices['notes'], current['noteskin'])
        number(skin, 'noteh')
        pick(skin, 'judgeskin', 'judge', [('', self.t('empress'))] + choices['judge'], current['judgeskin'])
        if choices['bombs']:
            pick(skin, 'bombpack', 'bomb', [(0, self.t('bomb_ingame'))] + sorted(choices['bombs']), current['bombpack'])
        if choices['beams']:
            pick(skin, 'beampack', 'beam', [(0, self.t('empress'))] + sorted(choices['beams']), current['beampack'])
        if choices['covers']:
            pick(skin, 'coverpack', 'cover', [(0, self.t('bomb_ingame'))] + sorted(choices['covers']), current['coverpack'])
        if choices['music'] or choices['loops']:
            pick(skin, 'selectmusic', 'music', [('', self.t('empress'))] + [(n, n) for n, _ in choices['music']],
                 current['selectmusic'])
            sources = dict(choices['music'])
            if winsound:
                listen_button(skin, boxes['selectmusic'][0], megamix, sources)

            def saved(loops):
                """The loops window kept a new choice: the Select music list offers it at once."""
                box = boxes['selectmusic'][0]
                music = select_choices(megamix, loops)
                items = [('', self.t('empress'))] + [(n, n) for n, _ in music]
                boxes['selectmusic'] = (box, items)
                sources.clear()
                sources.update(music)
                box.configure(values=[x[1] for x in items])
                if box.get() not in box.cget('values'):
                    box.set(items[0][1])
        if choices['loops']:
            ttk.Button(skin, text=self.t('loops'), command=lambda: self.loops_window(megamix, win, choices['loops'], saved)).grid(
                row=skin.grid_size()[1], column=1, sticky='w', padx=8, pady=(2, 0))
        pick(skin, 'titles', 'titles', [(1, self.t('on')), (0, self.t('off'))], int(TC.enabled(megamix)))
        found = [(d, n) for d, n in choices['styles'] if d != 'custom']      # installed, and those the import adds
        if found:
            ttk.Button(skin, text=self.t('colours'), command=lambda: self.colours_window(megamix, win, found)).grid(
                row=skin.grid_size()[1], column=1, sticky='w', padx=8, pady=2)
        styles = {d: tk.BooleanVar(value=d not in current['styleoff']) for d, _ in choices['styles']}
        if styles:
            folders = ttk.LabelFrame(left, text=self.t('folders'), padding=8)
            folders.pack(fill='both', expand=True, pady=(10, 0))
            inner = ttk.Frame(folders)
            inner.pack(anchor='w')
            per = -(-len(choices['styles']) // 4)         # four columns, filled top to bottom, all in view
            for i, (d, name) in enumerate(choices['styles']):
                ttk.Checkbutton(inner, text=name, variable=styles[d]).grid(row=i % per, column=i // per, sticky='w', padx=(0, 16))
            toggles = ttk.Frame(folders)
            toggles.pack(anchor='w', pady=(6, 0))
            for key, value in (('all_on', True), ('all_off', False)):
                ttk.Button(toggles, text=self.t(key), command=lambda v=value: [x.set(v) for x in styles.values()]).pack(
                    side='left', padx=(0, 6))
        buttons = ttk.Frame(body)
        buttons.grid(row=3, column=0, columnspan=3, sticky='e', pady=(12, 0))

        def save():
            o = {k: next(x[0] for x in items if x[1] == box.get()) for k, (box, items) in boxes.items()}
            o.update({k: round(float(v.get()) * 10) for k, v in tenths.items()})
            o['styleoff'] = [d for d, v in styles.items() if not v.get()]
            titles = TC.enabled(megamix)
            TC.enable(megamix, o.pop('titles'))      # a PC-side choice: the cache takes it up
            if TC.enabled(megamix) != titles or o['styleoff'] != current['styleoff']:
                self.stale()
            if self.store_options(o):
                win.destroy()
                self.settings_saved()
        ttk.Button(buttons, text=self.t('save'), command=save).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('cancel'), command=win.destroy).pack(side='left')
        self.place(win)
        win.grab_set()

    def colours_window(self, megamix, parent, found):
        """Song title colours of the styles found (dir, name): a tick to colour it, a sample title, a picker, the default back."""
        tk, ttk = self.tk, self.ttk
        from tkinter import colorchooser
        names = {d: TC.NAMES.get(TC.plain(d), n) for d, n in found}
        chosen = TC.colours(megamix, names)
        base, grey = TC.defaults(names), TC.read_grey(megamix)
        on = {s: tk.BooleanVar(value=s not in grey) for s in names}
        win = tk.Toplevel(parent, background=BACK)
        win.title(self.t('colours_title'))
        win.transient(parent)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('colours_note'), wraplength=760, justify='left').grid(row=0, column=0, columnspan=8,
                                                                                         sticky='w', pady=(0, 10))
        samples, pickers = {}, {}

        def paint(style):
            samples[style].configure(foreground='#%06x' % chosen[style] if on[style].get() else '#c8c8c8')
            for button in pickers[style]:
                button.configure(state='normal' if on[style].get() else 'disabled')

        def tick_all(value):
            for style in styles:
                on[style].set(value)
                paint(style)

        def change(style):
            rgb, _ = colorchooser.askcolor('#%06x' % chosen[style], parent=win, title=names[style])
            if rgb:
                chosen[style] = int(rgb[0]) << 16 | int(rgb[1]) << 8 | int(rgb[2])
                paint(style)

        def reset(style):
            chosen[style] = base[style]
            paint(style)
        styles = sorted(names, key=TC.order)
        per = -(-len(styles) // 2)                      # two columns, all in view
        for i, style in enumerate(styles):
            r, c = 1 + i % per, (i // per) * 4
            ttk.Checkbutton(body, text=names[style], variable=on[style], command=lambda s=style: paint(s)).grid(row=r, column=c, sticky='w', padx=(0 if c == 0 else 24, 8))
            samples[style] = tk.Label(body, text='Programmed Sun', background='#202228', font=('Segoe UI', 10, 'bold'),
                                      width=16, anchor='w', padx=6)
            samples[style].grid(row=r, column=c + 1, sticky='w', pady=1)
            pickers[style] = [ttk.Button(body, text=self.t(key), command=lambda s=style, act=act: act(s))
                              for key, act in (('change', change), ('reset', reset))]
            for k, button in enumerate(pickers[style]):
                button.grid(row=r, column=c + 2 + k, padx=(4, 4 - 4 * k))
            paint(style)
        buttons = ttk.Frame(body)
        buttons.grid(row=per + 1, column=0, columnspan=8, sticky='e', pady=(12, 0))

        def save():
            TC.choose(megamix, chosen, [s for s in styles if not on[s].get()])
            self.stale()
            win.destroy()
        for key, value in (('all_on', True), ('all_off', False)):
            ttk.Button(buttons, text=self.t(key), command=lambda v=value: tick_all(v)).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('reset_all'), command=lambda: [reset(s) for s in styles]).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('save'), command=save).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('cancel'), command=win.destroy).pack(side='left')
        self.place(win)
        win.grab_set()
        win.bind('<Destroy>', lambda e: e.widget is win and parent.winfo_exists() and parent.grab_set())

    def listen(self, button, source, loop=True):
        """Play source() (a .sd9 or an EMPRESS stream, as a WAV made once) and show it on button, looped or once; the
        button that is playing, or None, stops it."""
        if self.playing:
            winsound.PlaySound(None, winsound.SND_PURGE)
            if self.playing.winfo_exists():
                self.playing.configure(text=PLAY)
            stopped, self.playing = self.playing, None
            if stopped is button or button is None:
                return
        if button is None:
            return
        import hashlib
        try:
            path = Path(source())
            key = hashlib.sha1(('%s %d' % (path.resolve(), older_sounds.file_of(path).stat().st_mtime_ns)).encode()).hexdigest()[:16]
            wav = config_file().parent / 'previews' / 'music' / (key + '.wav')
            if not wav.is_file():
                wav.parent.mkdir(parents=True, exist_ok=True)
                select_music.preview(path, wav.with_suffix('.tmp'))
                wav.with_suffix('.tmp').replace(wav)
            winsound.PlaySound(str(wav), winsound.SND_FILENAME | winsound.SND_ASYNC | (winsound.SND_LOOP if loop else 0))
        except (OSError, ValueError, RuntimeError, ImportError) as e:     # ImportError: numpy, for .sd9 (Install packages)
            return self.tell(self.t('no_listen', error=e))
        button.configure(text=STOP)
        self.playing = button
        button.bind('<Destroy>', lambda *_: self.playing is button and self.listen(None, None), add='+')

    def voices_window(self, megamix, parent):
        """The folder voices of the newest arcade data known (the main window's arcade folder and those added for their
        music), Folder voices 1 and 2 side by side, each with a play button."""
        tk, ttk = self.tk, self.ttk
        found = [select_music.contents_of(f) for f in [self.paths()['contents']] +
                 select_music.read_sources(megamix) if str(f)]
        found = [(arcade_voices.version(c), c) for c in found if c]
        if not found:
            return self.tell(self.t('voices_none'))
        contents = max(found, key=lambda x: x[0])[1]
        voices = arcade_voices.catalogue(contents)
        if not voices:
            return self.tell(self.t('voices_none'))
        ttk.Style().configure('Row.TButton', padding=0)
        win = tk.Toplevel(parent, background=BACK)
        win.title(self.t('voices_title'))
        win.transient(parent)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('voices_note', folder=contents), wraplength=420, justify='left').pack(anchor='w', pady=(0, 8))
        frame = ttk.Frame(body, relief='sunken', borderwidth=1)
        frame.pack(fill='both', expand=True)
        canvas = tk.Canvas(frame, width=400, height=420, highlightthickness=0,
                           background=ttk.Style().lookup('TFrame', 'background'))
        bar = ttk.Scrollbar(frame, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side='left', fill='both', expand=True)
        bar.pack(side='left', fill='y')
        rows = ttk.Frame(canvas, padding=(6, 4))
        canvas.create_window(0, 0, window=rows, anchor='nw')
        rows.bind('<Configure>', lambda *_: canvas.configure(scrollregion=canvas.bbox('all')))
        win.bind('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))
        win.bind('<Button-4>', lambda *_: canvas.yview_scroll(-1, 'units'))
        win.bind('<Button-5>', lambda *_: canvas.yview_scroll(1, 'units'))
        for column, head in ((1, self.t('voices_current')), (2, self.t('voices_previous'))):
            ttk.Label(rows, text=head).grid(row=0, column=column, padx=4)
        for row, (name, files) in enumerate(voices, 1):
            ttk.Label(rows, text=name.replace('_', ' ')).grid(row=row, column=0, sticky='w', padx=(0, 12))
            for column, sd9 in enumerate(files, 1):
                if sd9 is None:
                    ttk.Label(rows, text='\u2014').grid(row=row, column=column, padx=4)
                    continue
                play = ttk.Button(rows, text=PLAY, width=3, style='Row.TButton')
                play.configure(command=lambda b=play, f=sd9: self.listen(b, lambda: f, loop=False))
                play.grid(row=row, column=column, padx=4, pady=1)
        ttk.Button(body, text=self.t('close'), command=win.destroy).pack(anchor='e', pady=(10, 0))
        self.place(win)
        win.grab_set()
        win.bind('<Destroy>', lambda e: e.widget is win and (self.listen(None, None), parent.winfo_exists() and parent.grab_set()))

    def loops_window(self, megamix, parent, loops, saved):
        """Menu loops to tick for the launcher's Select music (menu_loops), each with its own play button; other arcade
        folders can be added for their music alone (music/sources.txt). Save keeps the choice (music/wanted.txt), hands
        the loops to saved() and converts them now; the arcade import refreshes them too."""
        tk, ttk = self.tk, self.ttk
        from tkinter import filedialog
        loops = list(loops)
        versions = {x[0] for x in loops}
        wanted = select_music.read_wanted(megamix)
        added, ticks = [], []
        ttk.Style().configure('Row.TButton', padding=0)
        win = tk.Toplevel(parent, background=BACK)
        win.title(self.t('loops_title'))
        win.transient(parent)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('loops_note'), wraplength=520, justify='left').pack(anchor='w', pady=(0, 8))
        frame = ttk.Frame(body, relief='sunken', borderwidth=1)
        frame.pack(fill='both', expand=True)
        canvas = tk.Canvas(frame, width=500, height=420, highlightthickness=0,
                           background=ttk.Style().lookup('TFrame', 'background'))
        bar = ttk.Scrollbar(frame, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=bar.set)
        canvas.pack(side='left', fill='both', expand=True)
        bar.pack(side='left', fill='y')
        rows = ttk.Frame(canvas, padding=(6, 4))
        inside = canvas.create_window(0, 0, window=rows, anchor='nw')
        canvas.bind('<Configure>', lambda e: canvas.itemconfigure(inside, width=e.width))
        rows.bind('<Configure>', lambda *_: canvas.configure(scrollregion=canvas.bbox('all')))
        win.bind('<MouseWheel>', lambda e: canvas.yview_scroll(-e.delta // 120, 'units'))
        win.bind('<Button-4>', lambda *_: canvas.yview_scroll(-1, 'units'))
        win.bind('<Button-5>', lambda *_: canvas.yview_scroll(1, 'units'))

        def show(entries):
            first = {}
            for folder, track, name, sd9, jingle, *older in entries:
                first.setdefault(folder, None if older and older[0] else track)    # an older version: none ticked
                ticks.append(tk.BooleanVar(value=track in wanted.get(folder, {first[folder]})))
                row = rows.grid_size()[1]
                if winsound:
                    play = ttk.Button(rows, text=PLAY, width=3, style='Row.TButton')
                    play.configure(command=lambda b=play, f=sd9: self.listen(b, lambda: f))
                    play.grid(row=row, column=0, padx=(0, 6), pady=1)
                ttk.Checkbutton(rows, text=name + (' [*]' if jingle else ''), variable=ticks[-1]).grid(
                    row=row, column=1, sticky='w')
        show(loops)

        def add():
            picked = filedialog.askdirectory(parent=win, title=self.t('loops_add'))
            contents = select_music.contents_of(picked) if picked else None
            more = select_music.offered(contents) if contents else []
            if not more:
                return picked and self.tell(self.t('loops_none', path=picked))
            if more[0][0] in versions:
                return self.tell(self.t('loops_have', name=more[0][2].split(' ')[0]))
            more = [x for x in more if x[0] not in versions]
            versions.update(x[0] for x in more)
            added.append(contents)
            loops.extend(more)
            show(more)
            win.update_idletasks()
            canvas.yview_moveto(1)
        buttons = ttk.Frame(body)
        buttons.pack(fill='x', pady=(10, 0))
        ttk.Button(buttons, text=self.t('loops_add'), command=add).pack(side='left')

        def save():
            chosen = {k: set(v) for k, v in wanted.items()}
            for folder in versions:
                chosen[folder] = {x[1] for x, v in zip(loops, ticks) if x[0] == folder and v.get()}
            select_music.write_wanted(megamix, chosen)
            for contents in added:
                select_music.add_source(megamix, contents)
            scanned = self.paths()['contents']
            win.destroy()
            saved(loops)
            self.convert_music(megamix, [f for f in [scanned] + older_folders(self.paths()) if f and Path(f).is_dir()])
        ttk.Button(buttons, text=self.t('cancel'), command=win.destroy).pack(side='right')
        ttk.Button(buttons, text=self.t('save'), command=save).pack(side='right', padx=6)
        self.place(win)
        win.grab_set()
        win.bind('<Destroy>', lambda e: e.widget is win and parent.winfo_exists() and parent.grab_set())

    def convert_music(self, megamix, contents):
        """The ticked menu loops into MEGAMIX/music now (select_music.py on the arcade packages' Python), logged."""
        if self.worker:
            return self.tell(self.t('loops_later'))
        cmd = [python_exe(), str(HERE / 'select_music.py'), str(megamix)] + [str(c) for c in contents]

        def run():
            code = self.execute(cmd, self.env())
            if not code:
                self.rebuild = True
            self.emit(self.t('loops_done') if not code else self.t('loops_failed'))
            self.events.put(('converted',))
        self.work(run)

    def qpro_window(self):
        """The player's own pictures for the Qpro (lincle_qpro_own.py): templates, what each file is good for, the figure with them."""
        if not self.paths()['qpro_pictures']:
            self.browse('qpro_pictures')
        folder = self.paths()['qpro_pictures']
        if not folder or self.worker:
            return
        tk, ttk = self.tk, self.ttk
        graphic = next(filter(None, map(arcade_import.lincle_graphics, older_folders(self.paths()))), None)
        out = config_file().parent / 'previews' / 'qpro'
        win = tk.Toplevel(self.root, background=BACK)
        win.title(self.t('q_title'))
        win.transient(self.root)
        win.resizable(False, False)
        body = ttk.Frame(win, padding=14)
        body.pack()
        ttk.Label(body, text=self.t('q_note'), wraplength=720, justify='left').pack(anchor='w')
        ttk.Label(body, text=self.t('q_folder', path=folder), wraplength=720, justify='left').pack(anchor='w', pady=(10, 6))
        files = ttk.Label(body, wraplength=720, justify='left')
        files.pack(anchor='w')
        shown = ttk.Frame(body)
        shown.pack(pady=10)
        bar = ttk.Frame(body)
        bar.pack(fill='x')
        buttons = [ttk.Button(bar, text=self.t(key), command=lambda write=write: check(write)) for key, write in (('q_write', True), ('q_again', False))]
        for button in buttons:
            button.pack(side='left', padx=(0, 6))
        said = ttk.Label(bar, wraplength=440, justify='left')
        said.pack(side='left', padx=8)
        pictures = []                            # [(its label, the figure's pictures)]

        def check(write=False):
            if self.worker:
                return
            for button in buttons:
                button.state(['disabled'])
            said.configure(text=self.t('q_busy'))
            cmd = [python_exe(), str(HERE / 'lincle_qpro_own.py'), folder] + ['--write'] * write + (['--graphic', str(graphic), '--out', str(out)] if graphic else [])

            def run():
                found = None
                if not any(self.execute(first, self.env()) for first in self.packages_first()):
                    r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', env=self.env(), creationflags=NO_WINDOW)
                    if r.returncode:
                        self.emit(r.stderr)
                    else:
                        found = json.loads(r.stdout)
                self.events.put(('qpro', checked, write, found))
            self.work(run)

        def checked(write, found):
            self.work_tools()
            if not win.winfo_exists():
                return
            for button in buttons:
                button.state(['!disabled'])
            said.configure(text='' if found else self.t('q_failed'))
            if not found:
                return
            if write:
                said.configure(text=self.t('q_written', files=', '.join(found['written'])) if found['written'] else self.t('q_kept'))
            states = {name: (state, values) for name, state, values in found['found']}
            files.configure(text='\n'.join(lincle_qpro_own.said(name, *states.get(name, ('absent', {})), TEXT[self.lang]) for name in lincle_qpro_own.FILES))
            for w in shown.winfo_children():
                w.destroy()
            pictures[:] = [(ttk.Label(shown), [tk.PhotoImage(master=win, file=f) for f in figure]) for figure in found['figures']]
            for label, _ in pictures:
                label.pack(side='left', padx=8)
            if not pictures:
                ttk.Label(shown, text=self.t('q_none' if graphic else 'q_no_arcade'), style='Quiet.TLabel').pack()
            self.place(win)

        def turn(n=0):
            if win.winfo_exists():
                for label, figure in pictures:
                    label.configure(image=figure[n % len(figure)])
                win.after(50, turn, n + 1)
        check()
        turn()

    def remod_coming(self, megamix):
        """ReMOD's patch is in MEGAMIX already, or this run installs it: the launcher then shows gauge auto shift."""
        return (Path(megamix) / 'remod' / REMOD_NAME).is_file() or bool(self.vars['remod'].get())

    def home_settings(self):
        for folder in filter(None, self.option_folders()):
            write_options(folder, lambda text: home_options(text, self.game))
        settings_mark(self.paths()['megamix'], self.game).write_text('1\n')
        self.emit(self.t('o_home', name=self.game.name))

    def store_options(self, o):
        """Into the PC folder's launcher.cfg and the PS2 storage's; onto the storage at the next Start if it is away."""
        megamix, card = self.option_folders()
        written = []
        try:
            for folder in filter(None, (megamix, card)):
                write_options(folder, lambda text: apply_options(text, o))
                written.append(str(folder / 'launcher.cfg'))
        except RuntimeError as e:
            self.tell(self.t('o_busy', path=e))
            return False
        except (OSError, ValueError) as e:
            self.tell(str(e))
            return False
        self.pending_options = None if card or not self.paths()['copy_to'] else o
        self.write(self.t('o_saved', paths=', '.join(written)))
        if self.pending_options:
            self.write(self.t('o_later'))
        self.save()
        return True

    # -- small things
    def ask(self, text):
        from tkinter import messagebox
        return messagebox.askyesno(self.t('title'), text, parent=self.root)

    def retry(self, text):
        from tkinter import messagebox
        return messagebox.askretrycancel(self.t('title'), text, parent=self.root)

    def tell(self, text, kind='showwarning'):
        from tkinter import messagebox
        getattr(messagebox, kind)(self.t('title'), text, parent=self.root)

    def env(self, ffmpeg=None):
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        if ffmpeg:
            env['PATH'] = str(ffmpeg) + os.pathsep + env.get('PATH', '')
        return env

    def emit(self, line):
        self.events.put(('line', line))
        if self.logfile and not BAR.fullmatch(line.strip()):
            self.logfile.write(line + '\n')
            self.logfile.flush()

    def execute(self, cmd, env):
        self.emit('> ' + subprocess.list2cmdline(cmd))
        self.proc = subprocess.Popen(cmd, cwd=HERE, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
                                     bufsize=1, creationflags=NO_WINDOW, start_new_session=not WINDOWS)
        for line in self.proc.stdout:
            self.emit(line.rstrip('\n'))
        code = self.proc.wait()
        self.proc = None
        return code

    def copy(self, src, dst):
        todo, size, same, kept = copy_plan(src, dst)
        self.emit(self.t('copy_plan', n=len(todo), gb='%.1f' % (size / 1e9), skip=same))
        if kept:
            self.emit(self.t('copy_kept', names=', '.join(kept)))
        free = free_gb(dst)
        if size / 1e9 > free:
            raise OSError(self.t('no_room', need='%.1f' % (size / 1e9), path=dst, free='%.1f' % free))
        for n, (rel, _) in enumerate(todo, 1):
            if self.cancel.is_set():
                return
            target = dst / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_name(target.name + '.copying')
            shutil.copy2(src / rel, tmp)
            os.replace(tmp, target)
            if n % 20 == 0 or n == len(todo):
                self.events.put(('count', n, len(todo)))
                self.emit(self.t('copying', done=n, total=len(todo)))

    def stop(self):
        if self.worker and self.ask(self.t('confirm_stop')):
            self.kill()

    def kill(self):
        self.cancel.set()
        proc = self.proc
        if proc and proc.poll() is None:
            if WINDOWS:
                subprocess.run(['taskkill', '/T', '/F', '/PID', str(proc.pid)], capture_output=True,
                               creationflags=NO_WINDOW)
            else:
                import signal
                os.killpg(proc.pid, signal.SIGTERM)

    def quit(self):
        if self.worker and not self.ask(self.t('confirm_quit')):
            return
        self.kill()
        self.save()
        self.root.destroy()

    def pump(self):
        try:
            while True:
                kind, *event = self.events.get_nowait()
                if kind == 'line':
                    m = BAR.search(event[0])
                    if not m or not BAR.fullmatch(event[0].strip()):
                        self.write(event[0])
                    if event[0].startswith(ISO_READY):
                        self.image = event[0][len(ISO_READY):]
                    if m and int(m.group(2)):
                        part = int(m.group(1)) / int(m.group(2))
                        if self.scan:
                            self.scan_bar['value'] = 1000 * part
                        else:
                            self.part(part)
                elif kind == 'count':
                    self.part(event[0] / event[1])
                elif kind == 'step':
                    self.at, self.total, step = event
                    self.done = {**{s: 'done' for s in self.done}, step: 'running'}
                    self.draw_plan(self.done)
                    self.status.configure(text=self.t('running', n=self.at + 1, total=self.total, step=self.t('s_' + step)))
                    self.part(0)
                elif kind == 'tools':
                    self.tools = event[0]
                    self.plan_now()
                elif kind == 'scanned':
                    self.scanned(event[0])
                elif kind == 'converted':
                    self.worker = None
                    if self.waiting:
                        self.waiting = False
                        self.settings_saved()
                elif kind == 'qpro':
                    self.worker = None
                    event[0](*event[1:])
                elif kind == 'end':
                    self.ended(event[0])
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    at, total, waiting, image = 0, 1, False, ''

    def part(self, fraction):
        """Overall progress: finished steps plus the share of the running one."""
        if self.job:
            self.progress['value'] = 1000 * (self.at + min(max(fraction, 0), 1)) / self.total


def main():
    if WINDOWS:
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    try:
        import tkinter as tk
        import tkinter.font  # noqa: F401
    except ImportError:
        message = 'OMNIMIX Builder needs Tk: run the Python installer again, choose Modify and tick "tcl/tk and IDLE".'
        if WINDOWS:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, message, 'OMNIMIX Builder', 0x10)
        sys.exit(message)
    root = tk.Tk()
    args = sys.argv[1:]
    job = args[1] if len(args) == 2 and args[0] == '--resume' and args[1] in JOBS else None
    zips = [a for a in args if a.lower().endswith('.zip') and Path(a).is_file()]       # dropped on this file
    Builder(root, job, zips[0] if zips else None)
    root.mainloop()


if __name__ == '__main__':
    main()
