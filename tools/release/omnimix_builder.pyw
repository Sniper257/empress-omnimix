"""OMNIMIX Builder: the README's steps in one window.

Double-click to run (Windows: pythonw). Each step runs the release's own command line tools beside this file:
  1. megamix.py update        EMPRESS ISO -> the OMNIMIX launcher in your MEGAMIX folder
  2. ReMOD                    the EMPRESS .pnach from ReMOD's pnach zip into MEGAMIX/remod
  3. arcade_import.py         arcade songs, skins and movies
  4. megamix.py cache         the launcher cache, for the PS2 path the folder is played from
  5. copy                     new and changed files to the PS2 storage; its own settings are never overwritten
"""
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import zipfile
from pathlib import Path, PurePosixPath, PureWindowsPath

import arcade_voices
import select_music
import title_colours as TC

try:
    import winsound                    # the select music's play buttons: Windows only
except ImportError:
    winsound = None
PLAY, STOP = '\u25b6', '\u25a0'

HERE = Path(__file__).resolve().parent
REMOD_NAME = 'SLPM-55221_44111A43.pnach'
REMOD_ZIP = 'PS2_IIDX_ReMOD_pnach_PCSX2.zip'
COVER_WIDTH = 334                       # omnimix_preview's tall lane cover (arcade 434 x 726), with a little room
MEGAMIX_REMOD = 'name PS2 IIDX ReMOD'          # mods/<dir>/mod.txt of ReMOD's build for the original MEGAMIX
DEVICES = (('mmce0', 'mmce0:'), ('mmce1', 'mmce1:'), ('usb', 'mass:'))
# Written by the PS2: a copy never replaces them on the storage
PS2_OWNED = {'launcher.cfg', 'launcher.cfg.pending', 'debug.cfg'}
PS2_OWNED_PREFIX = ('controllers.',)
PS2_OWNED_SUFFIX = ('.log',)
PACKAGES = {'import': ('numpy', 'PIL', 'fontTools', 'numba'), 'cache': ('wasmtime',)}
WINDOWS = os.name == 'nt'
NO_WINDOW = 0x08000000 if WINDOWS else 0

