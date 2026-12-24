"""Boundary-aware, case-insensitive cliché matching entirely in GSUB.

Each phrase gets a lookup: zero-action rejection subtables precede its match
subtable. This makes absent left/right context at run edges a valid boundary.
Wildcards use intersecting Format 3 coverages, with one bounded subtable per
length. All contextual and single substitutions use Extension lookups.
"""
import unicodedata
from collections import defaultdict
from fontTools.ttLib.tables import otTables as ot
from ot_helpers import add_feature, add_lookup, coverage, extension_lookup
from phrases import ALL_PHRASES


def word_character(c, english=False):
    cp = ord(c)
    latin = 'LATIN' in unicodedata.name(c, '') or c == '_'
    hangul = (0xAC00 <= cp <= 0xD7AF or 0x1100 <= cp <= 0x11FF or
              0x3130 <= cp <= 0x318F or 0xA960 <= cp <= 0xA97F or 0xD7B0 <= cp <= 0xD7FF)
    return latin or c.isdecimal() or (hangul and not english)


def context(inputs, backtrack=(), lookahead=(), substitution=None):
    sub = ot.ChainContextSubst()
    sub.Format = 3
    sub.BacktrackCoverage, sub.InputCoverage, sub.LookAheadCoverage = list(backtrack), list(inputs), list(lookahead)
    sub.BacktrackGlyphCount, sub.InputGlyphCount, sub.LookAheadGlyphCount = len(backtrack), len(inputs), len(lookahead)
    sub.SubstLookupRecord = []
    if substitution is not None:
        for i in range(len(inputs)):
            record = ot.SubstLookupRecord()
            record.SequenceIndex, record.LookupListIndex = i, substitution
            sub.SubstLookupRecord.append(record)
    sub.SubstCount = len(sub.SubstLookupRecord)
    return sub


def compile_calt(font, flags):
    cmap = font.getBestCmap()
    alternates = defaultdict(set)
    for glyph in flags:
        alternates[glyph.split('.')[0]].add(glyph)
    def cov(chars):
        glyphs = {cmap[ord(c)] for c in chars if ord(c) in cmap}
        glyphs |= {alternate for g in list(glyphs) for alternate in alternates[g]}
        return coverage(glyphs | {flags[g] for g in glyphs}, font)
    # Chunk large mappings even though delta substitution often compresses them.
    pairs = list(flags.items())
    singles = []
    for i in range(0, len(pairs), 2000):
        sub = ot.SingleSubst()
        sub.mapping = dict(pairs[i:i + 2000])
        singles.append(sub)
    substitute = add_lookup(font, 'GSUB', extension_lookup('GSUB', 1, singles))
    words = {lang: cov(chr(cp) for cp in cmap if word_character(chr(cp), lang == 'en')) for lang in ('ko', 'en')}
    # An unsupported jamo can shape as .notdef. Conservatively reject unknown
    # context as a boundary instead of falsely treating it as punctuation.
    for word_cov in words.values():
        word_cov.glyphs = coverage(word_cov.glyphs + ['.notdef', flags['.notdef']], font).glyphs
    gap = cov(chr(cp) for cp in cmap if cp >= 32 and not chr(cp).isspace() or cp == 32)
    space = cov(' ')
    nonender = cov(chr(cp) for cp in cmap if chr(cp) not in '.!?。！？\n\r')
    chars_cache = {}
    def literal(c, language):
        key = c, language
        if key not in chars_cache:
            chars = c.lower() + c.upper() if language == 'en' and c.isascii() and c.isalpha() else c
            if c == "'":
                chars += '’'
            chars_cache[key] = cov(chars)
        return chars_cache[key]
    indices = []
    # Templates precede fixed prefixes so the complete template can be marked.
    phrases = sorted(ALL_PHRASES, key=lambda p: ('*' not in p.text, -len(p.text)))
    for phrase in phrases:
        subtables = []
        lengths = range(phrase.min_gap, phrase.max_gap + 1) if '*' in phrase.text else [0]
        for length in reversed(list(lengths)):
            inputs = []
            for c in phrase.text:
                inputs.extend([gap] * length if c == '*' else [literal(c, phrase.language)])
            assert all(c.glyphs for c in inputs), phrase.text
            if 'L' in phrase.flags or 'S' in phrase.flags:
                subtables.append(context(inputs, backtrack=[words[phrase.language]]))
            if 'S' in phrase.flags:
                subtables.append(context(inputs, backtrack=[space, nonender]))
            if 'R' in phrase.flags:
                subtables.append(context(inputs, lookahead=[words[phrase.language]]))
            subtables.append(context(inputs, substitution=substitute))
        indices.append(add_lookup(font, 'GSUB', extension_lookup('GSUB', 6, subtables)))
    add_feature(font, 'GSUB', 'calt', indices)
    return dict(phrases=len(phrases), contextual_lookups=len(indices), substitution_lookup=substitute)
