"""Encode an overlapping, integer character n-gram model as optional GPOS ss17."""
from collections import defaultdict
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from common import MEASUREMENT_PUA
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.otBase import ValueRecord
from ot_helpers import add_feature, add_lookup, coverage, extension_lookup

BATCH_SIZE = 900  # includes room for class definitions, coverage, and rule offsets


def compile_scorer(font, model, flags):
    assert model['feature_tag'] == 'ss17'
    for tag in ('GSUB', 'GPOS'):
        assert not any(r.FeatureTag == 'ss17' for r in font[tag].table.FeatureList.FeatureRecord)
    cmap = font.getBestCmap()
    weights = model['weights']
    glyphs = sorted({cmap[ord(c)] for g in weights for c in g}, key=font.getGlyphID)
    classes = {g: i + 1 for i, g in enumerate(glyphs)}
    classes.update({flags[g]: classes[g] for g in glyphs})
    starts = defaultdict(set)
    for gram, weight in weights.items():
        starts[weight].add(cmap[ord(gram[0])])
    singles = {}
    for weight in sorted(starts):
        sub = ot.SinglePos()
        sub.Format, sub.ValueFormat = 1, 4
        glyph_set = starts[weight] | {flags[g] for g in starts[weight]}
        sub.Coverage = coverage(glyph_set, font)
        sub.Value = ValueRecord()
        sub.Value.XAdvance = weight
        singles[weight] = add_lookup(font, 'GPOS', extension_lookup('GPOS', 1, [sub]))
    indices, rule_count = [], 0
    for length in (2, 3, 4):
        grams = sorted((g, w) for g, w in weights.items() if len(g) == length)
        subtables = []
        for offset in range(0, len(grams), BATCH_SIZE):
            batch = grams[offset:offset + BATCH_SIZE]
            sub = ot.ChainContextPos()
            sub.Format = 2
            sub.Coverage = coverage([v for g, _ in batch for v in (cmap[ord(g[0])], flags[cmap[ord(g[0])]])], font)
            sub.BacktrackClassDef = ot.ClassDef()
            sub.BacktrackClassDef.classDefs = {}
            sub.InputClassDef = ot.ClassDef()
            sub.InputClassDef.classDefs = classes
            sub.LookAheadClassDef = sub.InputClassDef
            sub.ChainPosClassSet = [None] * (max(classes.values()) + 1)
            for gram, weight in batch:
                first = classes[cmap[ord(gram[0])]]
                if sub.ChainPosClassSet[first] is None:
                    rule_set = ot.ChainPosClassSet()
                    rule_set.ChainPosClassRule = []
                    sub.ChainPosClassSet[first] = rule_set
                rule = ot.ChainPosClassRule()
                rule.Backtrack, rule.BacktrackGlyphCount = [], 0
                # Consume ONE glyph: lookahead must never suppress overlaps.
                rule.Input, rule.InputGlyphCount = [], 1
                rule.LookAhead = [classes[cmap[ord(c)]] for c in gram[1:]]
                rule.LookAheadGlyphCount = length - 1
                record = ot.PosLookupRecord()
                record.SequenceIndex, record.LookupListIndex = 0, singles[weight]
                rule.PosLookupRecord, rule.PosCount = [record], 1
                sub.ChainPosClassSet[first].ChainPosClassRule.append(rule)
                rule_count += 1
            for rule_set in sub.ChainPosClassSet:
                if rule_set:
                    rule_set.ChainPosClassRuleCount = len(rule_set.ChainPosClassRule)
            sub.ChainPosClassSetCount = len(sub.ChainPosClassSet)
            subtables.append(sub)
        if subtables:
            indices.append(add_lookup(font, 'GPOS', extension_lookup('GPOS', 8, subtables)))
    add_feature(font, 'GPOS', 'ss17', indices)
    return dict(rules=rule_count, weights=len(singles), context_lookups=len(indices), batch_size=BATCH_SIZE)


def add_measurement_cmap(font):
    """Alias existing glyphs in supplementary PUA: a single browser script run.

    Chrome splits normal Korean/Latin text into script runs, hiding n-grams
    that cross those boundaries. PUA aliases keep the SAME glyph IDs in a
    Common-script run, without adding glyphs or implementing scoring in JS.
    """
    base = dict(font.getBestCmap())
    aliases = {MEASUREMENT_PUA + font.getGlyphID(g): g for g in set(base.values())}
    tables = [t for t in font['cmap'].tables if t.isUnicode() and t.format == 12]
    if not tables:
        table = CmapSubtable.newSubtable(12)
        table.platformID, table.platEncID, table.language = 3, 10, 0
        table.cmap = base.copy()
        font['cmap'].tables.append(table)
        tables.append(table)
    for table in tables:
        table.cmap.update(aliases)
    return base
