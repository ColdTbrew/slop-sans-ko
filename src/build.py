"""Build Slop Sans KR from the supplied OFL font and our clean-room sources."""
import argparse
import json
import shutil
from collections import Counter

from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import CountReference, OTTableWriter
from common import BASE_FONT, ROOT, write_json
from calt import compile_calt
from demo import render_demo
from layout import restore_layout
from scorer_gpos import add_measurement_cmap, compile_scorer
from underlines import build_underlines


def rename(font):
    names = font['name']
    replacements = {1: 'Slop Sans KR', 2: 'Regular', 3: '1.000;SlopSansKR-Regular',
                    4: 'Slop Sans KR Regular', 5: 'Version 1.000', 6: 'SlopSansKR-Regular',
                    16: 'Slop Sans KR', 17: 'Regular', 18: 'Slop Sans KR Regular',
                    21: 'Slop Sans KR', 22: 'Regular', 25: 'SlopSansKR',
                    10: 'Slop Sans KR. Derivative of Pretendard v1.3.9 under SIL OFL 1.1. '
                        'Cliche highlighting and KatFish (ACL 2025) character model added independently.'}
    for record in names.names:
        if record.nameID in replacements:
            record.string = replacements[record.nameID].encode(record.getEncoding())
    for name_id, value in replacements.items():
        names.setName(value, name_id, 3, 1, 0x409)
    if 'DSIG' in font:
        del font['DSIG']


def layout_stats(font, tag):
    sizes, types = [], Counter()
    for lookup in font[tag].table.LookupList.Lookup:
        types[str(lookup.LookupType)] += 1
        for sub in lookup.SubTable:
            actual = sub.ExtSubTable if lookup.LookupType == (7 if tag == 'GSUB' else 9) else sub
            writer = OTTableWriter(localState={'LookupType': CountReference({'LookupType': None}, 'LookupType', value=actual.LookupType)}, tableTag=tag)
            actual.compile(writer, font)
            sizes.append(len(writer.getAllData()))
    assert max(sizes) < 65536, (tag, max(sizes))
    return dict(lookups=sum(types.values()), lookup_types=dict(types), subtables=len(sizes),
                largest_serialized_subtable_bytes=max(sizes))


def build(retrain=False):
    path = ROOT / 'data/scorer_model.json'
    if retrain or not path.exists():
        from train_scorer import train
        train()
    model = json.loads(path.read_text())
    metrics = json.loads((ROOT / 'data/scorer_metrics.json').read_text())
    font = TTFont(BASE_FONT, recalcTimestamp=False)
    original_gsub = len(font['GSUB'].table.LookupList.Lookup)
    print('Building wave glyphs and COLR layers...', flush=True)
    flags = build_underlines(font)
    print('Appending GSUB cliché rules...', flush=True)
    calt_stats = compile_calt(font, flags)
    print('Restoring kerning and mark membership...', flush=True)
    restore_layout(font, flags)
    print('Compiling ss17 integer model...', flush=True)
    scorer_stats = compile_scorer(font, model, flags)
    base_cmap = add_measurement_cmap(font)
    rename(font)
    assert len(font.getGlyphOrder()) <= 65535
    dist = ROOT / 'dist'
    dist.mkdir(exist_ok=True)
    ttf = dist / 'SlopSansKR-Regular.ttf'
    woff = dist / 'SlopSansKR-Regular.woff2'
    print('Checking subtable sizes...', flush=True)
    layouts = {tag: layout_stats(font, tag) for tag in ('GSUB', 'GPOS')}
    print('Saving TTF...', flush=True)
    font.save(ttf)
    print('Saving WOFF2...', flush=True)
    font.flavor = 'woff2'
    font.save(woff)
    font.flavor = None
    shutil.copyfile(ROOT / 'assets/Pretendard-OFL.txt', dist / 'OFL.txt')
    saved = TTFont(ttf)
    stats = dict(glyph_count=len(font.getGlyphOrder()), original_gsub_lookups=original_gsub,
                 ttf_bytes=ttf.stat().st_size, woff2_bytes=woff.stat().st_size,
                 table_sizes={tag: entry.length for tag, entry in saved.reader.tables.items()},
                 layout=layouts, calt=calt_stats, scorer=scorer_stats,
                 descent=font['OS/2'].usWinDescent)
    write_json(dist / 'build_stats.json', stats)
    render_demo(font, model, metrics, stats, base_cmap)
    saved.close()
    font.close()
    print(json.dumps(stats, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--retrain', action='store_true')
    build(parser.parse_args().retrain)