TEXT = {
    'en': dict(
        title='OMNIMIX Builder', language='Language', files='Folders and files', megamix='MEGAMIX folder',
        iso='EMPRESS ISO', contents='Arcade contents folder', work='Work folder', remod='ReMOD pnach zip',
        optional='optional', ps2='PS2', device='Played from', mmce0='MMCE slot 1', mmce1='MMCE slot 2',
        usb='USB drive', copy_to='Copy to PS2 storage', game_path='PS2 path', steps='Steps',
        s_update='Update MEGAMIX to OMNIMIX', s_remod='Install ReMOD', s_import='Import arcade songs',
        movies='make background movies', skins='note skins, judgement skins, explosions',
        previews='song previews', revived='Revived console songs:', revived_console='console versions', revived_arcade='arcade revivals', s_cache='Build the song list cache',
        s_copy='Copy to PS2 storage', start='Start', stop='Stop', open_log='Open log', log_failed='Cannot open {path}: {error}', crashed='Something went wrong: {error}\nThe details are in the log.', browse='Browse...',
        ready='Ready.', done='Done. Everything finished.', failed='Stopped: {step} failed. See the log.',
        stopped='Stopped.', running='Step {n} of {total}: {step}', confirm_stop='Stop the running step?',
        confirm_quit='A step is still running. Stop it and quit?', nothing='Tick at least one step.',
        need='{what} is needed for "{step}".', no_empress='{path} is not a built MEGAMIX folder.',
        no_data='{path} has no data folder: choose the arcade "contents" folder.',
        work_inside='The work folder must be outside the MEGAMIX folder.',
        same_copy='"Copy to PS2 storage" is the MEGAMIX folder itself: leave it empty.',
        bad_path='The PS2 path must look like mmce0:/MEGAMIX/ or mass:/MEGAMIX/.',
        missing_pkgs='These Python packages are missing: {names}\n\nInstall them now?',
        no_ffmpeg='ffmpeg was not found. It is needed for keysounds and movies.\n\nInstall it now with winget?',
        no_ffmpeg_manual='ffmpeg was not found. Install it so that typing ffmpeg in a terminal works, '
                         'or put ffmpeg.exe in this OMNIMIX folder, then press Start again.',
        low_space='Only {free} GB is free on {drive}. Importing every song needs much more room. Carry on?',
        not_ps2_fs='{path} is on a {fs} drive. The PS2 reads only exFAT or FAT32 drives. Carry on anyway?',
        no_room='{need} GB more is needed on {path}, but only {free} GB is free.',
        remod_missing='{name} is not in {path}. Give ReMOD\'s {zip} or that .pnach file.',
        remod_megamix='{path} is ReMOD for the original MEGAMIX, which does not work with OMNIMIX. '
                      'Give ReMOD\'s {zip} (the PCSX2 pnach) instead: OMNIMIX applies it on a PS2 too.',
        remod_off='MEGAMIX/mods/{dir} is ReMOD for the original MEGAMIX: turned off (OMNIMIX uses MEGAMIX/remod/{name})',
        s_pip='Install Python packages', s_ffmpeg='Install ffmpeg', copying='{done} of {total} files copied',
        copy_plan='Copying {n} new or changed files ({gb} GB); {skip} kept as they are',
        copy_kept='Kept the PS2 storage\'s own {names}',
        settings_from='Using the settings from {path}',
        options='Launcher options...',
        o_title='Launcher options',
        o_note='The launcher settings, written to launcher.cfg before the cache is built. Song folders are built into the cache: changing them later on the PS2 makes it build again. Everything else can be changed on the PS2 any time.',
        video='Video',
        notes='Notes',
        judge='Judgement',
        autosave='Autosave',
        autosave_native='native exits',
        autosave_batch='after play',
        autoboot='Autoboot', autoboot_off='off: the launcher menu', autoboot_on='on: hold START for the menu',
        voices='Folder voices', music='Select music', no_listen='Cannot play it: {error}',
        voices_listen='Listen...', voices_title='Folder voices', close='Close',
        voices_note='The arcade\'s folder voices in {folder}, the newest arcade data found: its current narrator '
                    'and the previous version\'s, as the Folder voices choices offer them; \u2014 means that narrator '
                    'has no voice for it.', voices_current='current', voices_previous='previous',
        voices_none='No arcade data to listen from: choose the arcade folder in the main window first.',
        loops='Select music loops...', loops_title='Select music loops',
        loops_note='Arcade menu music (song select, season, events, BPL, STEP UP ...) for the launcher\'s Select '
                   'music.\n\u2022 Tick a loop to make it a Select music choice; untick it to remove it.\n'
                   '\u2022 \u25b6 plays that loop here; press it again to stop.\n'
                   '\u2022 [*] has a decide jingle: it replaces EMPRESS\'s decide sound when you pick a mode or song; the others keep EMPRESS\'s.\n'
                   '\u2022 Add arcade folder lists another version\'s loops (its songs are not imported).\n'
                   '\u2022 Save converts the ticked loops into the MEGAMIX folder and adds them to the Select music list.',
        loops_add='Add arcade folder...', loops_none='{path} holds no arcade menu music (data/sound/system).',
        loops_have='{name} is listed already.', loops_later='Something is running: the loops convert at the next import.',
        loops_done='Select music loops converted: rebuild the cache to use them.',
        loops_failed='Select music loops were not converted (see above); the next import tries again.',
        bomb='Explosion',
        titles='Coloured song titles',
        cover='Lane cover',
        colours='Title colours...',
        colours_title='Song title colours',
        colours_note='Each style\'s songs show their titles in its colour in the song wheel. Changes apply at the next update, import or cache build.',
        change='Change...',
        reset='Reset',
        reset_all='Reset all',
        lanebright='Lane brightness',
        beamlen='Keybeam length',
        noteh='Note height',
        gas='Gauge auto shift (ReMOD)',
        on='ON',
        off='OFF',
        o_main='Launcher',
        o_skin='Skin settings',
        o_build='Build with these settings',
        bomb_ingame='in-game setting',
        voices_empress="EMPRESS's own (arcade for newer styles)",
        voices_arcade_1='arcade, current narrator (every folder)', voices_arcade_2='arcade, previous narrator (every folder)',
        folders='Song folders',
        empress='EMPRESS',
        save='Save',
        cancel='Cancel',
        all_on='All on',
        all_off='All off',
        o_saved='Saved to {paths}',
        o_later='The PS2 storage is not connected: these settings go onto it at the next Start.',
        o_busy='The PS2 did not finish saving its settings ({path}). Boot it once, then try again.',
        o_need='Choose your MEGAMIX folder first.',
        scanning='Reading the arcade data...',
        no_preview='EMPRESS (built in)',
        locked='required'),
    'ja': dict(
        title='OMNIMIX ビルダー', language='言語', files='フォルダーとファイル', megamix='MEGAMIX フォルダー',
        iso='EMPRESS の ISO', contents='アーケードの contents フォルダー', work='作業フォルダー',
        remod='ReMOD の pnach zip', optional='任意', ps2='PS2', device='起動元', mmce0='MMCE スロット 1',
        mmce1='MMCE スロット 2', usb='USB ドライブ', copy_to='PS2 用ストレージへのコピー先', game_path='PS2 上のパス',
        steps='手順', s_update='MEGAMIX を OMNIMIX に更新', s_remod='ReMOD を導入', s_import='アーケードの楽曲をインポート',
        movies='背景ムービーを作る', skins='ノーツスキン・判定スキン・爆発',
        previews='選曲プレビュー', revived='AC で復活した CS 曲:', revived_console='CS 版', revived_arcade='AC 版', s_cache='楽曲リストのキャッシュを作る',
        s_copy='PS2 用ストレージにコピー', start='開始', stop='中止', open_log='ログを開く', log_failed='{path} を開けません: {error}', crashed='問題が発生しました: {error}\n詳細はログにあります。', browse='参照...',
        ready='準備完了。', done='完了しました。', failed='「{step}」で失敗しました。ログを確認してください。',
        stopped='中止しました。', running='手順 {n}/{total}: {step}', confirm_stop='実行中の手順を中止しますか?',
        confirm_quit='手順を実行中です。中止して終了しますか?', nothing='手順を 1 つ以上選んでください。',
        need='「{step}」には{what}が必要です。', no_empress='{path} は作成済みの MEGAMIX フォルダーではありません。',
        no_data='{path} に data フォルダーがありません。アーケードの「contents」フォルダーを選んでください。',
        work_inside='作業フォルダーは MEGAMIX フォルダーの外にしてください。',
        same_copy='「PS2 用ストレージへのコピー先」が MEGAMIX フォルダーそのものです。空欄にしてください。',
        bad_path='PS2 上のパスは mmce0:/MEGAMIX/ や mass:/MEGAMIX/ の形にしてください。',
        missing_pkgs='次の Python パッケージがありません: {names}\n\n今すぐインストールしますか?',
        no_ffmpeg='ffmpeg が見つかりません。キー音とムービーに必要です。\n\nwinget で今すぐインストールしますか?',
        no_ffmpeg_manual='ffmpeg が見つかりません。ターミナルで ffmpeg と入力して動くようにインストールするか、'
                         'ffmpeg.exe をこの OMNIMIX フォルダーに置いてから、もう一度「開始」を押してください。',
        low_space='{drive} の空き容量が {free} GB しかありません。全曲のインポートにはもっと多くの容量が必要です。続けますか?',
        not_ps2_fs='{path} は {fs} のドライブです。PS2 が読めるのは exFAT か FAT32 のドライブだけです。このまま続けますか?',
        no_room='{path} にはあと {need} GB 必要ですが、空きは {free} GB しかありません。',
        remod_missing='{path} に {name} がありません。ReMOD の {zip} か、その .pnach ファイルを指定してください。',
        remod_megamix='{path} は元の MEGAMIX 用の ReMOD で、OMNIMIX では動きません。'
                      '代わりに ReMOD の {zip} (PCSX2 用 pnach) を指定してください。OMNIMIX は PS2 実機でも適用します。',
        remod_off='MEGAMIX/mods/{dir} は元の MEGAMIX 用の ReMOD なので無効にしました (OMNIMIX は MEGAMIX/remod/{name} を使います)',
        s_pip='Python パッケージをインストール', s_ffmpeg='ffmpeg をインストール', copying='{total} 個中 {done} 個のファイルをコピーしました',
        copy_plan='新規・変更された {n} 個のファイル ({gb} GB) をコピーします。{skip} 個はそのままです',
        copy_kept='PS2 用ストレージ側の {names} はそのままにしました',
        settings_from='{path} の設定を使います',
        options='ランチャーの設定...',
        o_title='ランチャーの設定',
        o_note='ランチャーの設定です。キャッシュを作る前に launcher.cfg に書き込みます。楽曲フォルダーはキャッシュに組み込まれるため、あとで PS2 上で変えるともう一度ビルドが始まります。それ以外はいつでも PS2 上で変えられます。',
        video='映像',
        notes='ノーツ',
        judge='判定',
        autosave='オートセーブ',
        autosave_native='通常の終了時',
        autosave_batch='プレー後',
        autoboot='オートブート', autoboot_off='オフ：ランチャーメニュー', autoboot_on='オン：START 長押しでメニュー',
        voices='フォルダーボイス', music='選曲 BGM', no_listen='再生できません: {error}',
        voices_listen='試聴...', voices_title='フォルダーボイス', close='閉じる',
        voices_note='見つかった最新のアーケードデータ {folder} のフォルダーボイスです。現在のナレーターと前の'
                    'バージョンのナレーターで、フォルダーボイス設定と同じです。\u2014 はそのナレーターにボイスが'
                    'ないことを示します。', voices_current='現在', voices_previous='前',
        voices_none='試聴するアーケードデータがありません。先にメイン画面でアーケードフォルダーを選んでください。',
        loops='選曲 BGM のループ...', loops_title='選曲 BGM のループ',
        loops_note='ランチャーの選曲 BGM に使うアーケードのメニュー BGM です(選曲・シーズン・イベント・BPL・STEP UP など)。\n'
                   '\u2022 チェックしたループが選曲 BGM の選択肢になります。外すと選択肢から消えます。\n'
                   '\u2022 \u25b6 でそのループを再生、もう一度押すと止まります。\n'
                   '\u2022 [*] は決定ジングル付き: モードや曲を決定したときに EMPRESS の決定音の代わりに鳴ります。ほかは EMPRESS のものが鳴ります。\n'
                   '\u2022 「アーケードフォルダーを追加」で別バージョンのループも一覧に加えます(曲はインポートしません)。\n'
                   '\u2022 保存すると、チェックしたループを MEGAMIX フォルダーに変換し、選曲 BGM の一覧に加えます。',
        loops_add='アーケードフォルダーを追加...', loops_none='{path} にアーケードのメニュー BGM(data/sound/system)がありません。',
        loops_have='{name} はすでに一覧にあります。', loops_later='実行中の処理があります: ループは次のインポートで変換されます。',
        loops_done='選曲 BGM のループを変換しました: キャッシュを作り直すと使えます。',
        loops_failed='選曲 BGM のループを変換できませんでした(上を参照)。次のインポートで再試行します。',
        bomb='爆発エフェクト',
        lanebright='レーンの明るさ',
        titles='曲名をスタイルの色で表示',
        cover='レーンカバー',
        colours='曲名の色...',
        colours_title='曲名の色',
        colours_note='選曲ホイールの曲名を、スタイルごとの色で表示します。変更は次の更新・インポート・キャッシュ作成で反映されます。',
        change='変更...',
        reset='元に戻す',
        reset_all='すべて元に戻す',
        beamlen='キービームの長さ',
        noteh='ノーツの高さ',
        gas='ゲージオートシフト (ReMOD)',
        on='ON',
        off='OFF',
        o_main='ランチャー',
        o_skin='スキン設定',
        o_build='この設定でビルド',
        bomb_ingame='ゲーム内の設定',
        voices_empress='EMPRESS のもの(新しいスタイルはアーケード)',
        voices_arcade_1='アーケード、現在のナレーター(全フォルダー)', voices_arcade_2='アーケード、前のナレーター(全フォルダー)',
        folders='楽曲フォルダー',
        empress='EMPRESS',
        save='保存',
        cancel='キャンセル',
        all_on='すべてオン',
        all_off='すべてオフ',
        o_saved='{paths} に保存しました',
        o_later='PS2 用ストレージが接続されていません。次に「開始」したときに書き込みます。',
        o_busy='PS2 が設定の保存を終えていません({path})。一度 PS2 を起動してから、もう一度お試しください。',
        o_need='先に MEGAMIX フォルダーを選んでください。',
        scanning='アーケードのデータを読み込んでいます...',
        no_preview='EMPRESS(内蔵)',
        locked='必須'),
    'ko': dict(
        title='OMNIMIX 빌더', language='언어', files='폴더와 파일', megamix='MEGAMIX 폴더', iso='EMPRESS ISO',
        contents='아케이드 contents 폴더', work='작업 폴더', remod='ReMOD pnach zip', optional='선택', ps2='PS2',
        device='실행 위치', mmce0='MMCE 슬롯 1', mmce1='MMCE 슬롯 2', usb='USB 드라이브', copy_to='PS2용 저장 장치에 복사',
        game_path='PS2 경로', steps='단계', s_update='MEGAMIX를 OMNIMIX로 업데이트', s_remod='ReMOD 설치',
        s_import='아케이드 곡 가져오기', movies='배경 무비 만들기', skins='노트 스킨·판정 스킨·폭발',
        previews='선곡 미리듣기', revived='AC에서 부활한 CS 곡:', revived_console='CS 버전', revived_arcade='AC 버전', s_cache='곡 목록 캐시 만들기',
        s_copy='PS2용 저장 장치에 복사', start='시작', stop='중지', open_log='로그 열기', log_failed='{path}을(를) 열 수 없습니다: {error}', crashed='문제가 발생했습니다: {error}\n자세한 내용은 로그에 있습니다.', browse='찾아보기...',
        ready='준비되었습니다.', done='모두 완료되었습니다.', failed='"{step}" 단계에서 실패했습니다. 로그를 확인하세요.',
        stopped='중지했습니다.', running='{total}단계 중 {n}단계: {step}', confirm_stop='실행 중인 단계를 중지할까요?',
        confirm_quit='단계가 아직 실행 중입니다. 중지하고 종료할까요?', nothing='단계를 하나 이상 선택하세요.',
        need='"{step}" 단계에는 {what}이(가) 필요합니다.', no_empress='{path}은(는) 만들어 둔 MEGAMIX 폴더가 아닙니다.',
        no_data='{path}에 data 폴더가 없습니다. 아케이드 "contents" 폴더를 선택하세요.',
        work_inside='작업 폴더는 MEGAMIX 폴더 밖에 두어야 합니다.',
        same_copy='"PS2용 저장 장치에 복사" 위치가 MEGAMIX 폴더 자체입니다. 비워 두세요.',
        bad_path='PS2 경로는 mmce0:/MEGAMIX/ 또는 mass:/MEGAMIX/ 형식이어야 합니다.',
        missing_pkgs='다음 Python 패키지가 없습니다: {names}\n\n지금 설치할까요?',
        no_ffmpeg='ffmpeg를 찾을 수 없습니다. 키음과 무비에 필요합니다.\n\nwinget으로 지금 설치할까요?',
        no_ffmpeg_manual='ffmpeg를 찾을 수 없습니다. 터미널에서 ffmpeg를 입력하면 실행되도록 설치하거나, '
                         'ffmpeg.exe를 이 OMNIMIX 폴더에 넣은 뒤 다시 "시작"을 누르세요.',
        low_space='{drive}의 여유 공간이 {free}GB뿐입니다. 모든 곡을 가져오려면 훨씬 더 많은 공간이 필요합니다. 계속할까요?',
        not_ps2_fs='{path}은(는) {fs} 드라이브입니다. PS2는 exFAT 또는 FAT32 드라이브만 읽을 수 있습니다. 그래도 계속할까요?',
        no_room='{path}에 {need}GB가 더 필요하지만 여유 공간은 {free}GB뿐입니다.',
        remod_missing='{path}에 {name}이(가) 없습니다. ReMOD의 {zip}이나 그 .pnach 파일을 지정하세요.',
        remod_megamix='{path}은(는) 원래 MEGAMIX용 ReMOD이며 OMNIMIX에서는 작동하지 않습니다. '
                      '대신 ReMOD의 {zip}(PCSX2용 pnach)을 지정하세요. OMNIMIX는 PS2 실기에서도 적용합니다.',
        remod_off='MEGAMIX/mods/{dir}은(는) 원래 MEGAMIX용 ReMOD라서 껐습니다 (OMNIMIX는 MEGAMIX/remod/{name}을 사용합니다)',
        s_pip='Python 패키지 설치', s_ffmpeg='ffmpeg 설치', copying='{total}개 중 {done}개 파일 복사함',
        copy_plan='새로 생기거나 바뀐 파일 {n}개({gb}GB)를 복사합니다. {skip}개는 그대로 둡니다',
        copy_kept='PS2용 저장 장치의 {names}은(는) 그대로 두었습니다',
        settings_from='{path}의 설정을 사용합니다',
        options='런처 설정...',
        o_title='런처 설정',
        o_note='런처 설정입니다. 캐시를 만들기 전에 launcher.cfg에 기록합니다. 곡 폴더는 캐시에 포함되므로 나중에 PS2에서 바꾸면 다시 빌드합니다. 그 밖의 설정은 언제든 PS2에서 바꿀 수 있습니다.',
        video='영상',
        notes='노트',
        judge='판정',
        autosave='자동 저장',
        autosave_native='기본 종료 시',
        autosave_batch='플레이 후',
        autoboot='자동 부팅', autoboot_off='끄기: 런처 메뉴', autoboot_on='켜기: START를 누르고 있으면 메뉴',
        voices='폴더 보이스', music='선곡 BGM', no_listen='재생할 수 없습니다: {error}',
        voices_listen='듣기...', voices_title='폴더 보이스', close='닫기',
        voices_note='찾은 가장 새로운 아케이드 데이터 {folder}의 폴더 보이스입니다. 현재 내레이터와 이전 '
                    '버전의 내레이터로, 폴더 보이스 설정과 같습니다. \u2014 는 그 내레이터에게 해당 보이스가 없다는 '
                    '뜻입니다.', voices_current='현재', voices_previous='이전',
        voices_none='들어 볼 아케이드 데이터가 없습니다. 먼저 메인 창에서 아케이드 폴더를 고르세요.',
        loops='선곡 BGM 루프...', loops_title='선곡 BGM 루프',
        loops_note='런처의 선곡 BGM에 쓸 아케이드 메뉴 BGM입니다(선곡·시즌·이벤트·BPL·STEP UP 등).\n'
                   '\u2022 체크한 루프가 선곡 BGM의 선택지가 됩니다. 체크를 해제하면 선택지에서 빠집니다.\n'
                   '\u2022 \u25b6로 그 루프를 재생하고, 다시 누르면 멈춥니다.\n'
                   '\u2022 [*]는 결정 징글이 있어, 모드나 곡을 고를 때 EMPRESS의 결정음 대신 울립니다. 나머지는 EMPRESS의 결정음이 울립니다.\n'
                   '\u2022 「아케이드 폴더 추가」로 다른 버전의 루프도 목록에 넣습니다(곡은 가져오지 않습니다).\n'
                   '\u2022 저장하면 체크한 루프를 MEGAMIX 폴더에 변환하고 선곡 BGM 목록에 넣습니다.',
        loops_add='아케이드 폴더 추가...', loops_none='{path}에 아케이드 메뉴 BGM(data/sound/system)이 없습니다.',
        loops_have='{name}은(는) 이미 목록에 있습니다.', loops_later='실행 중인 작업이 있습니다: 루프는 다음 가져오기에서 변환됩니다.',
        loops_done='선곡 BGM 루프를 변환했습니다: 캐시를 다시 만들면 사용할 수 있습니다.',
        loops_failed='선곡 BGM 루프를 변환하지 못했습니다(위 참고). 다음 가져오기에서 다시 시도합니다.',
        bomb='폭발 이펙트',
        lanebright='레인 밝기',
        titles='곡 제목을 스타일 색으로 표시',
        cover='레인 커버',
        colours='곡 제목 색...',
        colours_title='곡 제목 색',
        colours_note='곡 선택 휠의 곡 제목을 스타일별 색으로 표시합니다. 변경 사항은 다음 업데이트, 가져오기, 캐시 생성 때 적용됩니다.',
        change='변경...',
        reset='되돌리기',
        reset_all='모두 되돌리기',
        beamlen='키빔 길이',
        noteh='노트 높이',
        gas='게이지 오토 시프트 (ReMOD)',
        on='ON',
        off='OFF',
        o_main='런처',
        o_skin='스킨 설정',
        o_build='이 설정으로 빌드',
        bomb_ingame='게임 내 설정',
        voices_empress='EMPRESS 것(새 스타일은 아케이드)',
        voices_arcade_1='아케이드, 현재 내레이터(모든 폴더)', voices_arcade_2='아케이드, 이전 내레이터(모든 폴더)',
        folders='곡 폴더',
        empress='EMPRESS',
        save='저장',
        cancel='취소',
        all_on='모두 켜기',
        all_off='모두 끄기',
        o_saved='{paths}에 저장했습니다',
        o_later='PS2용 저장 장치가 연결되어 있지 않습니다. 다음에 "시작"할 때 기록합니다.',
        o_busy='PS2가 설정 저장을 끝내지 못했습니다({path}). PS2를 한 번 부팅한 뒤 다시 시도하세요.',
        o_need='먼저 MEGAMIX 폴더를 선택하세요.',
        scanning='아케이드 데이터를 읽는 중...',
        no_preview='EMPRESS(기본)',
        locked='필수'),
}
LANGUAGES = (('en', 'English'), ('ja', '日本語'), ('ko', '한국어'))
FONTS = {'en': 'Segoe UI', 'ja': 'Yu Gothic UI', 'ko': 'Malgun Gothic'}


