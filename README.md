# Slop Sans KR

<p align="center"><img src="docs/demo.png" alt="Slop Sans KR 데모: 한국어 AI 상투어에 빨간 물결 밑줄이 그어지고 문서 AI 문체 신호가 95.0으로 표시된 화면" width="100%"></p>

<p align="center">
  <strong>타이핑하는 동안 한국어·영어 AI 상투어에 빨간 물결 밑줄을 긋는 글꼴.</strong><br>
  밑줄은 JavaScript 없이 글꼴 안의 OpenType 규칙만으로 그려지고, 문서 전체의 AI 문체 신호는 글자 폭에 새겨진 작은 선형 분류기로 계산됩니다.
</p>

<p align="center">
  <a href="https://coldtbrew.github.io/slop-sans-ko/"><img alt="Live Demo" src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-ff2d3c"></a>
  <a href="LICENSE"><img alt="Code license MIT" src="https://img.shields.io/badge/code-MIT-0A0A0A"></a>
  <a href="dist/OFL.txt"><img alt="Font license OFL-1.1" src="https://img.shields.io/badge/font-OFL--1.1-0A0A0A"></a>
  <img alt="Font size 1.1 MB WOFF2" src="https://img.shields.io/badge/WOFF2-1.1%20MB-0A0A0A">
</p>

<p align="center"><a href="https://coldtbrew.github.io/slop-sans-ko/"><strong>라이브 데모 열기 →</strong></a></p>

<p align="center"><img src="docs/closeup.png" alt="한글과 영문 아래에 글자와 겹치지 않게 그려진 빨간 물결 밑줄 확대" width="70%"></p>

## 핵심 기능

- **JS 0줄 밑줄** — GSUB `calt` 문맥 규칙이 상투어를 찾아 글자를 밑줄 변형 글리프로 바꾸고, COLR v0/CPAL이 물결선을 빨갛게 칠합니다. 한국어 고정 구문·와일드카드 템플릿과 영어 AI 상투어를 함께 담고 있고, 조사·어미·띄어쓰기 경계를 구문별로 따집니다.
- **Pretendard 커닝 100% 보존** — Pretendard v1.3.9를 바탕으로 만들었고, 밑줄 글리프도 원래 글리프의 커닝·마크 규칙에 함께 등록했습니다. 밑줄이 그어져도 영문·한영 혼합 텍스트의 폭이 Pretendard 원본과 같습니다.
- **문서 AI 문체 점수** — GPOS `ss17`에 문자 2–4gram 선형 분류기 가중치를 글자 폭 변화로 넣었습니다. 데모는 `ss17`을 끈 폭과 켠 폭의 차이만 재서 점수를 보여 줍니다. 입력한 글은 브라우저 밖으로 나가지 않습니다.

## 설치와 사용

**컴퓨터에 설치**

1. [dist/SlopSansKR-Regular.ttf](dist/SlopSansKR-Regular.ttf)를 내려받아 설치합니다.
2. 문맥 대체(`calt`)를 지원하는 편집기에서 글꼴을 **Slop Sans KR**로 바꿉니다. 일부 앱은 `calt`를 끄거나 줄을 바꿀 때 문맥을 끊습니다.

**웹에서 사용**

```css
@font-face {
  font-family: "Slop Sans KR";
  src: url("./SlopSansKR-Regular.woff2") format("woff2"),
       url("./SlopSansKR-Regular.ttf") format("truetype");
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}

.draft {
  font-family: "Slop Sans KR", sans-serif;
  font-feature-settings: "calt" 1;
  line-height: 1.6;
}
```

- `calt`는 기본으로 켜져 있습니다. 밑줄을 끄려면 `font-feature-settings: "calt" 0;`을 지정합니다.
- `ss17`은 기본으로 꺼져 있고, 켜면 글자 폭이 점수만큼 달라집니다. 보이는 글에는 켜지 말고, 숨긴 측정용 요소에서만 켜고 끈 폭을 비교하세요. [dist/index.html](dist/index.html)에 이 측정 방식이 들어 있습니다.

## 비교와 검증

### 기존 한국어 포팅과 비교

