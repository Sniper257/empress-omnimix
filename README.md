# EMPRESS OMNIMIX

**English** | [日本語](README.ja.md) | [한국어](README.ko.md)

OMNIMIX puts arcade IIDX songs on a real PS2. It adds the songs from the arcade styles that never had a PS2 release
to an [EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix) build. The songs come with their
keysounds, charts, title art and background movies. Leggendaria charts play as BLACK ANOTHER. OMNIMIX also adds
the arcade note skins and judgement skins.

## Start here

**You need a working EMPRESS MEGAMIX first.** OMNIMIX doesn't build a game from scratch. It adds arcade songs to a
MEGAMIX folder you've already made with the original project. If you don't have one yet:

1. Build it with [the MEGAMIX guide](https://github.com/marysiamzawka/empress-megamix/blob/main/docs/guide.md) and
   [the latest MEGAMIX release](https://github.com/marysiamzawka/empress-megamix/releases/latest).
2. Make sure it boots on your PS2.
3. Come back here.

You also need your own original EMPRESS disc and your own arcade data. Neither is included here.

> [!NOTE]
> OMNIMIX is an unofficial fan project. It is not affiliated with or endorsed by KONAMI, BEMANI, or the
> authors of EMPRESS MEGAMIX or ReMOD, so please don't send them OMNIMIX bug reports.

> [!WARNING]
> **This project is entirely vibe coded.** Its code was written by an AI (Claude). It was directed and tested by
> hand on a real PS2. Expect rough edges, and back up your MEGAMIX folder before importing. Use it at your
> own risk.

## Features

- Songs from every arcade style after the PS2 releases, with their keysounds and backing tracks
- BEGINNER and Leggendaria charts (Leggendaria plays as BLACK ANOTHER)
- Title, artist and genre art
- Song wheel titles coloured by the style each song comes from, for every PS2 and arcade style (EMPRESS's own
  titles keep their colours). Turn it off, or pick which styles are coloured and
  in what colour under **Title colours...** in the Builder
- Arcade lane covers for SUDDEN+ / LIFT: pick one under **Lane cover** in the launcher's Skin settings
- Arcade lane beams: pick a set under **Keybeams** in the launcher's Skin settings or in CUSTOMIZE PLAY SCENE. **Keybeam
  length** works with them too
- Background movies, including the animated layers that the arcade draws over them
- Arcade note skins and judgement skins, which you can pick in MEGAMIX's skin options
- Held notes: the arcade's looping light at the judge line (one look for charge notes and scratches, another for hell
  charge notes), and its judgement flashes for as long as the note is held
- Arcade note explosions under their arcade names (the ones EMPRESS also has are marked (AC)): pick one under
  **Explosion** in the launcher's Skin settings, which overrides the in-game choice for both players until set back to
  "in-game setting"
- Arcade folder voices: every style folder says its name when you open it. The launcher's **Folder voices**
  setting can also switch every folder (styles, levels, alphabet, DJ levels, clear lamps...) to either of the
  arcade's two narrators: ARCADE 1 or ARCADE 2.
- Arcade menu music on the song select screen: tick loops under **Select music loops...** in the Builder (song
  select, season, events, BPL, STEP UP ...; listen with ▶), then pick one under **Select music** in the launcher's
  Skin settings. **Add arcade folder...** there takes another version's loops (its songs are not imported); Save
  converts them. A loop's decide jingle replaces EMPRESS's decide sound when you pick a mode or song; a loop that has
  none keeps EMPRESS's
- Console-only songs that a later arcade version brought back (DOMINION, quell, GOLDEN CROSS ...) are listed once:
  the Builder's **Revived console songs** picks the console or the arcade version (found from your own files: same title and matching charts)
- Song previews on the song wheel: rest on a song for half a second to hear its arcade preview once before the select
  music returns, for imported songs and
  for the disc songs that are also in your arcade data (Builder: **song previews**, about 1.5 GB; untick to save space)
- Songs with different keysounds per difficulty play the right sounds on each chart
- Personal-best graphs and the score percentage for imported songs
- OMNIMIX Builder: every step in one window, in English, Japanese or Korean
- [ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) support (highly recommended)

## What you need

- **A built EMPRESS MEGAMIX folder** on your PC (see above), with any CS discs you want already added.
- **Your EMPRESS ISO**, the same one you built MEGAMIX from.
- **Your arcade IIDX data**, IIDX 28 BISTROVER or newer: the game's folder, or the `contents` folder in it. That one holds
  `data` and, for an omnimix, `data_mods`.
- **[Python](https://www.python.org/downloads/) 3.10 or newer.** On Linux or macOS, use `python3` instead of `py`
  throughout this guide.
- **[ffmpeg](https://ffmpeg.org/download.html)**, installed so that typing `ffmpeg` in a terminal works.
- **Disk space**: the converted songs need a lot of room on your PC and on the PS2 storage. Check your free space
  before you start.
- **Storage for the PS2**: a USB drive or an MMCE device (such as SD2PSX) formatted as **exFAT** or **FAT32**. For the complete
  song list, use an SD card or USB drive of at least **128 GB**.

Converting the songs may take a long time, depending on your PC. You can stop at any time with Ctrl+C. Running
the same command again carries on where it stopped.

## 1. Download OMNIMIX

Download `omnimix.zip` from
[the latest OMNIMIX release](https://github.com/sniper257/empress-omnimix/releases/latest).
Extract it into a new folder of its own, for example `D:\omnimix`. Keep its files together: every command in this
guide runs in that folder.

Open a terminal in that folder: in File Explorer, type `cmd` in the address bar and press Enter. Then install the
Python packages that the import needs:

```
py -m pip install -r requirements-arcade.txt
```

To update OMNIMIX later, use **Update** in the Builder, or extract the new release over this folder.

## The easy way: OMNIMIX Builder

`OMNIMIX Builder.pyw` in that folder does everything on this page in one window. Double-click it. It only needs Python:
it installs the packages it uses itself, and ffmpeg too on Windows. It has four tabs: **OMNIMIX** for everything below,
**SIRIUS CS**, **RESORT ANTHEM CS** and **LINCLE CS** (further down). Choose a job:

- **Full install:** from your ISOs to a playable folder in one go. Choose a new folder, your EMPRESS ISO and, if you have them,
  your arcade `contents` folder and ReMOD's zip. Your other supported PS2 discs are found beside the EMPRESS ISO.
- **Update:** a new `omnimix.zip` in your Downloads folder is found by itself. The Builder updates itself first, then your
  MEGAMIX folder.
- **Add songs:** from a newer arcade game, or from more PS2 discs. If the game is newer than this release knows, you can
  name its song folder. **Arcade songs** says which: every song, or only the new ones of SIRIUS, Resort Anthem and Lincle
  (the numbers in `song-list.txt` beside the Builder). Songs imported earlier stay.
- **Add BGAs, skins and previews:** background movies, note and judgement skins, explosions, lane covers, keybeams, song previews,
  menu music and folder voices for the songs you already have. Tick what you want; the rest stays as it is.
  With the Resort Anthem or Lincle folder among the older arcades', the songs up to theirs get their original titles and title cards,
  and with Resort Anthem's their original videos.
- **Settings:** video mode, skins, lane cover, keybeams, music and song folders. The song list is only rebuilt when it has to be.
- **Copy to PS2 storage:** only new and changed files. It never deletes anything, and it never replaces the settings that
  the PS2 saved on the storage.
- **Advanced:** choose the steps yourself.

Each page lists what will happen and what is still missing before you press **Start**. You can stop at any time, and the
next Start carries on.

### SIRIUS CS

The Builder's second tab makes SIRIUS a PS2 game of its own, apart from your MEGAMIX folder. Choose a new folder for it, your EMPRESS ISO,
your arcade `contents` folder, the SIRIUS arcade's folder and ReMOD's zip, and press **Start**: it goes all the way to a finished ISO. Press
**Start** again later to update it. The folder also works on USB or MMCE storage. A SIRIUS PS2 folder you made earlier moves to this tab by itself.

- **Songs:** SIRIUS's own songs in its folder, and in OLD VERSION the older songs that its
  CLASS MODE and expert courses need (`sirius-ps2.txt`). They all come from the arcade folder, so no other disc is needed.
  EMPRESS's own songs start switched off; the settings can bring them back.
- **Which DVD:** without a tick it is made for an ordinary DVD (4.7 GB, 179 songs). **For a dual-layer DVD** (8.5 GB) adds the 109 other songs of the
  arcade's PARTY MODE (`sirius-ps2-dl.txt`), which then has its own list to the last song, and gives the older songs a folder for each style.
  The same folder can change from one to the other: tick or untick it and press **Start**. To burn it, open the `.dvd` file beside the ISO in
  ImgBurn, not the ISO: it says where the second layer begins.
- **A readme of your own:** choose a text file under **More files** (or in **Make the ISO**) and it is put on the disc as `README.TXT`.
- **Unlocks:** eleven home version songs and PARALLEL ROTATION's songs are won by playing. To open them with a code, spell a word on song
  select: press SELECT on a song that begins with each letter in turn. SIRIUS opens the home version songs and PARTY MODE's, ROTATION the
  event's, SNIPER everything: all songs, the play frames, the gallery and PARTY MODE's events. To try the conditions out: TEST makes one song or course enough for all of them, and a hundredth of PARTY MODE's fans, until
  the PS2 is started again; RELOCK takes back all that was won, but no scores (what they are enough for is won again after the next song).
  AUTO has every song played for you and counts it as your own play, scores and unlocks too, until you spell it again or the PS2 is started again.
- **Black ANOTHER:** a fourth chart for some songs (23 on the ordinary DVD, 56 on the dual-layer one), in FREE on a page of its own after
  ANOTHER. A song's opens when its ANOTHER is cleared, and the page appears with the first. Most are in the arcade folder; thirteen are
  only on the home discs, so keep the DJ TROOPERS and PREMIUM BEST ISOs beside the EMPRESS one if you have them.
- **Videos:** the older songs have the video of the home version they were on, with what the PS2 drew over it, if that disc's ISO is beside the
  EMPRESS one. **Resort Anthem arcade folder** (optional) gives SIRIUS's own songs and the rest their original videos, and all of them their titles
  and title cards.
- **PARTY MODE:** the arcade's six events with their stories, after BEGINNER in the main menu, for one player on either side. Three songs
  bring fans, and enough of them win the event and open the next. The arcade's songs that are not installed have others in their place.
  The last event opens a song for all modes, each one pictures in GALLERY. The songs are played on the arcade's stage, with its gauge
  and Celica or Shiro reacting to your judgements, always with the narrow lane and without the score graph.
- **Pictures:** GALLERY has 50 of SIRIUS's own pictures, won by what they show. **Your own SIRIUS gallery picture** puts a PNG of yours in place 48.
  **INFINITAS logo** (a PNG with a clear background) stands over the titles of the eleven home version songs, which came to IIDX with it; without
  it they have SIRIUS's. The two songs of Resort Anthem have that game's.
  **Your own PARTY MODE sprites** takes a folder with `iroha.png` (228 x 434) and `lilina.png` (160 x 442) for event 4's story, or one for each
  expression: `iroha_` or `lilina_` and `kihon`, `kitanaimono`, `sekimen`, `sugasuga1`, `sugasuga2`, `utagai`, `uwa`, `nannya` (Iroha) or `nani` (Lilina).
- **The ISO:** one disc image, SLPM-57317 (a number no real game has), that
  starts straight in the game: no launcher, ReMOD in it, SIRIUS's frame and the classic LIFT. Hold START while it loads to choose the
  resolution (480i, 480p, 480p with the game's own 448 lines), to set up USB
  controllers (with a PS2 pad the first time) and to turn ACCURACY MODE on; the memory card keeps it all. It plays in
  PCSX2, and on a PS2 that can start copied discs (FreeDVDBoot, MechaPwn, a modchip). It holds your own games' data: keep it to yourself.
- **ACCURACY MODE:** a folder on that START page; its light is on while the mode is. The game is then what its own PS2 version
  would have been: all that EMPRESS has, HAZARD too, with what its arcade brought, and nothing that came later or that we added: no floating hi-speed, R-RANDOM, EX-HARD, ASSIST EASY, ReMOD option page, lane brightness, beam length or kinds of notes, and no FAST
  and SLOW on the results. EX-HARD clears show as HARD CLEAR. What you had chosen acts as its plain neighbour (EX-HARD as HARD, R-RANDOM as
  RANDOM) and is back when the mode is off, and a new HARD CLEAR never takes an EX-HARD CLEAR away. RESORT ANTHEM CS and LINCLE CS have it
  too, each by its own arcade: LINCLE keeps EX-HARD and its kinds of notes.

### RESORT ANTHEM CS

The third tab does the same for Resort Anthem. Choose a new folder for it, your EMPRESS ISO, your arcade `contents` folder, the Resort Anthem
arcade's folder and ReMOD's zip, and press **Start**: it goes all the way to a finished ISO. Press **Start** again later to update it. Its
folder, settings, ISO and save are its own: it never touches those of SIRIUS CS. Give the two arcade folders their own lines: the songs come
from the newer game (IIDX 28 or later), the menus, sounds, videos and titles from Resort Anthem's. If they are swapped, the page says so.

- **Songs:** Resort Anthem's own songs in its folder, and in OLD VERSION the older songs that its courses need (`resort-ps2.txt`). They keep
  the charts and levels of your newer arcade data. EMPRESS's own songs start switched off; the settings can bring them back.
- **Which DVD:** without a tick it is made for an ordinary DVD (4.7 GB, 184 songs). **For a dual-layer DVD** (8.5 GB) adds 66 songs from all
  five levels of the arcade's STORY (`resort-ps2-dl.txt`), 250 in all, and gives the older songs a folder for each style. To burn it, open
  the `.dvd` file beside the ISO in ImgBurn, not the ISO.
- **Unlocks:** 29 songs are won by playing. The two tours open song by song for every second song with AA; two songs belong to STORY, three to
  the extra stages. The eleven home version songs came to INFINITAS from other BEMANI games, and each is won by something of its own: a class,
  a course cleared, five clears with MIRROR, a STANDARD game with all three songs cleared, an EXTRA STAGE reached, and more. Codes work as in
  SIRIUS CS: RESORT opens the home version songs, TRAVEL the tours and the event's songs, ANTHEM everything; TEST makes all of it easy to win,
  RELOCK takes it back, DEMO plays every song for you as AUTO does there.
- **The ISO:** one disc image, SLPM-57318 (a number no real game has), that starts straight in the game, with ReMOD in it. Hold START while it
  loads for the same settings as SIRIUS CS's. It plays in PCSX2, and on a PS2 that can start copied discs. It holds your own games' data: keep
  it to yourself.

### LINCLE CS

The fourth tab does the same for Lincle: a new folder of its own, your EMPRESS ISO, your arcade `contents` folder, the Lincle arcade's folder and
ReMOD's zip. Its folder, settings, ISO and save are its own. The songs come from the newer game (IIDX 28 or later), the menus, sounds, videos and
titles from Lincle's.

- **Songs:** Lincle's own songs in its folder, and in OLD VERSION the older songs that its courses need (`lincle-ps2.txt`). They keep the charts
  and levels of your newer arcade data. EMPRESS's own songs start switched off; the settings can bring them back.
- **Which DVD:** without a tick it is made for an ordinary DVD (4.7 GB, 189 songs). **For a dual-layer DVD** (8.5 GB) adds 61 songs of STEP UP
  (`lincle-ps2-dl.txt`), 250 in all, and gives the older songs a folder for each style. To burn it, open the `.dvd` file beside the ISO in
  ImgBurn, not the ISO.
- **STEP UP:** the arcade's road from April to March, for one player. Each of its five levels has songs of its own for every month, and three
  cleared ones lead one place on. Songs that are not installed have others as hard in their place.
- **LINCLE KINGDOM:** a STANDARD game for one player begins on the kingdom's map. Cleared songs beat its enemies and bring experience, and three
  songs and the EXTRA STAGE that have something in common bring a piece of a boss. Beaten bosses can be played in every folder.
- **DELLAR SHOP:** a row of CUSTOMIZE to dress your figure and to spend the DELLAR that every cleared song brings. Parts cost what they did on the
  arcade's web site; some ask for a song or a boss first, and STEP UP's are only won there. Under ITEMS are the kingdom's necklace (more DELLAR),
  ring (more experience) and amulet (bosses ask for a lower DJ LEVEL), each level after the one before it. What else
  CUSTOMIZE offers is for sale there too, from lane covers to voices: until it is bought, CUSTOMIZE has a question mark in its place. Two frames and
  two voices can also be won. What you had chosen before there was a shop stays yours. Two parts are left out on purpose and their places are empty. **Your own Qpro pictures** under **More files** takes pictures of yours for
  them; **Templates and preview** writes the sheets to draw on. A folder with a PNG
  for each piece (`july-body/qp_arm_l.png`) does as well.
- **Unlocks:** 22 songs are won by playing: nine from the bosses, ten from the kingdom's levels, two in the extra stages, one by an outfit. Two of the
  play frames are won from bosses, two narrators by a FULL COMBO. Codes work as in SIRIUS CS: LINCLE opens all months of STEP UP, KINGDOM the
  kingdom's songs and its second map, QPRO everything; TEST makes all of it easy to win, RELOCK takes it back, but not your DELLAR or what it bought;
  DEMO plays every song for you as AUTO does there.
- **Videos:** **Resort Anthem arcade folder** (optional) gives the older songs their original videos.
- **The ISO:** one disc image, SLPM-57319 (a number no real game has), that starts straight in the game, with ReMOD in it. Hold START while it
  loads for the same settings as SIRIUS CS's. It plays in PCSX2, and on a PS2 that can start copied discs. It holds your own games' data: keep
  it to yourself.

## 2. Update your MEGAMIX to OMNIMIX

Arcade songs need the OMNIMIX launcher. In the same terminal, run:

```
py megamix.py update "D:\ISOs\EMPRESS DVD1.iso" "D:\MEGAMIX"
```

Use your own paths: your EMPRESS ISO first, then your MEGAMIX folder. Your songs, settings and saves are kept.

## 3. Import the arcade songs

In the same terminal, run:

```
py arcade_import.py "E:\arcade\contents" "D:\MEGAMIX" --out "D:\arcade-batch"
```

- The first path is your arcade `contents` folder. The second is your MEGAMIX folder.
- `--out` is where the converted songs and their work files are kept. **Always give it, and put it on your PC,
  outside the MEGAMIX folder.** It lets a stopped run carry on, and a later re-install only copies songs instead
  of converting them again.
- To import only some styles, add `--style` with their version numbers, for example `--style 20-25`. The import
  starts at version 17.
- If your arcade data has styles that are newer than the tools know, the import asks for each one's name before
  converting.
- Earlier styles come from MEGAMIX itself: to add their songs, build MEGAMIX with the matching PS2 discs. Arcade
  songs are not merged into those styles' folders.

One command does everything, in this order:

1. converts the songs and installs them into your MEGAMIX folder
2. adds the arcade note skins, judgement skins and note explosions
3. adds the arcade folder voices and song select music
4. makes the background movies

Movies with animated layers take the longest to make. To play sooner, add `--skip-movies` the first time.
Later, run the same command without it to make the movies. Movies you already have are kept.

Some songs are skipped with a message. For example, a song is skipped if its sounds are too big for the PS2's
sound memory. Everything else carries on. `batch.json` in your `--out` folder lists every song and its result.

To add songs later, such as a new style, run the same command again. Songs that are already done are skipped.

## ReMOD (highly recommended)

[ReMOD](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) by RetroGamerMatsu adds options from the later
arcade styles, such as LIFT, R-RANDOM, EX-HARD, ASSIST EASY and its detail options (FAST/SLOW, floating hi-speed and
more). OMNIMIX applies ReMOD's PCSX2 patch for EMPRESS itself at boot, so ReMOD works on a real PS2 too.

1. From [ReMOD v0.5.2](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher/releases/tag/v0.5.2), download **`PS2_IIDX_ReMOD_pnach_PCSX2.zip`**. OMNIMIX is made for v0.5.2.
   ReMOD's EMPRESS MEGAMIX download (the `remod` folder for `MEGAMIX/mods`) is for the original MEGAMIX and doesn't
   work with OMNIMIX: the launcher skips it and says so. Use the PCSX2 pnach even on a real PS2.
2. In your MEGAMIX folder, create a folder named `remod`.
3. Open the zip's `PS2 IIDX ReMOD pnach (PCSX2)` folder. Copy **`SLPM-55221_44111A43.pnach`** (the EMPRESS patch)
   into the `remod` folder, keeping that name. The full path is `MEGAMIX\remod\SLPM-55221_44111A43.pnach`.

**Don't patch your EMPRESS ISO with ReMOD.** OMNIMIX needs the unmodified ISO; it applies the patch itself.

There's no setting to turn on. When the patch is there, the launcher does three things at every boot:

- applies the patch
- shows a **Gauge auto shift** option on its main menu
- hides MEGAMIX's own versions of the features that ReMOD replaces

In play, SELECT switches between FLOATING and CLASSIC hi-speed (ReMOD's own toggle).

To stop using ReMOD, delete the `remod` folder.

If ReMOD doesn't seem to load, check `launcher.log` (see [Getting a log](#getting-a-log)). Its lines that start
with `ReMOD:` say whether the patch was found and applied.

## 4. Build the song list cache on your PC (highly recommended)

Without a cache, the PS2 builds the song list itself on its first boot. With the full library that can take an
hour or more. Your PC does the same work in a few minutes, and the PS2 then boots straight in.

In the same terminal, give your MEGAMIX folder:

```
py megamix.py cache "D:\MEGAMIX"
```

The cache works wherever the folder ends up: you can move
it between USB and either MMCE slot later, or rename it, without building the cache again.

Build the cache again after you import songs or skins, update OMNIMIX, add or remove ReMOD, or change the frame.
Other settings, such as note and judgement skins, video mode, autosave, folder voices, select music and lane brightness, don't need
a new cache. If you changed
settings on the PS2, copy its `launcher.cfg` back to your PC folder first. Keep logging off (`debug 0` in
`debug.cfg`) on a PS2 that should use the cache.

## 5. Copy to your PS2 storage

Work on the copy on your PC. Then copy the whole MEGAMIX folder to your USB drive or MMCE device. Use **Eject** in
Windows before you unplug the drive.

Keep the MEGAMIX folder on your PC as your master copy. If the PS2 storage ever has a problem, you can simply copy
it over again. If you ran the import without `--out`, MEGAMIX has an `arcade-batch` folder inside it. Don't copy
that folder to the PS2 storage: the game doesn't use it, and it's very large.

## 6. Play

Launch `MEGAMIX.ELF` from your homebrew launcher, as with MEGAMIX. With the cache from step 4 it starts straight
away. Without it, the first boot after adding songs builds the song list and can take a long time; later boots
are fast.

**Don't switch the PS2 off while the song list is building.** The launcher writes to the storage during this step.
Cutting the power can damage the drive's filesystem.

## Known issues

- Some songs may freeze while loading because of the PS2's memory limits.
- Some background movies can play slightly out of sync with the music.
- Scrolling the song list can be slow with the full library.
- A few songs are too large for the PS2's sound memory and are skipped during the import.

## Troubleshooting

- **A command says a folder is missing or invalid:** check the two paths you gave `arcade_import.py`. The first must
  be the folder that holds `data`. The second must be your MEGAMIX folder, which holds an `EMPRESS` folder.
- **`ffmpeg` not found:** install it, then open a new terminal so that it's on the PATH.
- **The import stopped or the PC restarted:** run the same command again.
- **"Build failed" on the PS2:** turn logging on (see [Getting a log](#getting-a-log)) and boot again. The last lines
  of `launcher.log` say what went wrong.
- **"Memory-card Game ID switch did not complete" (SD2PSX and other MMCE devices):** the first time, the device creates
  the memory card, and the launcher waits up to a minute for it. If it still shows this, let the device finish, then
  reboot the PS2.
- **"cannot write" errors, or files that stay read-only:** the drive's filesystem may be damaged. Check the drive
  in Windows: right-click it, then Properties > Tools > Check. Then copy the MEGAMIX folder over again from your PC.
- **Beeps, long high tones or crackles in songs that played fine before:** the files on the PS2 storage are likely
  damaged. Copy the MEGAMIX folder over again from your PC. If you copied your `--out` folder or your MEGAMIX folder
  off that drive, delete the `--out` folder and import again.

Report OMNIMIX bugs on [this project's issues page](https://github.com/sniper257/empress-omnimix/issues). Include
`launcher.log` from your MEGAMIX folder and the song's name.

### Getting a log

The launcher writes `launcher.log` only when logging is turned on, as in MEGAMIX. To turn it on, make a text file
named `debug.cfg` in your MEGAMIX folder containing these lines, then boot once:

```
debug 1
launcherlog 1
inputlog 0
```

When you're done, change `debug 1` to `debug 0`, or delete the file. With logging on, the launcher doesn't use its
prepared build, so boots take longer.

## Building from source

The release is built on Linux x86-64 with Python 3.13 or later, Docker and zstd:

```sh
docker pull ps2dev/ps2dev@sha256:5476fdfbf34d35eb644fde0a6f6533fb554a4a8171ce53dad7cd1df6077dfb05
python ci/build_builder.py --work-dir /tmp/omnimix-build --output dist/omnimix.zip
```

Use a new `--work-dir` for each build. For a build without network access, add
`--offline --dependencies /path/to/dependencies`.

## Credits

- [EMPRESS MEGAMIX](https://github.com/marysiamzawka/empress-megamix), which this project builds on
- [bemaniutils](https://github.com/DragonMinded/bemaniutils) by DragonMinded, for reading arcade archives and
  drawing the animated layers (public domain)
- [PS2 IIDX ReMOD Patcher](https://github.com/RetroGamerMatsu/PS2_IIDX_ReMOD_Patcher) by RetroGamerMatsu
- [EMPRESS MEGAMIX Fix Patcher](https://github.com/saboten731/empress-megamix-fix-patcher) by saboten731 (v1.3-rc),
  whose fixes 01–06 and 09 are built in

See [NOTICE.txt](NOTICE.txt) and [LICENSE](LICENSE) for licences.