def config_file():
    base = os.environ.get('APPDATA') if WINDOWS else os.environ.get('XDG_CONFIG_HOME') or str(Path.home() / '.config')
    return Path(base or Path.home()) / 'OMNIMIX' / 'builder.json'


def system_language():
    try:
        if WINDOWS:
            import ctypes
            primary = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff
            return {0x11: 'ja', 0x12: 'ko'}.get(primary, 'en')
        name = os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or ''
        return name[:2] if name[:2] in TEXT else 'en'
    except Exception:
        return 'en'


def game_path(device, folder):
    """The PS2 path of a folder on the PS2 storage: device prefix, then its path from the drive root, ending in /."""
    prefix = dict(DEVICES).get(device, 'mmce0:')
    p = PureWindowsPath(folder) if WINDOWS or re.match(r'^[A-Za-z]:[\\/]', str(folder)) else PurePosixPath(folder)
    parts = [x for x in p.parts[1:] if x not in ('/', '\\')] if p.anchor else list(p.parts)
    return prefix + '/' + ''.join(x + '/' for x in parts)


def valid_game_path(text):
    return bool(re.fullmatch(r'(mmce[01]|mass[0-9]?):/([^/\\:*?"<>|]+/)*', text))


def inside(child, parent):
    try:
        Path(child).resolve().relative_to(Path(parent).resolve())
        return True
    except ValueError:
        return False


