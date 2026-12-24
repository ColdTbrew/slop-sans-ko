"""Independent HarfBuzz checks of matching, layout, and integer score encoding."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import BaseTable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from common import BASE_FONT, integer_score, preprocess
from demo import PRESETS
from phrases import KOREAN, ENGLISH, TEMPLATES_KO, TEMPLATES_EN
from train_scorer import load_records, split_records, metrics
from build import layout_stats

KO_POSITIVE = [
    '오늘날 빠르게 변화하는 세상에서 배웁니다.', '이 글에서는 기술을 살펴보겠습니다.',
    '함께 알아보도록 하겠습니다.', '결론적으로, 다음 주에 시작합니다.', '궁극적으로 협력이 필요합니다.',
    '다각도로 검토합니다.', '종합하자면 모두의 책임입니다.', '중요한 이정표가 되었습니다.',
    '혁신적인 패러다임을 제안합니다.', '이 문제를 간과할 수 없습니다.',
    '필요성이 제기되고 있습니다.', '핵심적인 역할을 수행합니다.', '새로운 지평을 열어 갑니다.',
    '게임 체인저가 등장했습니다.', '게임체인저를 소개합니다.', '뿐만 아니라, 비용도 줄었습니다.',
    '뿐만아니라 품질도 좋습니다.', '그럼에도 불구하고, 노력해야 합니다.',
    '좋은 질문입니다.', '도움이 되셨기를 바랍니다.', '궁금한 점이 있으시면 말씀하세요.',
    '자, 함께 시작해 볼까요?', '단순히 도구가 아니라 동료입니다.',
    '단순히 기술이 아니라 문화입니다.', '단순히 읽는 것이 아니라 쓰는 일입니다.',
    '단순한 기능을 넘어 경험이 됩니다.', '단순한 도구를 넘어 변화가 됩니다.',
    '더 이상 기술이 아니라 문화입니다.', '더 이상 도구가 아니라 동료입니다.',
    '중요한 것은 속도가 아니라 신뢰입니다.', '중요한 것은 신뢰이다.',
    '지금부터 원리를 알아보겠습니다.', '지금부터 배경을 살펴보겠습니다.',
    '이 글에서는 협력 방안을 살펴보겠습니다.', '오늘은 기술에 대해 알아보겠습니다.',
    '새로운 기술의 지평을 열겠습니다.', '더 나은 사회를 위한 노력입니다.',
]
KO_NEGATIVE = [
    '어제 친구랑 국수를 먹었다.', '비가 와서 우산을 챙겼다.', '냉장고에 우유가 없네.',
    '고양이가 창가에서 잔다.', '버스가 늦어서 뛰어갔다.', '엄마가 보내 준 김치가 맛있다.',
    '오늘 저녁은 집에서 먹자.', '나는 그 책을 세 번 읽었다.', '회의는 내일 열 시야.',
    '창문 좀 닫아 줄래?', '수요일에는 수영을 간다.', '사과 두 개를 샀다.',
    '결론적으로말하면 틀렸다.', '궁극적으로는 달라질까?', '다각도로검토했다.',
    '초결론적으로 정리했다.', 'abc결론적으로 말한다.', '3결론적으로 말한다.',
    'ᄀ결론적으로 말한다.', 'ㄱ결론적으로 말한다.', '뿐만 아니라면 어떨까?',
    '그는, 자, 함께 시작해 볼까요 하고 물었다.',
]
EN_POSITIVE = ['Let that sink in', 'LET THAT SINK IN!', 'let THAT sink IN.', 'delve into',
               'DELVE INTO the details.', "It's not just a tool, it's a revolution",
               'IT IS NOT JUST AN APP, IT IS A MOVEMENT.', 'A game-changing approach.',
               'Unlock the potential of this library.', 'I hope this helps.',
               'not just a library but also a platform']
EN_NEGATIVE = ['Let that sink into the sand', 'hello world', 'We delved into the cave.',
               'undelve into a cave', 'delve intoextra text', 'xLet that sink in',
               'Let that sink in2', 'Let that sink inside', 'ultimatelyx', 'xultimately',
               'great questions', 'The game changed yesterday.']
MIXED = ['API를 배포하고 delve into the details 해보세요.',
         '궁극적으로 this is a game-changing approach 입니다.',
         "Let that sink in. 중요한 이정표가 됩니다.",
         '단순히 API 42가 아니라 협업입니다.']


def load_font(path):
    """Preserve binary Coverage sharing while checking every unique Coverage.

    Wildcard coverages are referenced thousands of times in the binary. A
    normal eager decompile expands each reference into a separate 29k-item
    list. Reusing tables at the same binary offset avoids multi-GB test RAM.
    """
    font = TTFont(path, lazy=True, checkChecksums=2)
    cached = {}
    def visit(obj):
        if isinstance(obj, BaseTable):
            key = None
            if isinstance(obj, ot.Coverage) and 'reader' in vars(obj):
                reader = vars(obj)['reader']
                key = (reader.tableTag, reader.offset)
                if key in cached:
                    return cached[key]
            obj.ensureDecompiled()
            if isinstance(obj, ot.Coverage):
                ids = [font.getGlyphID(g) for g in obj.glyphs]
                assert ids == sorted(set(ids)), 'Coverage is not strictly glyph-ID sorted'
                if key is not None:
                    cached[key] = obj
                return obj
            for name, value in list(vars(obj).items()):
                setattr(obj, name, visit(value))
        elif isinstance(obj, list):
            for i in range(len(obj)):
                obj[i] = visit(obj[i])
        return obj
    for tag in ('GSUB', 'GPOS', 'GDEF'):
        visit(font[tag].table)
    return font


class FontTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ttf_path = ROOT / 'dist/SlopSansKR-Regular.ttf'
        cls.font = load_font(cls.ttf_path)
        cls.base = load_font(BASE_FONT)
        cls.cmap = cls.base.getBestCmap()
        cls.hb = hb.Font(hb.Face(cls.ttf_path.read_bytes()))
        cls.original = hb.Font(hb.Face(BASE_FONT.read_bytes()))
        cls.names = cls.font.getGlyphOrder()
        cls.model = json.loads((ROOT / 'data/scorer_model.json').read_text())
        cls.report = json.loads((ROOT / 'data/scorer_metrics.json').read_text())

    @classmethod
    def tearDownClass(cls):
        cls.font.close()
        cls.base.close()

    def shape(self, text, font=None, **features):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        opts = {'calt': True, 'ss17': False, 'kern': True}
        opts.update(features)
        hb.shape(font or self.hb, buf, opts)
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text, font=None, **features):
        return sum(p.x_advance for p in self.shape(text, font, **features)[1])

    def flagged(self, text):
        return {g.cluster for g in self.shape(text)[0] if self.names[g.codepoint].endswith('.flag')}

    def test_files_names_license_and_glyph_limit(self):
        self.assertLessEqual(len(self.names), 65535)
        for ext in ('ttf', 'woff2'):
            path = ROOT / f'dist/SlopSansKR-Regular.{ext}'
            self.assertTrue(path.is_file())
            with load_font(path) as font:
                font.ensureDecompiled()
                self.assertEqual(len(font.getGlyphOrder()), len(self.names))
                self.assertEqual(font['name'].getDebugName(1), 'Slop Sans KR')
                self.assertEqual(font['name'].getDebugName(6), 'SlopSansKR-Regular')
        self.assertEqual((ROOT / 'dist/OFL.txt').read_bytes(), (ROOT / 'assets/Pretendard-OFL.txt').read_bytes())
        self.assertTrue(all(cp in self.cmap for cp in range(0xAC00, 0xD7A4)))

    def test_dictionary_sizes_and_flags(self):
        self.assertGreaterEqual(len(KOREAN), 250)
        self.assertGreaterEqual(len(ENGLISH), 50)
        self.assertGreaterEqual(len(TEMPLATES_KO), 20)
        self.assertGreaterEqual(len(TEMPLATES_EN), 3)
        by_text = {p.text: p for p in KOREAN}
        for text in ('결론적으로', '궁극적으로', '다각도로'):
            self.assertEqual(by_text[text].flags, 'LR')
        for text in ('중요한 이정표', '혁신적인 패러다임', '간과할 수 없'):
            self.assertEqual(by_text[text].flags, 'L')
        self.assertTrue(all(p.flags == 'LR' for p in ENGLISH + TEMPLATES_EN))

    def test_korean_positives(self):
        for text in KO_POSITIVE:
            with self.subTest(text=text):
                self.assertTrue(self.flagged(text))

    def test_korean_negatives(self):
        for text in KO_NEGATIVE + [PRESETS['human']]:
            with self.subTest(text=text):
                self.assertFalse(self.flagged(text))

    def test_english_and_mixed(self):
        for text in EN_POSITIVE + MIXED:
            with self.subTest(text=text):
                self.assertTrue(self.flagged(text))
        for text in EN_NEGATIVE:
            with self.subTest(text=text):
                self.assertFalse(self.flagged(text))

    def test_every_fixed_phrase_marks_the_entire_literal(self):
        for phrase in KOREAN + ENGLISH:
            text = phrase.text.upper() if phrase.language == 'en' else phrase.text
            with self.subTest(text=text):
                self.assertEqual(self.flagged(text), set(range(len(text))))

    def test_template_gap_limits_and_full_coverage(self):
        for phrase in TEMPLATES_KO + TEMPLATES_EN:
            for n in (phrase.min_gap, phrase.max_gap):
                gap = ('가' if phrase.language == 'ko' else 'x') * n
                text = phrase.text.replace('*', gap)
                with self.subTest(text=text):
                    self.assertEqual(self.flagged(text), set(range(len(text))))
        for text in ('단순히 이 아니라', '단순히 ' + '가' * 15 + '이 아니라',
                     "it's not just " + 'x' * 25 + " it's"):
            with self.subTest(text=text):
                self.assertFalse(self.flagged(text))

    def test_baseline_kerning_identical(self):
        for text in ('AV', 'To', 'Wa', 'VA', 'Typography', 'AV To Wa, 한글 Typography'):
            with self.subTest(text=text):
                self.assertEqual(self.width(text, self.original), self.width(text))
        for glyph, metric in self.base['hmtx'].metrics.items():
            self.assertEqual(metric, self.font['hmtx'].metrics[glyph])
            self.assertEqual(metric[0], self.font['hmtx'].metrics[glyph + '.flag'][0])

    def test_calt_metric_invariance(self):
        for text in KO_POSITIVE + EN_POSITIVE + MIXED + list(PRESETS.values()) + ["It's not just AV To Wa, it's useful."]:
            with self.subTest(text=text):
                self.assertEqual(self.width(text, calt=True), self.width(text, calt=False))
        # Marks and explicit caps spacing also inherit positioning on substitutions.
        for text in ('DELVE INTO', 'game-changing', 'GAME-CHANGING', 'Let that sink in\u0301'):
            for cpsp in (False, True):
                with self.subTest(text=text, cpsp=cpsp):
                    self.assertEqual(self.width(text, calt=True, cpsp=cpsp), self.width(text, calt=False, cpsp=cpsp))

    def test_mark_positions_on_flagged_base(self):
        text = 'Let that sink in\u0325\u0325'
        self.assertTrue(self.flagged(text))
        before = self.shape(text, calt=False)[1]
        after = self.shape(text, calt=True)[1]
        self.assertEqual([(p.x_advance, p.y_advance, p.x_offset, p.y_offset) for p in before],
                         [(p.x_advance, p.y_advance, p.x_offset, p.y_offset) for p in after])

    def test_quantized_gpos_exact_all_validation_and_presets(self):
        records = load_records()
        _, valid = split_records(records)
        passages = [records[i]['text'] for i in valid] + list(PRESETS.values())
        passages += ['가나다 가나다', '12345\t67890\n결론적으로.', 'AV To Wa Typography',
                     '  Hello\u2003world!\n한국어 😀 42 ', '  ']
        self.assertGreaterEqual(len(passages), 50)
        mismatches = []
        for n, passage in enumerate(passages):
            text = preprocess(passage, self.cmap)
            expected = integer_score(text, self.model['weights'])
            for kern in (False, True):
                off = self.width(text, ss17=False, calt=False, kern=kern)
                on = self.width(text, ss17=True, calt=False, kern=kern)
                if on - off != expected:
                    mismatches.append((n, kern, on - off, expected, text[:60]))
        self.assertEqual(mismatches, [], f'{len(mismatches)} integer score mismatches: {mismatches[:10]}')
        print(f'  Exact ss17 deltas: {len(passages)} passages × 2 kerning modes, zero mismatches')

    def test_split_and_metrics_recomputed_from_integer_weights(self):
        records = load_records()
        train, valid = split_records(records)
        self.assertFalse({records[i]['group'] for i in train} & {records[i]['group'] for i in valid})
        self.assertEqual([records[i]['id'] for i in valid], self.report['split']['validation_ids'])
        self.assertEqual(len({records[i]['group'] for i in valid}), 60)
        self.assertEqual(len({records[i]['group'] for i in train}), 240)
        texts = [preprocess(records[i]['text'], self.cmap) for i in valid]
        scores = np.array([integer_score(t, self.model['weights']) / len(t) for t in texts])
        labels = np.array([records[i]['label'] for i in valid])
        for genre in ('overall', 'abstract', 'essay', 'poetry'):
            mask = np.ones(len(valid), dtype=bool) if genre == 'overall' else np.array([records[i]['genre'] == genre for i in valid])
            result = metrics(labels[mask], scores[mask], self.model['threshold'])
            expected = self.report['overall'] if genre == 'overall' else self.report['per_genre'][genre]
            for key in ('auroc', 'accuracy', 'tpr', 'fpr', 'tpr_at_fpr_le_05'):
                self.assertAlmostEqual(result[key], expected[key], places=12, msg=f'{genre} {key}')

    def test_gsub_preservation_and_all_script_registration(self):
        original = self.base['GSUB'].table.LookupList.Lookup
        current = self.font['GSUB'].table.LookupList.Lookup
        for a, b in zip(original, current):
            self.assertEqual(a.LookupType, b.LookupType)
            self.assertEqual(a.SubTableCount, b.SubTableCount)
            # XML compares every rule, reference, and lookup flag independent of offsets.
            from fontTools.misc.xmlWriter import XMLWriter
            from io import BytesIO
            def xml(lookup, font):
                data = BytesIO()
                lookup.toXML(XMLWriter(data), font)
                return data.getvalue()
            self.assertEqual(xml(a, self.base), xml(b, self.font))
        for tag, feature in [('GSUB', 'calt'), ('GPOS', 'ss17')]:
            table = self.font[tag].table
            self.assertTrue({'DFLT', 'hang', 'kore', 'latn'} <= {r.ScriptTag for r in table.ScriptList.ScriptRecord})
            indices = {i for i, r in enumerate(table.FeatureList.FeatureRecord) if r.FeatureTag == feature}
            for script in table.ScriptList.ScriptRecord:
                for lang in [script.Script.DefaultLangSys] + [r.LangSys for r in script.Script.LangSysRecord]:
                    self.assertTrue(indices & set(lang.FeatureIndex))
        classes = self.font['GDEF'].table.GlyphClassDef.classDefs
        for glyph, value in self.base['GDEF'].table.GlyphClassDef.classDefs.items():
            self.assertEqual(classes[glyph + '.flag'], value)

    def test_coverages_sorted_and_subtables_bounded(self):
        seen = set()
        def walk(obj):
            if id(obj) in seen:
                return
            seen.add(id(obj))
            if isinstance(obj, ot.Coverage):
                ids = [self.font.getGlyphID(g) for g in obj.glyphs]
                self.assertEqual(ids, sorted(set(ids)))
            if isinstance(obj, (list, tuple)):
                for x in obj:
                    walk(x)
            elif hasattr(obj, '__dict__'):
                for x in vars(obj).values():
                    walk(x)
        for tag in ('GSUB', 'GPOS', 'GDEF'):
            walk(self.font[tag].table)
        for tag in ('GSUB', 'GPOS'):
            self.assertLess(layout_stats(self.font, tag)['largest_serialized_subtable_bytes'], 65536)
        for lookup in self.font['GPOS'].table.LookupList.Lookup:
            self.assertEqual(lookup.LookupType, 9)
        for lookup in self.font['GSUB'].table.LookupList.Lookup[len(self.base['GSUB'].table.LookupList.Lookup):]:
            self.assertEqual(lookup.LookupType, 7)

    def test_color_layers_and_descender_clearance(self):
        layers = self.font['COLR'].ColorLayers
        for glyph in set(self.cmap.values()):
            self.assertEqual([(r.name, r.colorID) for r in layers[glyph]], [(glyph, 0xFFFF)])
        for char in 'gypqj결론적으로':
            glyph = self.cmap[ord(char)]
            self.assertEqual([(r.name, r.colorID) for r in layers[glyph + '.flag']],
                             [(glyph, 0xFFFF), (glyph + '.line', 0)])
            line = self.font['glyf'][glyph + '.line']
            original = self.font['glyf'][glyph]
            self.assertLess(line.yMax, original.yMin)
            self.assertLessEqual(-line.yMin, self.font['OS/2'].usWinDescent)
            self.assertLessEqual(-line.yMin, -self.font['hhea'].descent)
            self.assertLessEqual(-line.yMin, -self.font['OS/2'].sTypoDescender)
        space = self.cmap[32]
        self.assertEqual([(r.name, r.colorID) for r in layers[space + '.flag']], [(space + '.line', 0)])


if __name__ == '__main__':
    unittest.main(verbosity=2)
