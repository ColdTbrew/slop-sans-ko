"""Extend original GPOS and GDEF membership to the corresponding flag glyphs."""
from copy import deepcopy
from fontTools.ttLib.tables import otTables as ot
from ot_helpers import coverage, extension_lookup


def duplicate_coverage(cov, records, flags, font):
    pairs = list(zip(cov.glyphs, records))
    pairs += [(flags[g], deepcopy(r)) for g, r in pairs if g in flags]
    pairs.sort(key=lambda p: font.getGlyphID(p[0]))
    cov.glyphs = [g for g, _ in pairs]
    records[:] = [r for _, r in pairs]


def duplicate_class(definition, flags):
    if definition is not None:
        for glyph, value in list(definition.classDefs.items()):
            if glyph in flags:
                definition.classDefs[flags[glyph]] = value


def restore_subtable(sub, flags, font):
    if isinstance(sub, ot.PairPos):
        if sub.Format == 1:
            for pairs in sub.PairSet:
                additions = []
                for record in pairs.PairValueRecord:
                    if record.SecondGlyph in flags:
                        clone = deepcopy(record)
                        clone.SecondGlyph = flags[record.SecondGlyph]
                        additions.append(clone)
                pairs.PairValueRecord += additions
                pairs.PairValueRecord.sort(key=lambda r: font.getGlyphID(r.SecondGlyph))
                pairs.PairValueCount = len(pairs.PairValueRecord)
            duplicate_coverage(sub.Coverage, sub.PairSet, flags, font)
            sub.PairSetCount = len(sub.PairSet)
            # Bound each pair-set payload below 64KB; chunk first-glyph coverage.
            chunks, batch, size = [], [], 0
            for glyph, pairs in zip(sub.Coverage.glyphs, sub.PairSet):
                estimate = 8 + pairs.PairValueCount * 18
                if batch and size + estimate > 28000:
                    chunks.append(pair_chunk(sub, batch, font))
                    batch, size = [], 0
                batch.append((glyph, pairs))
                size += estimate
            if batch:
                chunks.append(pair_chunk(sub, batch, font))
            return chunks
        duplicate_class(sub.ClassDef1, flags)
        duplicate_class(sub.ClassDef2, flags)
        sub.Coverage = coverage(sub.Coverage.glyphs + [flags[g] for g in sub.Coverage.glyphs if g in flags], font)
    elif isinstance(sub, ot.SinglePos):
        if sub.Format == 2:
            duplicate_coverage(sub.Coverage, sub.Value, flags, font)
            sub.ValueCount = len(sub.Value)
        else:
            sub.Coverage = coverage(sub.Coverage.glyphs + [flags[g] for g in sub.Coverage.glyphs if g in flags], font)
    elif isinstance(sub, (ot.MarkBasePos, ot.MarkLigPos, ot.MarkMarkPos)):
        if isinstance(sub, ot.MarkBasePos):
            fields = [('MarkCoverage', 'MarkArray', 'MarkRecord', 'MarkCount'),
                      ('BaseCoverage', 'BaseArray', 'BaseRecord', 'BaseCount')]
        elif isinstance(sub, ot.MarkLigPos):
            fields = [('MarkCoverage', 'MarkArray', 'MarkRecord', 'MarkCount'),
                      ('LigatureCoverage', 'LigatureArray', 'LigatureAttach', 'LigatureCount')]
        else:
            fields = [('Mark1Coverage', 'Mark1Array', 'MarkRecord', 'MarkCount'),
                      ('Mark2Coverage', 'Mark2Array', 'Mark2Record', 'Mark2Count')]
        for cov_name, array_name, record_name, count_name in fields:
            array = getattr(sub, array_name)
            records = getattr(array, record_name)
            duplicate_coverage(getattr(sub, cov_name), records, flags, font)
            setattr(array, count_name, len(records))
    return [sub]


def pair_chunk(source, batch, font):
    sub = ot.PairPos()
    sub.Format, sub.ValueFormat1, sub.ValueFormat2 = 1, source.ValueFormat1, source.ValueFormat2
    sub.Coverage = coverage([g for g, _ in batch], font)
    sub.PairSet = [p for _, p in batch]
    sub.PairSetCount = len(batch)
    return sub


def restore_layout(font, flags):
    gdef = font['GDEF'].table
    duplicate_class(gdef.GlyphClassDef, flags)
    duplicate_class(getattr(gdef, 'MarkAttachClassDef', None), flags)
    if getattr(gdef, 'MarkGlyphSetsDef', None):
        for cov in gdef.MarkGlyphSetsDef.Coverage:
            cov.glyphs = coverage(cov.glyphs + [flags[g] for g in cov.glyphs if g in flags], font).glyphs
    lookups = font['GPOS'].table.LookupList.Lookup
    for i, lookup in enumerate(lookups):
        subtables = []
        real_type = lookup.SubTable[0].ExtensionLookupType if lookup.LookupType == 9 else lookup.LookupType
        for wrapped in lookup.SubTable:
            sub = wrapped.ExtSubTable if lookup.LookupType == 9 else wrapped
            subtables.extend(restore_subtable(sub, flags, font))
        replacement = extension_lookup('GPOS', real_type, subtables, lookup.LookupFlag)
        if lookup.LookupFlag & 0x10:
            replacement.MarkFilteringSet = lookup.MarkFilteringSet
        lookups[i] = replacement