def ps2_owned(rel):
    name = rel.name.lower()
    return name in PS2_OWNED or name.startswith(PS2_OWNED_PREFIX) or name.endswith(PS2_OWNED_SUFFIX)


def copy_plan(src, dst):
    """(files to copy, bytes, files kept as they are, PS2 settings left alone) from src to dst. A file is copied
    when it is missing or differs in size or is newer (2 s for FAT time stamps); nothing is ever deleted."""
    todo, size, same, kept = [], 0, 0, []
    for root, dirs, files in os.walk(src):
        dirs.sort()
        here = Path(root)
        for name in sorted(files):
            s = here / name
            rel = s.relative_to(src)
            d = Path(dst) / rel
            try:
                st = s.stat()
                dt = d.stat() if d.exists() else None
            except OSError:
                continue
            if dt and ps2_owned(rel):
                kept.append(rel.as_posix())
            elif dt and dt.st_size == st.st_size and st.st_mtime - dt.st_mtime < 2:
                same += 1
            else:
                todo.append((rel, st.st_size))
                size += st.st_size
    return todo, size, same, kept


def copy_target(copy_to, megamix):
    """The game folder on the PS2 storage: a whole drive gets a folder named like the MEGAMIX one."""
    p = Path(copy_to)
    return p / Path(megamix).name if p.parent == p else p


def default_work(megamix):
    """Beside the MEGAMIX folder, unless that is on the PS2 storage: then in the user's documents."""
    if drive_info(megamix)[1]:
        return Path.home() / 'Documents' / 'OMNIMIX' / 'arcade-batch'
    return Path(megamix).parent / 'arcade-batch'


VIDEO = ('480i (original)', '480p (448 lines)', '480p (all 480 lines)')
OPTION_KEYS = ('video ', 'savebatch ', 'autoboot ', 'remodgas ', 'foldervoice ', 'selectmusic ', 'bombpack ', 'coverpack ', 'lanebright ', 'beamlen ', 'noteh ', 'noteskin ',
               'judgeskin ', 'styleoff ')     # frame: no alternative frames yet, left to the launcher
CFG_MAX = 8192
TENTHS = {'lanebright': (0, 20), 'beamlen': (1, 20), 'noteh': (5, 30)}     # tenths, as the launcher keeps them
SHOWN_ONLY = ('remodgas',) + tuple(TENTHS)      # written only when the window had them: else their lines stay


def named(folder, listing, info):
    """(dir, name) for each line of a launcher list file; the name from the entry's own 'name ...' line."""
    out = []
    try:
        lines = (Path(folder) / listing).read_text(encoding='utf-8', errors='replace').splitlines()
    except OSError:
        return out
    for line in lines:
        d = line.strip()
        if not d or d.startswith('#'):
            continue
        name = d
        try:
            for x in (Path(folder) / info.format(d)).read_text(encoding='utf-8', errors='replace').splitlines():
                if x.startswith('name '):
                    name = x[5:].strip()
                    break
        except OSError:
            if info.startswith('skins/'):
                continue
        out.append((d, name))
    return out


LOCKED_STYLE = 'empress'      # EMPRESS's own songs: the launcher keeps them on, the game breaks without them


def preview_folder(contents):
    import hashlib
    key = hashlib.sha1(str(Path(contents).resolve()).lower().encode('utf-8')).hexdigest()[:12]
    return config_file().parent / 'previews' / key


def merged(first, then):
    """(dir, name, ...) rows of first, then those of then whose dir is not there yet."""
    seen = {x[0] for x in first}
    return list(first) + [x for x in then if x[0] not in seen]


def bomb_packs(megamix, kind='1'):
    """[(id, name)] of the explosion packs (kind 1) or lane covers (kind 2) in MEGAMIX/custom/catalog.txt."""
    path = Path(megamix) / 'custom' / 'catalog.txt'
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.is_file() else []
    out = []
    for line in lines[1:] if lines[:1] == ['MMCA1'] else []:
        p = line.split(None, 6)
        if len(p) == 7 and p[0] == kind and p[1].isdigit():
            out.append((int(p[1]), p[6]))
    return out


def select_musics(megamix):
    """[(name, file)] of the arcade select music in MEGAMIX/music/music.txt (select_music.py)."""
    path = Path(megamix) / 'music' / 'music.txt'
    lines = path.read_text(encoding='utf-8', errors='replace').splitlines() if path.is_file() else []
    return [(p[2], Path(megamix) / p[1]) for p in (l.split(' ', 2) for l in lines) if len(p) == 3 and p[0] == 'select']


def menu_loops(megamix, scanned):
    """scanned (omnimix_preview's music) and the loops of the other arcade folders added for their music, a version once
    (select_music.merge)."""
    return select_music.merge_offered([list(scanned)] + [select_music.offered(s) for s in select_music.read_sources(megamix)])


def select_choices(megamix, loops):
    """[(name, file)] for the Select music choice: the converted loops, then those ticked but not converted yet (each
    version's first loop until one is ticked; none of an older version kept beside a newer one)."""
    wanted = select_music.read_wanted(megamix)
    default = {x[0]: None if x[5:6] == [True] else x[1] for x in reversed(loops)}
    return merged(select_musics(megamix), [(x[2], x[3]) for x in loops if x[1] in wanted.get(x[0], {default[x[0]]})])


def launcher_choices(megamix, scan=None):
    """What the launcher's menus will offer for the settings the cache is built for: this MEGAMIX folder's, plus
    the skins and style folders the arcade data will add (scan: omnimix_preview.py's index, with preview files)."""
    m = Path(megamix)
    c = dict(notes=named(m, 'skins/notes/list.txt', 'skins/notes/{}/skin.txt'),
             judge=named(m, 'skins/judge/list.txt', 'skins/judge/{}/skin.txt'),
             styles=named(m, 'songs/styles.txt', 'songs/{}/style.txt'),
             voices=(m / 'voices/voices.txt').is_file(), loops=menu_loops(m, scan[1].get('music', []) if scan else []),
             bombs=bomb_packs(m),
             covers=bomb_packs(m, '2'))
    c['music'] = select_choices(m, c['loops'])
    if scan:
        folder, index = scan
        c['voices'] = c['voices'] or bool(index.get('voices'))
        for key in ('bombs', 'covers'):
            c[key] = merged([tuple(x[:2]) + ((folder / x[2],) if len(x) > 2 else ()) for x in index.get(key, [])],
                            c[key])
        for key in ('notes', 'judge'):
            c[key] = merged([(x['dir'], x['name'], folder / x['png']) for x in index[key]], c[key])
        c['styles'] = merged([(x['dir'], x['name']) for x in index['styles']
                              if x['dir'] not in {d for d, _ in c['styles']}], c['styles'])
    return c


def read_options(text):
    o = dict(video=0, savebatch=0, autoboot=0, remodgas=1, foldervoice=0, selectmusic='', bombpack=0, coverpack=0, lanebright=10, beamlen=10, noteh=10, noteskin='',
             judgeskin='', styleoff=[])
    for line in text.splitlines():
        key, _, value = line.strip().partition(' ')
        if key in ('video', 'savebatch', 'autoboot', 'foldervoice', 'bombpack', 'coverpack'):
            o[key] = int(value) if value.isdigit() else 0
        elif key == 'remodgas':
            o[key] = int(value == '1')
        elif key in TENTHS and value.isdigit():
            o[key] = min(max(int(value), TENTHS[key][0]), TENTHS[key][1])
        elif key in ('noteskin', 'judgeskin', 'selectmusic'):
            o[key] = value
        elif key == 'styleoff':
            o['styleoff'].append(value)
    return o


