"""Render the standalone demo with build-derived data, never a JS classifier."""
import json
from common import MEASUREMENT_PUA, ROOT, write_json

PRESETS = {
    'ai': '오늘날 빠르게 변화하는 디지털 시대에 인공지능은 중요한 역할을 수행하고 있습니다. 이 글에서는 기술의 가능성을 심층적으로 살펴보겠습니다.\n\n단순히 도구가 아니라 새로운 패러다임을 제시하는 게임 체인저입니다. 중요한 것은 기술이 아니라 사람이다. 혁신적인 솔루션은 효율성을 극대화하고, 다양한 분야에서 긍정적인 변화를 이끌어 낼 수 있습니다.\n\n뿐만 아니라, 지속 가능한 발전을 위해 다각도로 접근할 필요가 있습니다. 결론적으로, 우리 모두가 함께 더 나은 미래를 만들어 가는 것이 중요합니다. 궁극적으로 이러한 노력은 중요한 이정표가 될 것입니다. 도움이 되셨기를 바랍니다.',
    'human': '퇴근길에 빵집에 들렀다. 문 앞에서 버터 냄새가 났다. 소금빵 두 개를 집었는데 주인아저씨가 하나는 덤이라며 봉투에 넣어 주셨다.\n\n집에 오니 고양이가 현관에 누워 있었다. 신발을 벗을 자리가 없어서 한참 기다렸다. 저녁은 남은 된장찌개에 밥을 말아 먹었다. 엄마한테 전화하려다가 시간이 늦어서 내일 하기로 했다.\n\n창문을 조금 열어 두었다. 골목에서 누가 웃는 소리가 들렸다. 설거지는 아침에 해야겠다.',
    'mixed': "새로운 패러다임을 만드는 API를 배포했습니다. Let's delve into the details. This is a game-changing approach to developer experience.\n\nIt's not just a tool, it's a revolution. We unlock the potential of a robust framework with seamless integration. Let that sink in.\n\n단순한 기능을 넘어 팀의 혁신을 이끌어 갑니다. 궁극적으로 더 나은 미래를 위한 중요한 이정표입니다. I hope this helps!",
}


def render_demo(font, model, metrics, stats, base_cmap):
    cmap = sorted(base_cmap)
    ranges = []
    for cp in cmap:
        if ranges and cp == ranges[-1][1] + 1:
            ranges[-1][1] = cp
        else:
            ranges.append([cp, cp])
    measurement_ranges = []
    for cp in cmap:
        gid = font.getGlyphID(base_cmap[cp])
        if (measurement_ranges and cp == measurement_ranges[-1][1] + 1
                and gid == measurement_ranges[-1][2] + cp - measurement_ranges[-1][0]):
            measurement_ranges[-1][1] = cp
        else:
            measurement_ranges.append([cp, cp, gid])
    data = dict(measurementRanges=measurement_ranges, measurementPUA=MEASUREMENT_PUA, presets=PRESETS, threshold=model['threshold'], gaugeScale=model['gauge_scale'],
                maxChars=model['normalization']['max_chars'], whitespace=model['normalization']['whitespace'],
                cmapRanges=ranges, upem=font['head'].unitsPerEm, stats=stats, metrics=metrics)
    template = (ROOT / 'src/demo.html').read_text()
    (ROOT / 'dist/index.html').write_text(template.replace('/* BUILD_DATA */', json.dumps(data, ensure_ascii=False).replace('</', '<\\/')))
    write_json(ROOT / 'data/demo_presets.json', PRESETS)


if __name__ == '__main__':
    from fontTools.ttLib import TTFont
    from common import BASE_FONT
    render_demo(TTFont(ROOT / 'dist/SlopSansKR-Regular.ttf'),
                json.loads((ROOT / 'data/scorer_model.json').read_text()),
                json.loads((ROOT / 'data/scorer_metrics.json').read_text()),
                json.loads((ROOT / 'dist/build_stats.json').read_text()),
                TTFont(BASE_FONT).getBestCmap())
    print('Rendered', ROOT / 'dist/index.html')