같은 입력을 HarfBuzz로 셰이핑해 [jiwonMe/slopsans-kr](https://github.com/jiwonMe/slopsans-kr)와 비교했습니다. 스크립트는 [tests/compare_baseline.py](tests/compare_baseline.py), 전체 결과는 [data/baseline_comparison.json](data/baseline_comparison.json)에 있습니다.

| 항목 | jiwonMe/slopsans-kr | Slop Sans KR |
| --- | ---: | ---: |
| 한국어 양성 예문 37개 중 밑줄 | 27 | 37 |
| 한국어 음성·경계 함정 23개 중 오탐 | 5 | 0 |
| 영어 양성 11개 중 밑줄 | 0 | 11 |
| 한영 혼합 4개 중 밑줄 | 3 | 4 |
| KatFish 검증셋 AI 글 317건 중 밑줄이 걸린 문서 | 136 | 94 |
| KatFish 검증셋 사람 글 97건 중 밑줄이 걸린 문서 | 27 | 9 |
| Pretendard 대비 폭 오차 ("AV To Wa, 한글 Typography") | +567 units | 0 units |
| 문서 AI 점수 | 없음 | `ss17`, 검증 AUROC 0.965 |
| 규칙 수 | 315 | 438 |
| WOFF2 용량 | 992,896 B | 1,153,936 B |

KatFish 문서는 학생 에세이·시·논문 초록이라 AI 상투어가 드뭅니다. 그래서 밑줄이 걸린 문서 수는 사전이 얼마나 넓게 반응하는지를 보여 줄 뿐, 탐지 정확도는 아닙니다. 기존 포팅은 AI 글에 더 많이 밑줄을 긋지만 사람 글에도 3배 많이 긋습니다.

### 문서 점수: KatFish (ACL 2025)

KatFish 한국어 사람 글·LLM 글 2,094건을 그룹 단위로 나눴습니다(학습 1,680건, 검증 414건, 그룹 중복 0). 아래 수치는 글꼴에 들어간 정수 가중치로 검증셋에서 다시 계산한 값입니다.

| 장르 | 검증 문서 | AUROC | 정확도 | AI 탐지율 (TPR) | 사람 글 오탐률 (FPR) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 전체 | 414 | 0.965 | 91.8% | 91.8% | 8.2% |
| 논문 초록 | 75 | 0.948 | 84.0% | 81.8% | 10.0% |
| 에세이 | 149 | 0.990 | 96.6% | 96.4% | 2.6% |
| 시 | 190 | 0.946 | 91.1% | 92.1% | 13.2% |

판정 기준값은 같은 검증셋에서 골랐기 때문에 이 결과는 보정셋 성능이지, 손대지 않은 최종 테스트 성능이 아닙니다. 밑줄이나 점수는 글을 누가 썼는지 증명하지 않습니다.

## 로컬 빌드와 테스트

Python 3.13과 [requirements.txt](requirements.txt)의 패키지를 사용합니다. 브라우저 검증에는 Chromium이 필요합니다.

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium

# KatFish 데이터(abstract.jsonl, essay.jsonl, poetry.jsonl)를 data/katfish/에 두거나 KATFISH_DATASET로 지정
git clone https://github.com/Shinwoo-Park/katfishnet /tmp/katfishnet
export KATFISH_DATASET=/tmp/katfishnet/katfish_dataset

./scripts/run_pipeline.sh   # 학습 → 빌드 → HarfBuzz 테스트 → Chromium 검증
```

학습된 모델이 [data/scorer_model.json](data/scorer_model.json)에 저장되어 있어서, 글꼴만 다시 만들 때는 데이터 없이 `python3 src/build.py`만 실행하면 됩니다. 데모 페이지만 다시 만들려면 `python3 src/demo.py`를 실행합니다. 기존 포팅과 비교하려면 그 저장소를 옆에 클론하거나 `BASELINE_DIST`로 `dist` 경로를 지정한 뒤 `python3 tests/compare_baseline.py`를 실행합니다.

데모를 로컬에서 보려면:

```bash
python3 -m http.server 8000 --directory dist
# http://localhost:8000
```

| 경로 | 내용 |
| --- | --- |
| `src/` | 사전, 밑줄·커닝·점수 컴파일, 학습, 데모 템플릿 |
| `dist/` | `SlopSansKR-Regular.ttf`, `SlopSansKR-Regular.woff2`, 데모 `index.html`, OFL 고지 |
| `tests/` | HarfBuzz 테스트, Chromium 검증, 기존 포팅 비교 |
| `data/` | 학습된 정수 모델, 검증 지표, 비교 결과 |
| `.github/workflows/pages.yml` | `dist/`를 GitHub Pages로 배포 |

## 한계

- OpenType은 한 줄의 셰이핑 구간 안에서만 동작합니다. 줄바꿈, 글꼴 변경, 지원하지 않는 문자에서 끊긴 구문은 밑줄이 이어지지 않을 수 있습니다.
- 사전 기반이라 사전에 없는 표현은 잡지 못하고, 사람도 쓰는 상투어에는 밑줄이 그어질 수 있습니다.
- 문서 점수는 KatFish의 세 장르로 학습·검증했습니다. 블로그나 한영 혼합 업무 글에서는 참고 신호로만 보세요.
- Regular 한 가지 굵기만 제공합니다.

## 크레딧

- OpenType 컬러 폰트 아이디어를 연 [Geist Mono Highlight](https://x.com/shuding/status/2135014212271550877) (Vercel, Shu Ding [`@shuding`](https://x.com/shuding))와 이를 바탕으로 원작 [Slop Sans](https://github.com/context-dot-dev/slopsans) ([데모](https://slopsans.vercel.app/), Context.dev, Michael Ryaboy [`@michael_chomsky`](https://x.com/michael_chomsky))를 만든 작업에서 영감을 받았습니다. 이 저장소의 코드와 사전은 원작 코드를 옮기지 않고 새로 작성했습니다.
- 글자 모양: [Pretendard](https://github.com/orioncactus/pretendard) v1.3.9, © Kil Hyung-jin, SIL Open Font License 1.1. "Pretendard"는 예약 글꼴 이름이라 이 글꼴은 **Slop Sans KR**라는 이름을 씁니다.
- 문서 점수 학습·검증 데이터: KatFish, 한국어 사람 글·LLM 글 벤치마크 ([Shinwoo-Park/katfishnet](https://github.com/Shinwoo-Park/katfishnet), ACL 2025). 데이터는 이 저장소에 포함하지 않습니다.
- 비교 대상: [jiwonMe/slopsans-kr](https://github.com/jiwonMe/slopsans-kr).

## 라이선스

- 코드와 사전: [MIT](LICENSE)
- 글꼴 파일(`dist/SlopSansKR-Regular.ttf`, `dist/SlopSansKR-Regular.woff2`): Pretendard의 수정판이므로 [SIL Open Font License 1.1](dist/OFL.txt)
