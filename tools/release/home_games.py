"""The arcades that can be made into a PS2 game of their own (offdisc/launcher/home.h): what the import, the Builder and the ISO
have to know of each."""
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Home:
    key: str                                            # the Builder's tab and its settings
    name: str
    version: int
    style: str                                          # the folder of its own songs
    look: str                                           # skins/menus/<look>
    menus: str                                          # launcher.cfg
    frame: str
    voice: int                                          # voices/voices.txt
    songs: str                                          # its song list
    more: str                                           # what a dual-layer DVD has besides
    boot: str                                           # a number no real game has
    volume: str
    work: str                                           # the Builder's folder of converted songs; its own where the charts are others than SIRIUS's
    title: str                                          # of the page behind START, full width, 16 characters at most

    @property
    def tab(self):
        return self.name + ' CS'

    @property
    def options(self):
        return ['styleoff empress', 'menus ' + self.menus, 'frame ' + self.frame]


SIRIUS = Home('sirius', 'SIRIUS', 17, 'sirius', 'sirius', 'sirius_ps2', 'sirius', 3, 'sirius-ps2.txt', 'sirius-ps2-dl.txt', 'SLPM_573.17', 'SIRIUS', 'arcade-batch',
              'ＳＩＲＩＵＳ　ｆｏｒ　ＰＳ２')
RESORT = Home('resort_anthem', 'RESORT ANTHEM', 18, 'resort_anthem', 'resort_anthem', 'resort_anthem_ps2', 'resort_anthem', 4, 'resort-ps2.txt', 'resort-ps2-dl.txt', 'SLPM_573.18', 'RESORTANTHEM', 'arcade-batch-resort',
              'ＲＥＳＯＲＴ　ＡＮＴＨＥＭ')
LINCLE = Home('lincle', 'LINCLE', 19, 'lincle', 'lincle', 'lincle_ps2', 'lincle', 5, 'lincle-ps2.txt', 'lincle-ps2-dl.txt', 'SLPM_573.19', 'LINCLE', 'arcade-batch-lincle',
              'ＬＩＮＣＬＥ　ｆｏｒ　ＰＳ２')
HOMES = SIRIUS, RESORT, LINCLE
BY_KEY = {h.key: h for h in HOMES}


def older(root):
    """The folders of older songs that such a game has here."""
    from title_colours import LEFT_GREY
    return {s for s in LEFT_GREY if (Path(root) / 'songs' / s / 'index.txt').is_file()}


def home_of(root):
    """Which of them a MEGAMIX folder is, None for OMNIMIX's."""
    if not older(root):
        return None
    there = [h for h in HOMES if (Path(root) / 'songs' / h.style / 'index.txt').is_file()]
    return there[0] if there else SIRIUS


def of_list(paths):
    """Whose song list is among these names, None without one."""
    return next((h for h in HOMES for p in paths if re.split(r'[\\/]', str(p))[-1] == h.songs), None)
