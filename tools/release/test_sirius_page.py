"""The ISO's page: what sirius_page.py makes is what launcher/disc_boot.c shows."""
import json
import re
import struct
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image

import page_font
import sirius_page as P

OFFDISC = Path(__file__).resolve().parents[1] / 'offdisc'


class Page(unittest.TestCase):
    def setUp(self):
        self.header = (OFFDISC / 'launcher/disc_game.h').read_text(encoding='utf-8')
        self.number = {k: int(v) for k, v in re.findall(r'#define (\w+) (\d+)\b', self.header)}

    def test_the_pictures_are_in_the_order_they_are_asked_for(self):
        names = re.search(r'enum \{ (PG_TOP.*?), PG_NAME', self.header)[1].split(', ')
        self.assertEqual([n[3:].lower() for n in names], list(P.PARTS))
        self.assertEqual(len(P.FOLDERS), self.number['DG_FOLDERS'])
        self.assertTrue(P.current(P.packed([Image.new('RGBA', (1, 1))] * P.PICTURES)))
        self.assertFalse(P.current(P.packed([Image.new('RGBA', (1, 1))] * (P.PICTURES - 1))))
        self.assertLessEqual(len(P.VALUES), self.number['DG_VALUES'])

    def test_usb_controllers_work_the_page(self):
        boot = (OFFDISC / 'launcher/disc_boot.c').read_text(encoding='utf-8')
        main = boot[boot.index('int main(void)'):]
        self.assertLess(main.index('mui_load(SETTINGS_ROOT);'), main.index('controllers_wait(1); usb_start();'))               # the console's own controllers first
        self.assertLess(main.index('usb_start();'), main.index('game_read(p->file.at'))      # they are found while the game is read
        self.assertIn('navigation(!mui_capture)', boot)                                       # a key that is being bound does nothing else
        self.assertIn('usb_set() && (wheel.usb || wheel.frame & 1) ? PG_CLEAR : 0', boot)
        self.assertNotIn('PG_HYPER', boot + self.header)

    def test_the_menu_in_the_game_keeps_what_is_set(self):
        menu = (OFFDISC / 'mod_menu.c').read_text(encoding='utf-8')
        self.assertIn('if(menu.edit)menu.edit=0;else if(menu.page!=MENU_HOME)menu_back();else menu_close(menu.page==MENU_LOOKS&&!menu.error);', menu)     # after a failed save BACK leaves without
        self.assertIn('{menu.edit?"CHANGE":"MOVE","SELECT","BACK"}', menu)

    def test_a_value_has_the_name_of_what_it_sets(self):
        builder = (OFFDISC / 'cache_builder.c').read_text(encoding='utf-8')
        self.assertEqual([name for _, name in re.findall(r'image_mode\(f,"(\w+)","([^"]+)"', builder)], [*(name for name, _ in P.VALUES), *(card[2] for card in P.ACCURACY)])
        self.assertEqual(re.findall(r'"(\w+)","[^"]+",was,VIDEO_DIR\[(\d)\]', builder), [('480p480', '2'), ('480p', '1')])
        self.assertEqual(re.findall(r'image_option\(f,"(\w+)"', builder), ['resolution', 'accuracy'])      # as disc_boot.c counts them
        boot = (OFFDISC / 'launcher/disc_boot.c').read_text(encoding='utf-8')
        self.assertIn('enum { OPTION_RESOLUTION, OPTION_ACCURACY };', boot)
        self.assertIn('enum { RESOLUTION, USB_CONTROLLERS, ACCURACY_MODE, START_GAME };', boot)
        self.assertEqual(P.ACCURACY[0][1], P.FOLDERS[2])

    def test_the_file_is_what_the_program_reads(self):
        data = P.packed([Image.new('RGBA', (3, 2), (1, 2, 3, 255)), Image.new('RGBA', (5, 1))])
        self.assertEqual(struct.unpack_from('<4s7I', data), (b'PAG1', 2, 3, 2, 128, 5, 1, 256))
        self.assertEqual((data[128:132], len(data) % 128), (b'\1\2\3\x80', 0))
        self.assertIn('0x%xu' % struct.unpack('<I', b'PAG1'), self.header)

    def test_its_words_need_no_more_than_an_installation_has(self):
        held = [{b['ref']['bytes']: mock.MagicMock() for b in json.loads((Path(P.__file__).parent / name).read_text(encoding='utf-8'))['bases']}
                for name in ('folder_recipes.json', 'text_sprites.json')]
        line = Image.new('RGBA', (8, 8), (9, 9, 9, 255))
        with mock.patch.object(P.arcade_style, 'base_containers', return_value=held[0]), mock.patch.object(P.X, 'base_containers', return_value=held[1]), \
                mock.patch.object(P, 'coloured', return_value=line), mock.patch.object(P.X, 'sprite'), mock.patch.object(P, 'FT'), \
                mock.patch.object(P.T, 'Container'), mock.patch.object(P.arcade_style, 'sprite'):
            self.assertEqual(len(P.words(None, 'megamix')), 2 * len(P.FOLDERS) + 1 + 2 * len(P.VALUES))

    def test_the_letters_are_what_the_program_reads(self):
        data = page_font.packed()
        self.assertEqual([self.number[k] for k in ('DG_FONT_W', 'DG_FONT_CELL', 'DG_FONT_AT')], [page_font.SHEET, page_font.CELL, page_font.FONT_AT])
        height, = struct.unpack_from('<I', data)
        self.assertEqual(len(data), page_font.FONT_AT + height * page_font.SHEET * 4)
        self.assertLessEqual(4 + 95 * 10, page_font.FONT_AT)

    def test_every_word_of_the_page_can_be_written(self):
        import sirius_letters
        said = set()
        for name in 'disc_boot.c', 'usb_input_ui.h':
            source = (OFFDISC / 'launcher' / name).read_text(encoding='utf-8')
            for line in re.findall(r'(?:text\w*|row|snprintf|page_draw)\([^;]*', source):
                said |= set(''.join(re.sub(r'%\w+|\\.', '', t) for t in re.findall(r'"([^"]*)"', line)).upper())
        self.assertEqual({c for c in said if c not in sirius_letters.HEADS}, set())


if __name__ == '__main__':
    unittest.main()
