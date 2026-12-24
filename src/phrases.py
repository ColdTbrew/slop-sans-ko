"""Curated writing clichés, not claims of authorship. Written for this project.

L/R: non-word boundaries; Korean word = Hangul/jamo, Latin, decimal digit.
S: sentence/run start: immediate preceding word or ordinary space blocks it.
English always uses both Latin/alnum boundaries, independently of Korean.
Stems deliberately omit R; complete adverbials have LR.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Phrase:
    text: str
    category: str
    flags: str = 'L'
    language: str = 'ko'
    min_gap: int = 0
    max_gap: int = 0


def entries(category, text, flags='L'):
    return [Phrase(s.strip(), category, flags) for s in text.strip().split('|') if s.strip()]


KOREAN = (
    entries('intro/opening', '''
오늘날 빠르게 변화하는|급변하는 현대 사회|현대 사회에서 우리는|오늘날의 디지털 시대|
디지털 시대를 살아가는|끊임없이 변화하는 세상|빠르게 변화하는 세상|급변하는 디지털 환경|
현대 사회의 복잡성|오늘날의 복잡한 사회|이 글에서는|이번 글에서는|이번 포스팅에서는|
이번 시간에는|오늘은 여러분과 함께|함께 알아보도록 하겠|함께 살펴보도록 하겠|
자세히 알아보도록 하겠|자세히 살펴보도록 하겠|심층적으로 살펴보|심층적으로 알아보|
본격적으로 알아보|본격적으로 살펴보|차근차근 알아보|차근차근 살펴보|
다양한 측면에서 살펴보|다양한 관점에서 살펴보|그 의미를 살펴보|그 중요성을 살펴보|
그 핵심을 살펴보|그 배경을 살펴보|흥미로운 여정을 시작|탐구의 여정을 시작|
지식의 여정을 떠나|무궁무진한 가능성의 세계|새로운 가능성의 세계|한 번쯤 들어보셨을|
궁금해하시는 분들을 위해|많은 분들이 궁금해하시는|여러분은 어떻게 생각하시나요|
여러분도 경험해 보셨나요|오늘 다룰 주제는|지금부터 자세히|먼저 개념부터 살펴보|
먼저 그 의미를 이해|이 주제를 이해하기 위해|이러한 맥락을 이해하기 위해
''') + entries('conclusion/summary', '''
결론적으로|궁극적으로|요약하자면|정리하자면|종합하자면|종합적으로 볼 때|
다시 말해|다시 말해서|한마디로 정리하면|마지막으로 정리하면|결론부터 말씀드리면|
핵심을 요약하면|지금까지 살펴본 것처럼|앞서 살펴본 바와 같이|이상의 내용을 종합하면|
결론을 도출하자면|요컨대|종합적으로 판단하면|결론을 맺자면|요점을 정리하면
''', 'LR') + entries('conclusion/summary', '''
시사하는 바가 크|시사하는 바가 있|중요한 시사점을 제공|의미 있는 시사점|의미 있는 통찰|
깊이 있는 통찰|풍부한 통찰|새로운 통찰을 제공|긍정적인 변화를 이끌|더 나은 미래를 만들|
더 나은 미래를 향한|밝은 미래를 향한|지속 가능한 미래를 위해|지속 가능한 발전을 위해|
앞으로의 발전이 기대|앞으로의 행보가 기대|향후 발전 방향|미래를 위한 중요한 발걸음|
중요한 첫걸음이 될|모두의 노력이 필요|지속적인 관심과 노력|우리 모두의 과제|
우리 모두가 함께|더욱 중요해질 것|핵심적인 역할을 할 것|중요성을 다시 한번|
핵심 가치를 되새|성공적인 미래를 위한|긍정적인 영향을 미칠 것|지속적인 발전을 도모
''') + entries('translationese/passive', '''
주목할 필요가 있|주목해야 할 점|주목할 만한 점|주목할 만한 변화|주목할 만한 성과|
중요한 역할을 수행|핵심적인 역할을 수행|핵심적인 역할을 담당|중요한 역할을 담당|
중요한 요소로 작용|핵심 요소로 작용|주요 요인으로 작용|중요한 기반이 되|
중요한 토대를 마련|토대가 마련되어|기반이 마련되어|기회가 제공되|가능성이 제시되|
필요성이 제기되|중요성이 강조되|중요성이 부각되|문제가 제기되|논의가 이루어지|
접근이 이루어지|분석이 이루어지|검토가 이루어지|고려되어야 할|이해되어야 할|
인식되어야 할|강조되어야 할|간과할 수 없|간과해서는 안|간과되어서는 안|
아무리 강조해도 지나치지 않|중요성을 과소평가|관점에서 바라볼 필요|맥락에서 이해할 필요|
측면에서 고려할 필요|차원에서 접근할 필요|의미를 부여할 수|영향을 미치는 요소|
영향을 미칠 수 있음을|중요한 의미를 지니|깊은 의미를 지니|의미하는 바는|
이를 통해 알 수 있|이를 통해 확인할 수 있|이를 통해 이해할 수 있|살펴볼 수 있겠
''') + entries('hyperbolic/buzzword', '''
혁신적인 패러다임|새로운 패러다임|패러다임의 전환|패러다임 전환|혁신을 주도|
혁신을 이끌어|혁신적인 솔루션|획기적인 솔루션|맞춤형 솔루션|최적의 솔루션|
통합적인 솔루션|차세대 솔루션|게임 체인저|게임체인저|게임 체인징|
새로운 지평을 열|새로운 장을 열|새로운 시대를 열|새로운 가능성을 열|무한한 가능성|
무궁무진한 가능성|무한한 잠재력|무궁무진한 잠재력|놀라운 잠재력|잠재력을 극대화|
효율성을 극대화|가치를 극대화|시너지를 극대화|시너지 효과를 창출|강력한 시너지|
압도적인 경쟁력|독보적인 경쟁력|차별화된 경쟁력|핵심 경쟁력을 확보|경쟁 우위를 확보|
혁신적인 접근 방식|획기적인 접근 방식|총체적인 접근 방식|다각적인 접근 방식|
미래 지향적인 접근|미래 지향적 사고|통찰력 있는 접근|전방위적인 혁신|혁신의 최전선|
변화의 최전선|혁신의 중심에|디지털 혁신의 핵심|지속 가능한 성장 동력|새로운 성장 동력|
성장의 촉매제|변화의 촉매제|혁신의 촉매제|중요한 이정표|역사적인 이정표|
획기적인 이정표|새로운 이정표|전례 없는 기회|전례 없는 변화|전례 없는 도전|
혁신적인 변화를 가져|비약적인 발전|눈부신 발전|놀라운 변화를 가져|탁월한 가치를 제공
''') + entries('contrast/connector', '''
다각도로|다방면으로|더 나아가|나아가|뿐만 아니라|뿐만아니라|그뿐만 아니라|
이와 더불어|이와 함께|이러한 맥락에서|이런 맥락에서|이러한 관점에서|이러한 측면에서|
이러한 배경에서|이러한 점에서|이를 바탕으로|이를 기반으로|이를 토대로|이를 고려할 때|
이를 감안하면|그럼에도 불구하고|그럼에도불구하고|다른 한편으로는|한편으로는|
반면에|대조적으로|상대적으로 볼 때|구체적으로 살펴보면|보다 구체적으로|
더욱 구체적으로|결과적으로 볼 때|이와 같은 이유로|이러한 이유로|그런 의미에서|
바로 이런 점에서|이와 관련하여|이와 관련해서|이와 동시에|동시에 고려해야 할 점은|
무엇보다 중요한 것은|여기서 중요한 것은|핵심은 바로|관건은 바로|바로 이 지점에서|
한 단계 더 나아가|보다 넓은 관점에서|장기적인 관점에서|거시적인 관점에서|
다각적인 관점에서|종합적인 관점에서
''', 'LR') + entries('chatbot politeness', '''
좋은 질문입니다|훌륭한 질문입니다|아주 좋은 질문|매우 좋은 질문|흥미로운 질문입니다|
정말 흥미로운 질문|좋은 지적입니다|날카로운 지적입니다|말씀하신 내용에 공감|
질문해 주셔서 감사|문의해 주셔서 감사|관심을 가져 주셔서 감사|공유해 주셔서 감사|
도움이 되셨기를|도움이 되었기를|도움이 되기를 바랍|도움이 되셨으면|
도움이 되었으면|도움이 될 수 있기를|유익한 정보가 되었기를|유익한 시간이 되었기를|
궁금한 점이 있으시면|궁금한 점이 있다면|추가 질문이 있으시면|추가 질문이 있다면|
더 궁금하신 점|더 자세한 정보가 필요|추가적인 정보가 필요|추가 설명이 필요|
언제든지 말씀해 주세요|언제든지 질문해 주세요|언제든지 문의해 주세요|편하게 말씀해 주세요|
편하게 질문해 주세요|부담 없이 질문해 주세요|최선을 다해 도와|기꺼이 도와드리|
도와드릴 수 있어 기쁩|함께 고민해 보겠|함께 해결해 나가|차근차근 설명해 드리|
자세히 설명해 드리|알기 쉽게 설명해 드리|쉽게 풀어서 설명해 드리|다음과 같이 정리해 드리|
요청하신 내용을 바탕으로|말씀하신 내용을 바탕으로|제공해 주신 정보를 바탕으로|
개인적인 의견은 없지만|인공지능 언어 모델로서|AI 언어 모델로서
''') + entries('intro/opening', '자, 함께 시작해 볼까요|자, 이제 알아볼까요', 'S')
)

TEMPLATES_KO = [
    Phrase(text, category, flags, 'ko', lo, hi)
    for text, category, flags, lo, hi in [
        ('단순히 *이 아니라', 'contrast/connector', 'L', 1, 14),
        ('단순히 *가 아니라', 'contrast/connector', 'L', 1, 14),
        ('단순히 *것이 아니라', 'contrast/connector', 'L', 1, 14),
        ('단순한 *을 넘어', 'contrast/connector', 'L', 1, 14),
        ('단순한 *를 넘어', 'contrast/connector', 'L', 1, 14),
        ('더 이상 *이 아니라', 'contrast/connector', 'L', 1, 14),
        ('더 이상 *가 아니라', 'contrast/connector', 'L', 1, 14),
        ('중요한 것은 *아니라', 'contrast/connector', 'L', 2, 18),
        ('중요한 것은 *이다', 'conclusion/summary', 'L', 2, 18),
        ('지금부터 *알아보겠', 'intro/opening', 'L', 2, 18),
        ('지금부터 *살펴보겠', 'intro/opening', 'L', 2, 18),
        ('이 글에서는 *살펴보', 'intro/opening', 'L', 2, 18),
        ('이번 글에서는 *알아보', 'intro/opening', 'L', 2, 18),
        ('이번 시간에는 *살펴보', 'intro/opening', 'L', 2, 18),
        ('단순히 *넘어서', 'contrast/connector', 'L', 2, 14),
        ('단순한 *에 그치지 않', 'contrast/connector', 'L', 1, 14),
        ('단순히 *에 그치는 것이 아니라', 'contrast/connector', 'L', 1, 14),
        ('단순한 *이 아닌', 'contrast/connector', 'L', 1, 14),
        ('단순한 *가 아닌', 'contrast/connector', 'L', 1, 14),
        ('더 나은 *을 위한', 'conclusion/summary', 'L', 2, 14),
        ('더 나은 *를 위한', 'conclusion/summary', 'L', 2, 14),
        ('미래의 *을 재정의', 'hyperbolic/buzzword', 'L', 2, 14),
        ('새로운 *의 지평을 열', 'hyperbolic/buzzword', 'L', 2, 14),
        ('핵심은 *에 있', 'conclusion/summary', 'L', 2, 18),
        ('우리 모두 *노력해야', 'conclusion/summary', 'L', 2, 18),
        ('오늘은 *대해 알아보', 'intro/opening', 'L', 2, 18),
    ]
]

ENGLISH = [Phrase(s.strip(), 'english AI-isms', 'LR', 'en') for s in '''
let that sink in|delve into|delving into|deep dive into|dive deep into|in today's fast-paced world|
in today's digital age|in the ever-evolving landscape|ever-evolving landscape|rapidly evolving landscape|
in an increasingly interconnected world|in the realm of|navigate the complexities|navigating the complexities|
a testament to|stands as a testament|a tapestry of|rich tapestry|intricate tapestry|unleash the power|
unlock the potential|unlocking the potential|harness the power|leverage the power|the power of innovation|
a game changer|a game-changer|game-changing|a paradigm shift|paradigm-shifting|revolutionize the way|
revolutionizing the way|redefine the way|pushing the boundaries|push the boundaries|pave the way|
paving the way|at the forefront of|at the heart of|the cornerstone of|a beacon of|a symphony of|
a journey of discovery|embark on a journey|embarking on a journey|embark on this journey|
foster innovation|fostering innovation|seamlessly integrate|seamless integration|holistic approach|
a holistic understanding|robust framework|transformative potential|transformative power|limitless possibilities|
endless possibilities|unprecedented opportunities|unparalleled insights|actionable insights|valuable insights|
it is worth noting|it's worth noting|it is important to note|it's important to note|it is crucial to|
it's crucial to|in conclusion|to sum it up|in summary|ultimately|furthermore|moreover|needless to say|
that being said|with that said|the bottom line|at the end of the day|moving forward|looking ahead|
food for thought|a gentle reminder|here's the thing|here is the thing|the future is bright|
i hope this helps|hope this helps|feel free to ask|let me know if you|great question|excellent question|
as an ai language model|as a large language model
'''.strip().split('|') if s.strip()]

TEMPLATES_EN = [Phrase(s, 'english templates', 'LR', 'en', 1, 24) for s in (
    "it's not just * it's", 'it is not just * it is', "not just * but also",
    "isn't just * it's", "not merely * but", 'more than just * it is',
)]

ALL_PHRASES = KOREAN + TEMPLATES_KO + ENGLISH + TEMPLATES_EN
assert len(KOREAN) >= 250 and len(TEMPLATES_KO) >= 20 and len(ENGLISH) >= 50
assert len({p.text for p in ALL_PHRASES}) == len(ALL_PHRASES)