def apply_options(text, o):
    """launcher.cfg with the cache settings replaced, written in the launcher's own order and form."""
    owned = tuple(k for k in OPTION_KEYS if k.strip() not in SHOWN_ONLY or k.strip() in o)
    keep = [x for x in text.splitlines() if x.strip() and not x.startswith(owned)]
    new = ['video %d' % o['video']] + (['savebatch 1'] if o['savebatch'] else []) + (['autoboot 1'] if o.get('autoboot') else [])
    new += ['remodgas 0'] if o.get('remodgas', 1) == 0 else []
    new += ['foldervoice %d' % o['foldervoice']] if o.get('foldervoice') else []
    new += ['selectmusic ' + o['selectmusic']] if o.get('selectmusic') else []
    new += ['%s %d' % (k, o[k]) for k in ('bombpack', 'coverpack') if o.get(k)]
    new += ['%s %d' % (k, o[k]) for k in TENTHS if o.get(k, 10) != 10]      # 1.0 is the launcher's default
    new += ['%s %s' % (k, o[k]) for k in ('noteskin', 'judgeskin') if o[k]]
    new += ['styleoff ' + d for d in o['styleoff'] if d != LOCKED_STYLE]
    out = '\n'.join(keep[:1] + new + keep[1:] if keep and keep[0].startswith('gamepath ') else new + keep) + '\n'
    if len(out.encode('utf-8')) >= CFG_MAX:
        raise ValueError('launcher.cfg would be too long')
    return out


BAR = re.compile(r'\[(\d+)/(\d+)\]')          # a line that only moves the progress bar


def write_options(folder, o):
    """Into folder/launcher.cfg; refused while the PS2's settings journal holds an unfinished save."""
    cfg, pending = Path(folder) / 'launcher.cfg', Path(folder) / 'launcher.cfg.pending'
    if pending.is_file() and pending.stat().st_size:
        raise RuntimeError(str(pending))
    text = cfg.read_text(encoding='utf-8', errors='replace') if cfg.is_file() else ''
    tmp = cfg.with_name('launcher.cfg.builder')
    tmp.write_bytes(apply_options(text, o).encode('utf-8'))
    os.replace(tmp, cfg)


def remod_source(source):
    """None when source holds ReMOD's EMPRESS .pnach, else what it is: 'remod_megamix' or 'remod_missing'."""
    source = Path(source)
    if not zipfile.is_zipfile(source):
        return None if source.name.lower() == REMOD_NAME.lower() else 'remod_missing'
    with zipfile.ZipFile(source) as z:
        names = z.namelist()
        if any(PurePosixPath(n).name.lower() == REMOD_NAME.lower() for n in names):
            return None
        mods = [n for n in names if PurePosixPath(n).name == 'mod.txt']
        return 'remod_megamix' if any(z.read(n)[:len(MEGAMIX_REMOD)] == MEGAMIX_REMOD.encode() for n in mods) else 'remod_missing'


def megamix_remod_off(megamix):
    """ReMOD's build for the original MEGAMIX in mods.txt: out of mods.txt and launcher.cfg (it would patch a
    runtime OMNIMIX does not have). The folder stays. Returns the mod folders turned off."""
    listed = Path(megamix) / 'mods.txt'
    if not listed.is_file():
        return []
    lines = listed.read_text(encoding='utf-8', errors='replace').splitlines()
    found = []
    for line in lines:
        mod = Path(megamix) / 'mods' / line.strip() / 'mod.txt'
        if line.strip() and mod.is_file() and mod.read_bytes()[:len(MEGAMIX_REMOD)] == MEGAMIX_REMOD.encode():
            found.append(line.strip())
    if not found:
        return []
    listed.write_text('\n'.join(l for l in lines if l.strip() not in found) + '\n', encoding='utf-8')
    cfg = Path(megamix) / 'launcher.cfg'
    if cfg.is_file():
        text = cfg.read_text(encoding='utf-8', errors='replace').splitlines()
        cfg.write_text('\n'.join(l for l in text if l.strip() not in ('mod ' + d for d in found)) + '\n', encoding='utf-8')
    return found


def remod_install(source, megamix):
    """ReMOD's EMPRESS patch into MEGAMIX/remod, from ReMOD's pnach zip or the .pnach itself."""
    source, target = Path(source), Path(megamix) / 'remod' / REMOD_NAME
    target.parent.mkdir(exist_ok=True)
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as z:
            names = [n for n in z.namelist() if PurePosixPath(n).name.lower() == REMOD_NAME.lower()]
            if not names:
                raise FileNotFoundError(REMOD_NAME)
            data = z.read(names[0])
    else:
        data = source.read_bytes()
    tmp = target.with_suffix('.tmp')
    tmp.write_bytes(data)
    os.replace(tmp, target)
    return target


def find_ffmpeg(path_env):
    found = shutil.which('ffmpeg', path=path_env)
    if found:
        return Path(found).parent
    candidates = [HERE / 'ffmpeg.exe', HERE / 'ffmpeg' / 'bin' / 'ffmpeg.exe']
    local = os.environ.get('LOCALAPPDATA')
    if local:
        candidates.append(Path(local) / 'Microsoft' / 'WinGet' / 'Links' / 'ffmpeg.exe')
        candidates += sorted((Path(local) / 'Microsoft' / 'WinGet' / 'Packages').glob('Gyan.FFmpeg*/*/bin/ffmpeg.exe'))
    return next((c.parent for c in candidates if c.is_file()), None)


def python_exe():
    """The console interpreter: its hidden console is shared by ffmpeg and the worker processes it starts."""
    exe = Path(sys.executable)
    console = exe.with_name('python.exe')
    return str(console if exe.name.lower() == 'pythonw.exe' and console.is_file() else exe)


def missing_packages(names, env):
    code = 'import importlib.util,sys;print(" ".join(n for n in sys.argv[1:] if importlib.util.find_spec(n) is None))'
    r = subprocess.run([python_exe(), '-c', code, *names], capture_output=True, text=True, env=env,
                       creationflags=NO_WINDOW)
    return r.stdout.split()


def drive_info(path):
    """(file system, removable) of the drive holding path; (None, False) where unknown."""
    if not WINDOWS:
        return None, False
    import ctypes
    root = Path(path).resolve().anchor
    fs = ctypes.create_unicode_buffer(32)
    ok = ctypes.windll.kernel32.GetVolumeInformationW(root, None, 0, None, None, None, fs, 32)
    return (fs.value if ok else None), ctypes.windll.kernel32.GetDriveTypeW(root) == 2


