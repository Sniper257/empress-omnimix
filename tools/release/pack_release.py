"""Package the normal-user Python entry point and frozen release capsule."""
import argparse,ast,hashlib,json,zipfile
from pathlib import Path
from readme_text import guides

HERE=Path(__file__).resolve().parent


ARCADE=('arcade_import.py','arcade_batch.py','arcade_convert.py','arcade_data.py','arcade_layers.py','arcade_movie.py',
        'arcade_songdb.py','arcade_songfolder.py','arcade_style.py','arcade_text.py','afp_blend.py','afp_native.py','bms.py','dump_record.py',
        'holds_format.py','ifs.py','keysound_bank.py','konami_tex.py','sirius_probe.py','sirius-ps2.txt','sirius-ps2-dl.txt','resort-ps2.txt','resort-ps2-dl.txt','lincle-ps2.txt','lincle-ps2-dl.txt','song_pack.py','song-list.txt','spu_adpcm.py','stamps.py','revivals.py','previews.py',
        'fetch_text_fonts.py','requirements-arcade.txt','omnimix_preview.py','arcade_voices.py','explosion_packs.py','lane_covers.py','cover_pairs.py','lane_beams.py','beam_pictures.py','choice_art.py','arcade_frame.py','older_frames.py','native_anim.py','sirius_menus.py','sirius_screens.py','sirius_rest.py','sirius_options.py','sirius_boxes.py','sirius_letters.py','sirius_sounds.py','resort_sounds.py','lincle_sounds.py','lincle_stepup.py','lincle_kingdom.py','lincle_popups.py','lincle_gallery.py','lincle_credits.py','clip_places.py','lincle_qpro.py','lincle_qpro_screen.py','lincle_shop.py','lincle_qpro_own.py','fast_lzss.py','compiled.py','resort_menus.py','resort_screens.py','lincle_screens.py','lincle_courses.py','lincle_icon.py','lincle_titles.py','lincle_home.py','lincle_letters.py','lincle_play.py','lincle_select.py','lincle_customize.py','note_choices.py','resort_select.py','resort_play.py','resort_timing.py','resort_popups.py','resort_ending.py','resort_tutorial.py','resort_story.py','resort_story_play.py','resort_letters.py','resort_home.py','resort_customize.py','resort_gallery.py','resort_messages.py','resort_names.py','resort_items.py','resort_globe.py','resort_icon.py','resort_launcher.py','lincle_menus.py','sirius_club.py','sirius_globe.py','sirius_rotation.py','sirius_icon.py','sirius_charts.py','sirius_levels.py','older_titles.py','arcade_titles.py','disc_movies.py','sirius-discs.txt','sirius-levels.txt','black_anothers.py','sirius_play.py','sirius_setup.py','sirius_customize.py','sirius_items.py','sirius_frame_icons.py','sirius_ending.py','sirius_launcher.py','sirius_page.py','home_page.py','sirius_thanks.py','sirius_moment.py','page_font.py','sirius_pictures.py','sirius_gallery.py','sirius_party.py','sirius_warning.py','sirius_party_play.py','sirius_popups.py','sirius_names.py','sirius_home.py','style_logos.py','sirius_traces.py', 'sirius_rows.py', 'sirius_signs.py', 'sirius_timing.py','dvd_size.py','disc_image.py','stream_rate.py','arcade_names.py','wheel_titles.py','arcade_font.py','select_music.py','older_sounds.py',
        'folder_recipes.json','text_sprites.json','vendor/__init__.py','licenses/bemaniutils-Unlicense.txt',
        'chart_transform.py','chart_lz.py','vendor/blowfish.py','licenses/blowfish-GPL-3.0.txt','text_raster.py',
        'text_native.py','text_assets.py','native_sprite.py','bga_codec.py','bga_quantize.py','licenses/QuantOctree.txt')


