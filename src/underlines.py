"""Quadratic wave outlines and COLR v0 layers with identical foreground rendering."""
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.pens.ttGlyphPen import TTGlyphPen

WAVE_CENTER = -560
WAVE_AMPLITUDE = 36
WAVE_THICKNESS = 64
DESCENT = 700


def wave(width):
    pen = TTGlyphPen(None)
    if not width:
        return pen.glyph()
    # Two quadratic arches per cycle. Endpoint slopes match across glyphs.
    cycles = max(1, round(width / 280))
    step = width / (cycles * 2)
    half = WAVE_THICKNESS / 2
    points = [(round(i * step), WAVE_CENTER) for i in range(cycles * 2 + 1)]
    controls = [(round((i + .5) * step), WAVE_CENTER + (1 if i % 2 == 0 else -1) * WAVE_AMPLITUDE * 2)
                for i in range(cycles * 2)]
    pen.moveTo((0, WAVE_CENTER + half))
    for i, (cx, cy) in enumerate(controls):
        pen.qCurveTo((cx, cy + half), (points[i + 1][0], WAVE_CENTER + half))
    pen.lineTo((width, WAVE_CENTER - half))
    for i in reversed(range(len(controls))):
        cx, cy = controls[i]
        pen.qCurveTo((cx, cy - half), (points[i][0], WAVE_CENTER - half))
    pen.closePath()
    return pen.glyph()


def build_underlines(font):
    original = list(font.getGlyphOrder())
    assert len(original) * 3 <= 65535
    glyf, metrics = font['glyf'], font['hmtx'].metrics
    flags, layers = {}, {}
    visible = set(font.getBestCmap().values())
    # Include non-cmap alternates too, so existing substitutions can still be colored.
    for name in original:
        width, bearing = metrics[name]
        rule, flag = name + '.line', name + '.flag'
        glyf[rule] = wave(width)
        metrics[rule] = (width, 0)
        is_visible = glyf[name].numberOfContours != 0
        pen = TTGlyphPen(glyf)
        if is_visible:
            pen.addComponent(name, (1, 0, 0, 1, 0, 0))
        if width:
            pen.addComponent(rule, (1, 0, 0, 1, 0, 0))
        glyf[flag] = pen.glyph()
        metrics[flag] = (width, min(bearing, 0) if width else bearing)
        flags[name] = flag
        if is_visible or name in visible:
            layers[name] = [(name, 0xFFFF)]
        layers[flag] = ([(name, 0xFFFF)] if is_visible else []) + [(rule, 0)]
    font.setGlyphOrder(original + [g + '.line' for g in original] + [g + '.flag' for g in original])
    font['maxp'].numGlyphs = len(font.getGlyphOrder())
    font['COLR'] = buildCOLR(layers, version=0, glyphMap=font.getReverseGlyphMap())
    font['CPAL'] = buildCPAL([[(.94, .22, .27, 1.0)]])
    font['OS/2'].usWinDescent = max(font['OS/2'].usWinDescent, DESCENT)
    font['OS/2'].sTypoDescender = min(font['OS/2'].sTypoDescender, -DESCENT)
    font['hhea'].descent = min(font['hhea'].descent, -DESCENT)
    return flags
