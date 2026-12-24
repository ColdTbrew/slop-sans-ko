"""Same-input HarfBuzz comparison: jiwonMe/slopsans-kr (baseline) vs our Slop Sans KR."""
import json
import os
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
sys.path.insert(0, str(ROOT / 'tests'))
from common import BASE_FONT, integer_score, preprocess
from train_scorer import load_records, split_records
from test_font import KO_POSITIVE, KO_NEGATIVE, EN_POSITIVE, EN_NEGATIVE, MIXED
from demo import PRESETS

BASELINE = Path(os.environ.get('BASELINE_DIST', ROOT.parent / 'slopsans-kr-existing/dist'))
OURS = ROOT / 'dist'


class Shaper:
    def __init__(self, path):
        self.path = path
        font = TTFont(path)
        font.flavor = None
        import io
        buf = io.BytesIO()
        font.save(buf)
        self.font = hb.Font(hb.Face(buf.getvalue()))
        self.names = font.getGlyphOrder()
        self.tt = font

    def shape(self, text, **features):
        b = hb.Buffer()
        b.add_str(text)
        b.guess_segment_properties()
        hb.shape(self.font, b, features)
        return b.glyph_infos, b.glyph_positions

    def flagged(self, text):
        infos, _ = self.shape(text, calt=True)
        return {g.cluster for g in infos if self.names[g.codepoint].endswith('.flag')}

    def width(self, text, **features):
        return sum(p.x_advance for p in self.shape(text, **features)[1])


def summarize(shaper, texts):
    hits = sum(1 for t in texts if shaper.flagged(t))
    chars = sum(len(t.replace(' ', '')) for t in texts)
    flagged = sum(sum(1 for c in shaper.flagged(t) if c < len(t) and t[c] != ' ') for t in texts)
    return dict(n=len(texts), underlined_docs=hits, flagged_chars=flagged, total_chars=chars,
                flagged_char_ratio=round(flagged / chars, 4) if chars else 0)


def main():
    base = {ext: Shaper(BASELINE / f'SlopSansKR.{ext}') for ext in ('ttf', 'woff2')}
    ours = {ext: Shaper(OURS / f'SlopSansKR-Regular.{ext}') for ext in ('ttf', 'woff2')}
    pretendard = Shaper(BASE_FONT)

    records = load_records()
    _, valid = split_records(records)
    val = [records[i] for i in valid]
    ai_docs = [r['text'] for r in val if r['label'] == 1]
    human_docs = [r['text'] for r in val if r['label'] == 0]
    human_negs = KO_NEGATIVE + [PRESETS['human']]

    out = {}
    for ext in ('ttf', 'woff2'):
        b, o = base[ext], ours[ext]
        out[ext] = {
            'ko_positive_sentences': {'baseline': summarize(b, KO_POSITIVE), 'ours': summarize(o, KO_POSITIVE)},
            'katfish_val_ai_docs': {'baseline': summarize(b, ai_docs), 'ours': summarize(o, ai_docs)},
            'katfish_val_human_docs': {'baseline': summarize(b, human_docs), 'ours': summarize(o, human_docs)},
            'ko_negative_and_traps': {'baseline': summarize(b, human_negs), 'ours': summarize(o, human_negs)},
            'en_positive': {'baseline': summarize(b, EN_POSITIVE), 'ours': summarize(o, EN_POSITIVE)},
            'en_negative': {'baseline': summarize(b, EN_NEGATIVE), 'ours': summarize(o, EN_NEGATIVE)},
            'mixed': {'baseline': summarize(b, MIXED), 'ours': summarize(o, MIXED)},
        }
        out[ext]['baseline_fp_sentences'] = [t for t in human_negs if b.flagged(t)]
        out[ext]['ours_fp_sentences'] = [t for t in human_negs if o.flagged(t)]
        out[ext]['baseline_en_fp'] = [t for t in EN_NEGATIVE if b.flagged(t)]
        out[ext]['ours_en_fp'] = [t for t in EN_NEGATIVE if o.flagged(t)]
        out[ext]['baseline_missed_ko_positive'] = [t for t in KO_POSITIVE if not b.flagged(t)]
        out[ext]['ours_missed_ko_positive'] = [t for t in KO_POSITIVE if not o.flagged(t)]

        kern = {}
        for t in ('AV', 'To', 'Wa', 'VA', 'Typography', 'AV To Wa, 한글 Typography'):
            p = pretendard.width(t)
            kern[t] = dict(pretendard=p, baseline=b.width(t, calt=True), ours=o.width(t, calt=True),
                           baseline_err=b.width(t, calt=True) - p, ours_err=o.width(t, calt=True) - p)
        out[ext]['kerning'] = kern

    # ss17 score exactness for ours, absence for baseline
    model = json.loads((ROOT / 'data/scorer_model.json').read_text())
    cmap = pretendard.tt.getBestCmap()
    o = ours['ttf']
    mism = 0
    for r in val:
        t = preprocess(r['text'], cmap)
        delta = o.width(t, calt=False, ss17=True) - o.width(t, calt=False, ss17=False)
        mism += delta != integer_score(t, model['weights'])
    out['ss17'] = dict(validation_docs=len(val), ours_mismatches=mism,
                       baseline_has_gpos='GPOS' in base['ttf'].tt,
                       baseline_has_ss17='ss17' in {r.FeatureTag for r in base['ttf'].tt['GPOS'].table.FeatureList.FeatureRecord} if 'GPOS' in base['ttf'].tt else False)

    specs = {}
    for name, d, stem in (('baseline', BASELINE, 'SlopSansKR'), ('ours', OURS, 'SlopSansKR-Regular')):
        f = TTFont(d / f'{stem}.ttf')
        specs[name] = dict(glyphs=len(f.getGlyphOrder()), ttf_bytes=(d / f'{stem}.ttf').stat().st_size,
                           woff2_bytes=(d / f'{stem}.woff2').stat().st_size, tables=sorted(f.keys()),
                           flag_glyphs=sum(1 for g in f.getGlyphOrder() if g.endswith('.flag')))
    out['specs'] = specs
    (ROOT / 'data/baseline_comparison.json').write_text(json.dumps(out, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