def left_out(paths):
    """Our own modules that a packed file imports and that are not packed."""
    ours={p.stem for folder in (HERE,HERE.parent/'holds',HERE.parent/'offdisc') for p in folder.glob('*.py')}
    there={Path(name).stem for name in paths if '/' not in name}
    wanted=set()
    for name,path in paths.items():
        if Path(name).suffix in ('.py','.pyw') and '/' not in name:
            for node in ast.walk(ast.parse(Path(path).read_text(encoding='utf-8-sig'))):
                named=[a.name for a in node.names] if isinstance(node,ast.Import) else [node.module] if isinstance(node,ast.ImportFrom) and node.module and not node.level else []
                wanted|={n.partition('.')[0] for n in named}
    return sorted(wanted&ours-there)


def pack(capsule,output,readme):
    capsule,output=Path(capsule),Path(output)
    with zipfile.ZipFile(capsule) as f:
        release=json.loads(f.read('release.json'))
        if release.get('schema')!=1 or len(release.get('discs',[]))!=16:raise ValueError('Refusing an incomplete retail release')
        needs_bga=False;needs_chart=False;needs_text=False;needs_launcher=False;needs_startup=False
        for disc in release['discs']:
            for recipe in disc['recipes'].values():
                r=json.loads(f.read(recipe))
                needs_startup|=any(step['op']=='startup'for step in r['files'].values())
                needs_launcher|=any(step['op']=='launcher'for step in r['files'].values())
                needs_text|=any(step['op']=='text'for step in r['files'].values())
                needs_bga|=any(step['op']=='bga'for step in r['files'].values())
                needs_chart|=any(step['op']=='chart'for step in r['files'].values())
                if disc['kind']=='base' and ('MEGAMIX.ELF' not in r['package']['files'] or 'LAUNCHER.ELF' in r['package']['files']):
                    raise ValueError('Base must contain only MEGAMIX.ELF as its boot executable')
                if any(n.startswith('custom/') for n in r['package']['files']):
                    raise ValueError('Release payload must not bundle optional artwork')
    paths={'source_versions.py':HERE/'source_versions.py','source_versions.json':HERE/'source_versions.json','folder_presentation.py':HERE/'folder_presentation.py','megamix.py':HERE/'megamix.py','vcdiff.py':HERE/'vcdiff.py','xor_delta.py':HERE/'xor_delta.py','audio_transform.py':HERE/'audio_transform.py','bank_fix.py':HERE/'bank_fix.py','title_colours.py':HERE/'title_colours.py','arcade_titles.py':HERE/'arcade_titles.py','home_games.py':HERE/'home_games.py','dvd_size.py':HERE/'dvd_size.py','title_fixes.py':HERE/'title_fixes.py','start_bpm.py':HERE/'start_bpm.py','charge_notes.py':HERE/'charge_notes.py','song_levels.py':HERE/'song_levels.py','font_folder.py':HERE/'font_folder.py','prepare_text_fonts.py':HERE/'prepare_text_fonts.py','source_edit.py':HERE/'source_edit.py','release.mmr':capsule}
    if needs_startup:
        for name in ('startup_art.py','native_sprite.py','text_native.py','text_raster.py','bga_codec.py','bga_quantize.py','licenses/QuantOctree.txt'):paths[name]=HERE/name
    if needs_launcher:
        for name in ('iso_launcher.py','native_sprite.py'):paths[name]=HERE/name
    if needs_chart:
        for name in ('chart_transform.py','chart_lz.py','vendor/__init__.py','vendor/blowfish.py','licenses/blowfish-GPL-3.0.txt'):
            paths[name]=HERE/name
    if needs_bga:
        for name in ('bga_transform.py','bga_source_lz.py','bga_codec.py','bga_metadata.py','bga_quantize.py','licenses/QuantOctree.txt'):
            paths[name]=HERE/name
    if needs_text:
        for name in ('deferred_text.py','folder_text.py','folder_glyphs.json','text_assets.py','text_raster.py','text_native.py','text_launcher.py','bga_codec.py','bga_metadata.py'):
            paths[name]=HERE/name
        for name in ('electrolize-OFL.txt','play-OFL.txt','anton-OFL.txt','arimo-OFL.txt','noto-cjk-OFL.txt'):
            p=HERE/'licenses/text-fonts'/name
            if not p.is_file():raise ValueError('Missing text font notice: '+name)
            paths[p.relative_to(HERE).as_posix()]=p
    # Optional cache tools do not change normal build/install dependencies.
    if (HERE/'cache_builder.py').is_file() and (HERE/'cache-engine/engine.json').is_file():
        for name in ('cache_builder.py','build-cache.py','CACHE.txt','CACHE-ja.txt','CACHE-ko.txt'):paths[name]=HERE/name
        for p in sorted((HERE/'cache-engine').rglob('*')):
            if p.is_file():paths[p.relative_to(HERE).as_posix()]=p
    # arcade_import.py and its tools, run from the same folder (tools/holds' three scripts sit beside them)
    for name in ARCADE:paths[name]=HERE/name
    for name in ('hold_sprites.py','note_skins.py','judge_skins.py'):paths[name]=HERE.parent/'holds'/name
    paths['path_names.h']=HERE.parent/'offdisc'/'path_names.h'
    paths['chart_catalog.py']=HERE.parent/'offdisc'/'chart_catalog.py'
    for folder in ('text-fonts','vendor/bemani','licenses/text-fonts'):
        for p in sorted((HERE/folder).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts:paths[p.relative_to(HERE).as_posix()]=p
    for name in ('builder_core.py','builder_text.py','discs.py'):paths[name]=HERE/name
    paths['OMNIMIX Builder.pyw']=HERE/'omnimix_builder.pyw'
    paths['LICENSE']=HERE/'licenses/MEGAMIX-MIT.txt'
    paths['NOTICE.txt']=HERE/'licenses/MEGAMIX-NOTICES.txt'
    paths['requirements-fonts.txt']=HERE/'requirements-fonts.txt'
    for p in sorted((HERE/'fonts').rglob('*.txt')):paths[p.relative_to(HERE).as_posix()]=p
    missing=left_out(paths)
    if missing and needs_text:raise ValueError('Not packed but imported: '+', '.join(missing))
    documents=guides(Path(readme).parent)
    if (HERE/'released.txt').is_file():documents['released.txt']=(HERE/'released.txt').read_bytes()
    if (HERE/'build.txt').is_file():documents['build.txt']=(HERE/'build.txt').read_bytes()     # its number and date, for the title screen
    manifest={}
    for name,p in paths.items():
        h=hashlib.sha256()
        with p.open('rb')as f:
            while chunk:=f.read(8*1024*1024):h.update(chunk)
        manifest[name]=h.hexdigest()
    manifest.update({name:hashlib.sha256(data).hexdigest() for name,data in documents.items()})
    with zipfile.ZipFile(output,'x',zipfile.ZIP_STORED) as archive:
        def fixed(name,data):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;archive.writestr(info,data)
        for name,p in sorted(paths.items()):fixed(name,p.read_bytes())
        for name,data in sorted(documents.items()):fixed(name,data)
        fixed('release-files.json',(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode('utf-8'))
    print('Normal-user release:',output)


def pack_beta(release,output):
    """The same release as a beta Builder: with its marker (builder_core.is_beta)."""
    from builder_core import BETA,RELEASE_LIST
    marker=b'A beta Builder: what it makes says so on the title screen, with the name from its box.\n'
    with zipfile.ZipFile(release) as source,zipfile.ZipFile(output,'x',zipfile.ZIP_STORED) as archive:
        for info in source.infolist():
            if info.filename!=RELEASE_LIST:archive.writestr(info,source.read(info))
        manifest=dict(json.loads(source.read(RELEASE_LIST)),**{BETA:hashlib.sha256(marker).hexdigest()})
        for name,data in ((BETA,marker),(RELEASE_LIST,(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode('utf-8'))):
            info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.external_attr=0o100644<<16;archive.writestr(info,data)
    print('Beta release:',output)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capsule',type=Path);p.add_argument('output',type=Path);p.add_argument('readme',type=Path);a=p.parse_args();pack(a.capsule,a.output,a.readme);pack_beta(a.output,a.output.with_name(a.output.stem+'-beta.zip'))