def free_gb(path):
    p = Path(path)
    while not p.exists() and p != p.parent:
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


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
    def __init__(self, root):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.ttk, self.root = tk, ttk, root
        self.playing = None                      # the play button whose music winsound is playing
        self.settings = self.load()
        self.lang = self.settings.get('language') or system_language()
        self.events = queue.Queue()
        self.proc = None
        self.worker = None
        self.copy_trace = None
        self.logfile = None
        self.scan = None
        self.n = self.total = 1
        self.cancel = threading.Event()
        self.log_path = config_file().with_name('builder.log')
        names = ('megamix', 'iso', 'contents', 'work', 'remod', 'copy_to', 'game_path')
        self.vars = {n: tk.StringVar(value=self.settings.get(n, '')) for n in names}
        self.device = tk.StringVar(value=self.settings.get('device', 'mmce0'))
        self.steps = {n: tk.BooleanVar(value=self.settings.get('step_' + n, n != 'remod' or bool(self.vars['remod'].get())))
                      for n in ('update', 'remod', 'import', 'cache', 'copy')}
        self.movies = tk.BooleanVar(value=self.settings.get('movies', True))
        self.skins = tk.BooleanVar(value=self.settings.get('skins', True))
        self.song_previews = tk.BooleanVar(value=self.settings.get('previews', True))
        self.revived = self.settings.get('revived', 'console')
        self.auto_path = self.settings.get('auto_path', True)
        self.pending_options = self.settings.get('pending_options')
        self.then = None
        self.status = tk.StringVar()
        self.build()
        for n in ('megamix', 'copy_to'):
            self.vars[n].trace_add('write', lambda *_: self.refresh_path())
        self.device.trace_add('write', lambda *_: self.refresh_path())
        self.vars['remod'].trace_add('write', lambda *_: self.steps['remod'].set(bool(self.vars['remod'].get())))
        self.refresh_path()
        self.root.protocol('WM_DELETE_WINDOW', self.quit)
        self.root.report_callback_exception = self.callback_error
        self.root.after(100, self.pump)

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

    def save(self):
        data = {n: v.get() for n, v in self.vars.items()}
        data.update({'step_' + n: v.get() for n, v in self.steps.items()}, device=self.device.get(),
                    movies=self.movies.get(), skins=self.skins.get(), previews=self.song_previews.get(), revived=self.revived, language=self.lang, auto_path=self.auto_path,
                    pending_options=self.pending_options)
        try:
            config_file().parent.mkdir(parents=True, exist_ok=True)
            config_file().write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding='utf-8')
        except OSError:
            pass

    # -- window
    def build(self):
        tk, ttk, root = self.tk, self.ttk, self.root
        for w in root.winfo_children():
            w.destroy()
        root.title(self.t('title'))
        style = ttk.Style(root)
        if not WINDOWS and 'clam' in style.theme_names():
            style.theme_use('clam')
        family = FONTS[self.lang] if WINDOWS else 'TkDefaultFont'
        for name in ('TkDefaultFont', 'TkTextFont', 'TkMenuFont', 'TkHeadingFont'):
            try:
                tk.font.nametofont(name).configure(family=family, size=10)
            except Exception:
                pass
        frame = ttk.Frame(root, padding=12)
        frame.pack(fill='both', expand=True)
        frame.columnconfigure(0, weight=1)

        top = ttk.Frame(frame)
        top.grid(row=0, column=0, sticky='ew')
        ttk.Label(top, text=self.t('title'), font=(family, 15, 'bold')).pack(side='left')
        lang = self.lang_box = ttk.Combobox(top, values=[n for _, n in LANGUAGES], state='readonly', width=9)
        lang.set(dict(LANGUAGES)[self.lang])
        lang.bind('<<ComboboxSelected>>', lambda e: self.switch([c for c, n in LANGUAGES if n == lang.get()][0]))
        arrow_keys(lang)
        lang.pack(side='right')
        ttk.Label(top, text=self.t('language')).pack(side='right', padx=6)

        files = ttk.LabelFrame(frame, text=self.t('files'), padding=8)
        files.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        files.columnconfigure(1, weight=1)
        rows = (('megamix', 'dir', False), ('iso', ('ISO', '*.iso'), False), ('contents', 'dir', False),
                ('work', 'dir', False), ('remod', ('ReMOD', '*.zip *.pnach'), True))
        for r, (name, kind, optional) in enumerate(rows):
            self.path_row(files, r, name, kind, optional)

        ps2 = ttk.LabelFrame(frame, text=self.t('ps2'), padding=8)
        ps2.grid(row=2, column=0, sticky='ew', pady=(10, 0))
        ps2.columnconfigure(1, weight=1)
        ttk.Label(ps2, text=self.t('device')).grid(row=0, column=0, sticky='w')
        devices = ttk.Frame(ps2)
        devices.grid(row=0, column=1, columnspan=2, sticky='w')
        for code, _ in DEVICES:
            ttk.Radiobutton(devices, text=self.t(code), value=code, variable=self.device).pack(side='left', padx=(0, 12))
        copy_row = self.path_row(ps2, 1, 'copy_to', 'dir', True)

        def copying(*_):
            for w in copy_row:
                w.state(['!disabled'] if self.steps['copy'].get() else ['disabled'])
        copying()
        if self.copy_trace:                    # a language switch rebuilds the window: the old row is gone
            self.steps['copy'].trace_remove('write', self.copy_trace)
        self.copy_trace = self.steps['copy'].trace_add('write', copying)
        ttk.Label(ps2, text=self.t('game_path')).grid(row=2, column=0, sticky='w')
        entry = ttk.Entry(ps2, textvariable=self.vars['game_path'])
        entry.grid(row=2, column=1, sticky='ew', padx=6, pady=2)
        entry.bind('<KeyRelease>', lambda e: self.edited_path())

        steps = ttk.LabelFrame(frame, text=self.t('steps'), padding=8)
        steps.grid(row=3, column=0, sticky='ew', pady=(10, 0))
        steps.columnconfigure(1, weight=1)
        for n, name in enumerate(('update', 'remod', 'import', 'cache', 'copy')):
            ttk.Checkbutton(steps, text='%d. %s' % (n + 1, self.t('s_' + name)), variable=self.steps[name]).grid(
                row=n % 3, column=n // 3, sticky='w', padx=(0, 24), pady=1)
        extras = ttk.Frame(steps)
        extras.grid(row=3, column=0, columnspan=2, sticky='w', padx=(22, 0))
        for key, var in (('movies', self.movies), ('skins', self.skins), ('previews', self.song_previews)):
            ttk.Checkbutton(extras, text=self.t(key), variable=var).pack(side='left', padx=(0, 12))
        revival = ttk.Frame(steps)
        revival.grid(row=4, column=0, columnspan=2, sticky='w', padx=(22, 0), pady=(2, 0))
        ttk.Label(revival, text=self.t('revived')).pack(side='left', padx=(0, 4))
        sides = {self.t('revived_' + k): k for k in ('console', 'arcade')}
        revived = ttk.Combobox(revival, values=list(sides), state='readonly', width=16)
        revived.set(self.t('revived_' + self.revived))
        revived.bind('<<ComboboxSelected>>', lambda e: setattr(self, 'revived', sides[revived.get()]))
        revived.pack(side='left')

        bar = ttk.Frame(frame)
        bar.grid(row=4, column=0, sticky='ew', pady=(10, 0))
        self.start_button = ttk.Button(bar, text=self.t('start'), command=self.start)
        self.start_button.pack(side='left')
        self.stop_button = ttk.Button(bar, text=self.t('stop'), command=self.stop, state='disabled')
        self.stop_button.pack(side='left', padx=6)
        ttk.Button(bar, text=self.t('open_log'), command=self.open_log).pack(side='right')
        ttk.Button(bar, text=self.t('options'), command=self.options).pack(side='right', padx=6)
        ttk.Label(frame, textvariable=self.status).grid(row=5, column=0, sticky='w', pady=(8, 2))
        self.progress = ttk.Progressbar(frame, mode='determinate', maximum=1000)
        self.progress.grid(row=6, column=0, sticky='ew')
        log = ttk.Frame(frame)
        log.grid(row=7, column=0, sticky='nsew', pady=(8, 0))
        frame.rowconfigure(7, weight=1)
        self.log = tk.Text(log, height=10, wrap='word', font=('Consolas' if WINDOWS else 'TkFixedFont', 9),
                           state='disabled')
        scroll = ttk.Scrollbar(log, command=self.log.yview)
        # a grey arrow on the log's own background (Tk has no see-through buttons), shown while scrolled up
        self.to_end = tk.Label(self.log, text='\u25bc', fg='#9a9a9a', bg=self.log.cget('background'), cursor='hand2',
                               font=('Segoe UI' if WINDOWS else 'TkDefaultFont', 14))
        self.to_end.bind('<Button-1>', lambda e: self.log.see('end'))

        def scrolled(first, last):
            scroll.set(first, last)
            if float(last) >= 0.999:
                self.to_end.place_forget()
            else:
                self.to_end.place(relx=1, rely=1, x=-6, y=-4, anchor='se')
        self.log.configure(yscrollcommand=scrolled)
        scroll.pack(side='right', fill='y')
        self.log.pack(side='left', fill='both', expand=True)
        self.status.set(self.t('ready'))
        root.minsize(700, 560)

    def path_row(self, parent, row, name, kind, optional):
        ttk = self.ttk
        label = self.t(name) + (' (%s)' % self.t('optional') if optional else '')
        widgets = (ttk.Label(parent, text=label), ttk.Entry(parent, textvariable=self.vars[name]),
                   ttk.Button(parent, text=self.t('browse'), command=lambda: self.browse(name, kind)))
        for column, w in enumerate(widgets):
            w.grid(row=row, column=column, sticky=('w', 'ew', '')[column], padx=6 if column == 1 else 0, pady=2)
        return widgets

    def edited_path(self):
        self.auto_path = not self.vars['game_path'].get().strip()
        self.refresh_path()

    def browse(self, name, kind):
        from tkinter import filedialog
        start = self.vars[name].get() or self.vars['megamix'].get() or str(Path.home())
        start = start if Path(start).is_dir() else str(Path(start).parent)
        if kind == 'dir':
            picked = filedialog.askdirectory(initialdir=start, title=self.t(name))
        else:
            picked = filedialog.askopenfilename(initialdir=start, title=self.t(name),
                                                filetypes=[kind, (self.t('optional'), '*.*')])
        if picked:
            self.vars[name].set(str(Path(picked)))
            if name == 'megamix' and not self.vars['work'].get():
                self.vars['work'].set(str(default_work(picked)))

    def switch(self, lang):
        if self.worker:
            self.lang_box.set(dict(LANGUAGES)[self.lang])
            return
        self.lang = lang
        text = self.log.get('1.0', 'end-1c')
        self.build()
        self.write(text, end='')
        self.save()

    def refresh_path(self):
        if self.auto_path:
            copy_to, megamix = self.vars['copy_to'].get().strip(), self.vars['megamix'].get().strip()
            folder = copy_target(copy_to, megamix or 'MEGAMIX') if copy_to else megamix
            self.vars['game_path'].set(game_path(self.device.get(), folder) if folder else '')

    def write(self, text, end='\n'):
        following = self.log.yview()[1] >= 0.999       # scrolled up: stay put until scrolled back to the bottom
        self.log.configure(state='normal')
        self.log.insert('end', text + end)
        if following:
            self.log.see('end')
        self.log.configure(state='disabled')

    def open_log(self):
        """The last build's log; before any build, what the window shows (the options scan's output)."""
        try:
            if not self.log_path.is_file():
                self.log_path.parent.mkdir(parents=True, exist_ok=True)
                self.log_path.write_text(self.log.get('1.0', 'end'), encoding='utf-8')
            if WINDOWS:
                os.startfile(self.log_path)
            else:
                subprocess.Popen(['xdg-open', str(self.log_path)])
        except OSError as e:
            self.tell(self.t('log_failed', path=self.log_path, error=e))

    # -- launcher options
    def option_folders(self):
        """(PC MEGAMIX folder, the PS2 storage's game folder when it is connected and set up)."""
        megamix = self.vars['megamix'].get().strip()
        copy_to = self.vars['copy_to'].get().strip()
        card = copy_target(copy_to, megamix) if copy_to and megamix else None
        return Path(megamix), card if card and (card / 'launcher.cfg').is_file() else None

    def options(self, then=None):
        """Reads the arcade data first (skins and style folders it will add, with previews), then the window; then()
        once its settings are saved (Start's build)."""
        megamix, _ = self.option_folders()
        if self.worker:
            return
        if not self.vars['megamix'].get().strip() or not (megamix / 'EMPRESS').is_dir():
            return then() if then else self.tell(self.t('o_need'))     # not a MEGAMIX yet: its update comes first
        self.then = then
        contents = self.vars['contents'].get().strip().strip('"')
        if not contents or not (Path(contents) / 'data').is_dir():
            return self.options_window(None)
        cmds = []
        missing = missing_packages(('numpy', 'PIL'), self.env())
        if missing:
            if not self.ask(self.t('missing_pkgs', names=', '.join(missing))):
                return
            cmds.append([python_exe(), '-m', 'pip', 'install', '--disable-pip-version-check', '-r',
                         str(HERE / 'requirements-arcade.txt')])
        folder = preview_folder(contents)
        cmds.append([python_exe(), str(HERE / 'omnimix_preview.py'), contents, str(folder)])
        tk, ttk = self.tk, self.ttk
        self.scan = win = tk.Toplevel(self.root)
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
            code = 0
            for cmd in cmds:
                code = self.execute(cmd, self.env())
                if code:
                    break
            self.events.put(('scanned', folder if not code else None))
        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()

    def place(self, win):
        win.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width() - win.winfo_width()) // 2
        win.geometry('+%d+%d' % (max(x, 0), max(self.root.winfo_rooty() + 40, 0)))

    def scanned(self, folder):
        self.worker = None
        self.scan.grab_release()
        self.scan.destroy()
        self.scan = None
        index = None
        if folder:
            try:
                index = (folder, json.loads((folder / 'index.json').read_text(encoding='utf-8')))
            except (OSError, ValueError):
                pass
        if not index:
            self.write(self.t('failed', step=self.t('scanning')))
        self.options_window(index)

    def options_window(self, scan):
        tk, ttk = self.tk, self.ttk
        then, self.then = self.then, None
        megamix, card = self.option_folders()
        choices = launcher_choices(megamix, scan)
        source = (card or megamix) / 'launcher.cfg'
        current = read_options(source.read_text(encoding='utf-8', errors='replace') if source.is_file() else '')
        win = tk.Toplevel(self.root)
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
                        view.configure(image='', text=self.t('no_preview') if not item[0] and key not in ('bombpack', 'coverpack') else item[1])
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
                 [(n, self.t('voices_arcade_%d' % n)) for n in (1, 2)], current['foldervoice'])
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
        styles = {d: tk.BooleanVar(value=d not in current['styleoff'] or d == LOCKED_STYLE) for d, _ in choices['styles']}
        if styles:
            folders = ttk.LabelFrame(left, text=self.t('folders'), padding=8)
            folders.pack(fill='both', expand=True, pady=(10, 0))
            inner = ttk.Frame(folders)
            inner.pack(anchor='w')
            per = -(-len(choices['styles']) // 4)         # four columns, filled top to bottom, all in view
            for i, (d, name) in enumerate(choices['styles']):
                locked = d == LOCKED_STYLE
                ttk.Checkbutton(inner, text=name + (' (%s)' % self.t('locked') if locked else ''), variable=styles[d],
                                state='disabled' if locked else 'normal').grid(row=i % per, column=i // per,
                                                                               sticky='w', padx=(0, 16))
            toggles = ttk.Frame(folders)
            toggles.pack(anchor='w', pady=(6, 0))
            for key, value in (('all_on', True), ('all_off', False)):
                ttk.Button(toggles, text=self.t(key), command=lambda v=value: [x.set(v or d == LOCKED_STYLE)
                                                                              for d, x in styles.items()]).pack(
                    side='left', padx=(0, 6))
        buttons = ttk.Frame(body)
        buttons.grid(row=3, column=0, columnspan=3, sticky='e', pady=(12, 0))

        def save():
            o = {k: next(x[0] for x in items if x[1] == box.get()) for k, (box, items) in boxes.items()}
            o.update({k: round(float(v.get()) * 10) for k, v in tenths.items()})
            o['styleoff'] = [d for d, v in styles.items() if not v.get()]
            TC.enable(megamix, o.pop('titles'))      # a PC-side choice: applied by the next update, import or cache
            if self.store_options(o):
                win.destroy()
                if then:
                    then()
        ttk.Button(buttons, text=self.t('o_build' if then else 'save'), command=save).pack(side='left', padx=6)
        ttk.Button(buttons, text=self.t('cancel'), command=win.destroy).pack(side='left')
        self.place(win)
        win.grab_set()

    def colours_window(self, megamix, parent, found):
        """Song title colours of the styles found (dir, name): a sample title in each, a picker, the defaults back."""
        tk, ttk = self.tk, self.ttk
        from tkinter import colorchooser
        names = {d: TC.NAMES.get(d, n) for d, n in found}
        chosen = TC.colours(megamix, names)
        base = TC.defaults(names)
        win = tk.Toplevel(parent)
        win.title(self.t('colours_title'))
        win.transient(parent)
        body = ttk.Frame(win, padding=12)
        body.pack(fill='both', expand=True)
        ttk.Label(body, text=self.t('colours_note'), wraplength=760, justify='left').grid(row=0, column=0, columnspan=8,
                                                                                         sticky='w', pady=(0, 10))
        samples = {}

        def paint(style):
            samples[style].configure(foreground='#%06x' % chosen[style])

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
            ttk.Label(body, text=names[style]).grid(row=r, column=c, sticky='w', padx=(0 if c == 0 else 24, 8))
            samples[style] = tk.Label(body, text='Programmed Sun', background='#202228', font=('Segoe UI', 10, 'bold'),
                                      width=16, anchor='w', padx=6)
            samples[style].grid(row=r, column=c + 1, sticky='w', pady=1)
            paint(style)
            ttk.Button(body, text=self.t('change'), command=lambda s=style: change(s)).grid(row=r, column=c + 2, padx=4)
            ttk.Button(body, text=self.t('reset'), command=lambda s=style: reset(s)).grid(row=r, column=c + 3)
        buttons = ttk.Frame(body)
        buttons.grid(row=per + 1, column=0, columnspan=8, sticky='e', pady=(12, 0))

        def save():
            TC.choose(megamix, chosen)
            win.destroy()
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
            key = hashlib.sha1(('%s %d' % (path.resolve(), path.stat().st_mtime_ns)).encode()).hexdigest()[:16]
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
        found = [select_music.contents_of(f) for f in [self.vars['contents'].get().strip().strip('"')] +
                 select_music.read_sources(megamix) if str(f)]
        found = [(arcade_voices.version(c), c) for c in found if c]
        if not found:
            return self.tell(self.t('voices_none'))
        contents = max(found, key=lambda x: x[0])[1]
        voices = arcade_voices.catalogue(contents)
        if not voices:
            return self.tell(self.t('voices_none'))
        ttk.Style().configure('Row.TButton', padding=0)
        win = tk.Toplevel(parent)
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
        win = tk.Toplevel(parent)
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
            scanned = self.vars['contents'].get().strip().strip('"')
            win.destroy()
            saved(loops)
            self.convert_music(megamix, [scanned] if scanned and Path(scanned).is_dir() else [])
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
            self.emit(self.t('loops_done') if not code else self.t('loops_failed'))
            self.events.put(('converted',))
        self.worker = threading.Thread(target=run, daemon=True)
        self.worker.start()

    def remod_coming(self, megamix):
        """ReMOD's patch is in MEGAMIX already, or this run installs it: the launcher then shows gauge auto shift."""
        return (Path(megamix) / 'remod' / REMOD_NAME).is_file() or (self.steps['remod'].get() and bool(self.vars['remod'].get()))

    def store_options(self, o):
        """Into the PC folder's launcher.cfg and the PS2 storage's; onto the storage at the next Start if it is away."""
        megamix, card = self.option_folders()
        written = []
        try:
            for folder in filter(None, (megamix, card)):
                write_options(folder, o)
                written.append(str(folder / 'launcher.cfg'))
        except RuntimeError as e:
            self.tell(self.t('o_busy', path=e))
            return False
        except (OSError, ValueError) as e:
            self.tell(str(e))
            return False
        self.pending_options = None if card or not self.vars['copy_to'].get().strip() else o
        self.write(self.t('o_saved', paths=', '.join(written)))
        if self.pending_options:
            self.write(self.t('o_later'))
        self.save()
        return True

    # -- checks
    def ask(self, text):
        from tkinter import messagebox
        return messagebox.askyesno(self.t('title'), text, parent=self.root)

    def tell(self, text):
        from tkinter import messagebox
        messagebox.showwarning(self.t('title'), text, parent=self.root)

    def env(self, ffmpeg=None):
        env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', PYTHONUTF8='1')
        if ffmpeg:
            env['PATH'] = str(ffmpeg) + os.pathsep + env.get('PATH', '')
        return env

    def plan(self):
        """The list of (title, action) to run, or None after telling the user what is missing."""
        v = {n: x.get().strip().strip('"') for n, x in self.vars.items()}
        chosen = [n for n, x in self.steps.items() if x.get()]
        if not chosen:
            return self.tell(self.t('nothing'))
        megamix = Path(v['megamix']) if v['megamix'] else None
        if not megamix or not (megamix / 'EMPRESS').is_dir() or not (megamix / '.megamix' / 'installed.json').is_file():
            return self.tell(self.t('no_empress', path=v['megamix'] or '-') if megamix else
                             self.t('need', what=self.t('megamix'), step=self.t('s_' + chosen[0])))
        needs = {'update': ('iso', lambda p: Path(p).is_file()), 'remod': ('remod', lambda p: Path(p).is_file()),
                 'import': ('contents', lambda p: Path(p).is_dir()), 'copy': ('copy_to', lambda p: Path(p).is_dir())}
        for step in chosen:
            if step in needs:
                field, ok = needs[step]
                if not v[field] or not ok(v[field]):
                    return self.tell(self.t('need', what=self.t(field), step=self.t('s_' + step)))
        if 'import' in chosen:
            if not (Path(v['contents']) / 'data').is_dir():
                return self.tell(self.t('no_data', path=v['contents']))
            if not v['work'] or inside(v['work'], megamix):
                return self.tell(self.t('work_inside'))
        target = copy_target(v['copy_to'], megamix) if v['copy_to'] else None
        if 'copy' in chosen and target.resolve() == megamix.resolve():
            return self.tell(self.t('same_copy'))
        if ('cache' in chosen or 'copy' in chosen) and not valid_game_path(v['game_path']):
            return self.tell(self.t('bad_path'))
        wrong = 'remod' in chosen and remod_source(v['remod'])
        if wrong:
            return self.tell(self.t(wrong, name=REMOD_NAME, path=v['remod'], zip=REMOD_ZIP))

        storage = target if 'copy' in chosen else megamix
        fs, removable = drive_info(storage)
        if fs and fs.lower() not in ('exfat', 'fat32') and ('copy' in chosen or removable):
            if not self.ask(self.t('not_ps2_fs', path=storage, fs=fs)):
                return None
        if 'import' in chosen:
            for p in (megamix, Path(v['work'])):
                free = free_gb(p)
                if free < 40 and not self.ask(self.t('low_space', free='%.0f' % free, drive=Path(p).resolve().anchor or p)):
                    return None

        actions = []
        if self.pending_options and 'copy' in chosen:
            try:
                if (target / 'launcher.cfg').is_file():
                    write_options(target, self.pending_options)
                self.pending_options = None    # else the copy takes the PC folder's launcher.cfg there
                self.save()
            except (RuntimeError, OSError, ValueError) as e:
                return self.tell(self.t('o_busy', path=e))
        ffmpeg = find_ffmpeg(os.environ.get('PATH', ''))
        needed = [p for s in chosen for p in PACKAGES.get(s, ())]
        missing = missing_packages(needed, self.env()) if needed else []
        if missing:
            if not self.ask(self.t('missing_pkgs', names=', '.join(missing))):
                return None
            actions.append(('s_pip', [python_exe(), '-m', 'pip', 'install', '--disable-pip-version-check', '-r',
                                      str(HERE / 'requirements-arcade.txt')]))
        if 'import' in chosen and not ffmpeg:
            if WINDOWS and shutil.which('winget') and self.ask(self.t('no_ffmpeg')):
                actions.append(('s_ffmpeg', ['winget', 'install', '-e', '--id', 'Gyan.FFmpeg', '--silent',
                                             '--accept-source-agreements', '--accept-package-agreements']))
            else:
                return self.tell(self.t('no_ffmpeg_manual'))
        py = python_exe()
        if 'update' in chosen:
            actions.append(('s_update', [py, str(HERE / 'megamix.py'), 'update', v['iso'], str(megamix)]))
        if 'remod' in chosen:
            actions.append(('s_remod', lambda: self.emit('ReMOD: %s' % remod_install(v['remod'], megamix))))
        if 'import' in chosen:
            cmd = [py, str(HERE / 'arcade_import.py'), v['contents'], str(megamix), '--out', v['work']]
            cmd += ([] if self.movies.get() else ['--skip-movies']) + ([] if self.song_previews.get() else ['--skip-previews'])
            cmd += ['--revived', self.revived]
            cmd += [] if self.skins.get() else ['--skip-skins']
            actions.append(('s_import', cmd))
        if 'cache' in chosen:
            cmd = [py, str(HERE / 'megamix.py'), 'cache', str(megamix), '--game-path', v['game_path']]
            if 'copy' in chosen and (target / 'launcher.cfg').is_file():
                cmd += ['--config-dir', str(target), '--settings-path', v['game_path']]
                actions.append(('s_cache', lambda: self.emit(self.t('settings_from', path=target))))
            actions.append(('s_cache', cmd))
        if 'copy' in chosen:
            actions.append(('s_copy', lambda: self.copy(megamix, target)))
        off = megamix_remod_off(megamix)
        if off and actions:                 # logged with the first step
            actions.insert(0, (actions[0][0], lambda: [self.emit(self.t('remod_off', dir=d, name=REMOD_NAME)) for d in off]))
        return actions

    # -- running
    def start(self):
        """The launcher options first, then the build with them."""
        if self.worker:
            return
        self.save()
        self.options(then=self.begin)

    def begin(self):
        actions = self.plan()
        if not actions:
            return
        self.cancel.clear()
        self.start_button.configure(state='disabled')
        self.stop_button.configure(state='normal')
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')
        try:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            if self.log_path.exists():
                os.replace(self.log_path, self.log_path.with_name('builder.old.log'))
        except OSError:
            pass
        ffmpeg = find_ffmpeg(os.environ.get('PATH', ''))
        self.worker = threading.Thread(target=self.run, args=(actions, ffmpeg), daemon=True)
        self.worker.start()

    def run(self, actions, ffmpeg):
        titles = []
        for key, _ in actions:
            if key not in titles:
                titles.append(key)
        result = 'done'
        with open(self.log_path, 'a', encoding='utf-8', errors='replace') as log:
            self.logfile = log
            for key, action in actions:
                if self.cancel.is_set():
                    result = 'stopped'
                    break
                self.events.put(('step', titles.index(key) + 1, len(titles), key))
                self.emit('== %s' % self.t(key))
                try:
                    if callable(action):
                        action()
                        code = 0
                    else:
                        if key == 's_import' and not ffmpeg:
                            ffmpeg = find_ffmpeg(os.environ.get('PATH', ''))
                        code = self.execute(action, self.env(ffmpeg))
                        if key == 's_ffmpeg':
                            ffmpeg = find_ffmpeg(os.environ.get('PATH', ''))
                except Exception as e:
                    self.emit('%s: %s' % (type(e).__name__, e))
                    code = 1
                if self.cancel.is_set():
                    result = 'stopped'
                    break
                if code:
                    result = ('failed', key)
                    break
            self.logfile = None
        self.events.put(('end', result))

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
                event = self.events.get_nowait()
                kind = event[0]
                if kind == 'line':
                    m = BAR.search(event[1])
                    if not m or not BAR.fullmatch(event[1].strip()):
                        self.write(event[1])
                    if m and int(m.group(2)) and self.scan:
                        self.scan_bar['value'] = 1000 * int(m.group(1)) / int(m.group(2))
                    elif m and int(m.group(2)):
                        self.part(int(m.group(1)) / int(m.group(2)))
                    elif event[1].startswith('== '):
                        self.part(0)
                elif kind == 'scanned':
                    self.scanned(event[1])
                elif kind == 'converted':
                    self.worker = None
                elif kind == 'count':
                    self.part(event[1] / event[2])
                elif kind == 'step':
                    _, self.n, self.total, key = event
                    self.status.set(self.t('running', n=self.n, total=self.total, step=self.t(key)))
                    self.part(0)
                elif kind == 'end':
                    result = event[1]
                    self.worker = None
                    self.start_button.configure(state='normal')
                    self.stop_button.configure(state='disabled')
                    if result == 'done':
                        self.progress['value'] = 1000
                        self.status.set(self.t('done'))
                    elif result == 'stopped':
                        self.status.set(self.t('stopped'))
                    else:
                        self.status.set(self.t('failed', step=self.t(result[1])))
                    self.root.bell()
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    def part(self, fraction):
        """Overall progress: finished steps plus the share of the running one."""
        self.progress['value'] = 1000 * ((self.n - 1) + min(max(fraction, 0), 1)) / self.total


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
    Builder(root)
    root.mainloop()


if __name__ == '__main__':
    main()
