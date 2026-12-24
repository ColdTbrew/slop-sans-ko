"""Small constructors for append-only OpenType layout compilation."""
from copy import deepcopy
from fontTools.ttLib.tables import otTables as ot


def coverage(glyphs, font):
    cov = ot.Coverage()
    cov.glyphs = sorted(set(glyphs), key=font.getReverseGlyphMap().__getitem__)
    return cov


def extension_lookup(kind, lookup_type, subtables, flags=0):
    lookup = ot.Lookup()
    lookup.LookupType = 7 if kind == 'GSUB' else 9
    lookup.LookupFlag = flags
    lookup.SubTable = []
    for sub in subtables:
        ext = ot.ExtensionSubst() if kind == 'GSUB' else ot.ExtensionPos()
        ext.Format, ext.ExtensionLookupType, ext.ExtSubTable = 1, lookup_type, sub
        lookup.SubTable.append(ext)
    lookup.SubTableCount = len(lookup.SubTable)
    return lookup


def add_lookup(font, tag, lookup):
    table = font[tag].table.LookupList
    index = len(table.Lookup)
    table.Lookup.append(lookup)
    table.LookupCount = len(table.Lookup)
    return index


def ensure_scripts(font, tag):
    table = font[tag].table
    scripts = table.ScriptList.ScriptRecord
    default = next(r.Script for r in scripts if r.ScriptTag == 'DFLT')
    for script_tag in ('hang', 'kore', 'latn'):
        if not any(r.ScriptTag == script_tag for r in scripts):
            record = ot.ScriptRecord()
            record.ScriptTag, record.Script = script_tag, deepcopy(default)
            scripts.append(record)
    scripts.sort(key=lambda r: r.ScriptTag)
    table.ScriptList.ScriptCount = len(scripts)


def add_feature(font, tag, feature_tag, indices):
    """Append to existing features; sort records and remap every LangSys index."""
    ensure_scripts(font, tag)
    table = font[tag].table
    records = table.FeatureList.FeatureRecord
    existing = [i for i, r in enumerate(records) if r.FeatureTag == feature_tag]
    if existing:
        for i in existing:
            feature = records[i].Feature
            feature.LookupListIndex += list(indices)
            feature.LookupCount = len(feature.LookupListIndex)
        feature_index = existing[0]
    else:
        record = ot.FeatureRecord()
        record.FeatureTag, record.Feature = feature_tag, ot.Feature()
        record.Feature.FeatureParams = None
        record.Feature.LookupListIndex = list(indices)
        record.Feature.LookupCount = len(indices)
        feature_index = len(records)
        records.append(record)
    for script in table.ScriptList.ScriptRecord:
        if script.Script.DefaultLangSys is None:
            lang = ot.LangSys()
            lang.LookupOrder, lang.ReqFeatureIndex, lang.FeatureIndex = None, 0xFFFF, []
            script.Script.DefaultLangSys = lang
        langs = [script.Script.DefaultLangSys] + [l.LangSys for l in script.Script.LangSysRecord]
        for lang in langs:
            if not any(i in lang.FeatureIndex for i in (existing or [feature_index])):
                lang.FeatureIndex.append(feature_index)
            lang.FeatureCount = len(lang.FeatureIndex)
    ordered = sorted(enumerate(records), key=lambda x: x[1].FeatureTag)
    mapping = {old: new for new, (old, _) in enumerate(ordered)}
    table.FeatureList.FeatureRecord = [r for _, r in ordered]
    table.FeatureList.FeatureCount = len(records)
    for script in table.ScriptList.ScriptRecord:
        for lang in [script.Script.DefaultLangSys] + [l.LangSys for l in script.Script.LangSysRecord]:
            if lang is not None:
                lang.FeatureIndex = sorted(mapping[i] for i in lang.FeatureIndex)
                if lang.ReqFeatureIndex != 0xFFFF:
                    lang.ReqFeatureIndex = mapping[lang.ReqFeatureIndex]
