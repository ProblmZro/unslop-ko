# unslop-ko

**Claude Code와 Codex에서 쓰는 한국어 윤문 스킬**

[![Release](https://img.shields.io/github/v/release/ProblmZro/unslop-ko?label=release)](https://github.com/ProblmZro/unslop-ko/releases)
![Python 3](https://img.shields.io/badge/python-3-3776AB)
[![License MIT](https://img.shields.io/badge/license-MIT-2D8462)](LICENSE)

AI가 쓴 초안에서 상투적인 표현과 불필요한 반복을 줄입니다.

- **윤문**　메일, 자기소개서, 보고서 등 여섯 가지 용도에 맞춰 다듬습니다. 수정 강도는 세 단계로 고를 수 있습니다.
- **점검**　숫자와 문단 수를 원문과 대조하고 빠진 내용이나 새로 생긴 주장이 있는지 살핍니다.
- **되돌리기**　수정 목록에서 바꾼 이유를 확인하고 원하는 항목만 되돌릴 수 있습니다.

[설치](#설치) · [사용법](#사용법) · [용도별 규칙](#용도별-규칙) · [설정](#설정) · [비교 시험](#비교-시험) · [개발 문서](docs/development.md)

## 설치

두 환경 모두 **Python 3**가 필요합니다.

### Codex

터미널에서 실행한 뒤 새 대화에서 `$unslop-ko:unslop-ko`를 선택하세요.

```sh
codex plugin marketplace add ProblmZro/unslop-ko
codex plugin add unslop-ko@unslop-ko
```

### Claude Code

대화창에 한 줄씩 입력하세요. 설치 후 `/unslop-ko:unslop-ko`로 실행합니다.

```text
/plugin marketplace add ProblmZro/unslop-ko
/plugin install unslop-ko@unslop-ko
```

## 사용법

글을 붙여 넣고 용도를 말하면 바로 시작합니다. 용도를 생략하면 메뉴에서 번호로 고를 수 있습니다.

| 요청 예시 | 동작 |
| --- | --- |
| “이 메일 살짝만 다듬어 줘.” | 메일 규칙으로 문장부호와 어미를 손봅니다. |
| “이 보고서에서 어색한 곳만 짚어 줘.” | 원문을 그대로 두고 구절과 이유만 보여 줍니다. |
| “3번만 원래대로 돌려줘.” | 수정 목록에서 3번만 빼고 다시 적용합니다. |
| “매출은 2억에서 3억으로 늘었어.” | 근거가 빠진 문장에 알려 준 수치만 넣습니다. |

### 강도

| 선택 | 범위 |
| --- | --- |
| 약하게 | 문장부호와 어색한 어미 위주로 수정 |
| **보통** (기본값) | 문단과 목록 순서를 지키면서 표현을 다듬고 이웃한 문장을 합치거나 나눔 |
| 강하게 | 용도에 따라 문단을 합치거나 반복되는 문장까지 삭제 |

상투적인 표현이 여러 종류 겹치면 보통과 강하게에서 두 번 다듬습니다. 이때는 두 강도 모두 문단과 목록 수를 유지합니다. [판정 기준](docs/evidence.md#티가-심한-글) · [수정량 제한](docs/development.md#수정량-제한)

## 용도별 규칙

메뉴에서 `2 약하게`를 고르면 자기소개서를 가볍게 손봅니다. 용도 이름을 누르면 각 규칙을 볼 수 있습니다.

| 번호 | 용도 | 다듬는 부분 | 남겨 두는 부분 |
| :---: | --- | --- | --- |
| 1 | [메일과 메시지](skills/unslop-ko/profiles/message.md) | 거듭하는 사과, 길게 돌려 쓴 부탁 | 높임말, 부탁의 강도, 서명 |
| 2 | [자기소개서와 지원서](skills/unslop-ko/profiles/resume.md) | 문단마다 반복하는 다짐과 교훈 | 직접 한 일, 직무명, 수치 |
| 3 | [과제와 레포트](skills/unslop-ko/profiles/assignment.md) | 습관적으로 붙인 번호, 뻔한 결론 | 주장과 근거, 인용, 출처 |
| 4 | [보고서와 기획안](skills/unslop-ko/profiles/report.md) | 근거에 비해 과한 평가 | 표, 개조식 문장, 검토·확정 여부 |
| 5 | [블로그와 SNS](skills/unslop-ko/profiles/blog.md) | 글과 동떨어진 교훈이나 권유 | 사투리, 말줄임표, 글쓴이의 말버릇 |
| 6 | [홍보와 상세페이지](skills/unslop-ko/profiles/promo.md) | 빈말, 반복되는 구매 권유 | 브랜드명, 가격, 할인 조건 |

목록에 없는 글은 **직접 설명**을 고르세요. 독자와 말투를 알려 주면 이번 글에만 적용하거나 새 용도로 저장할 수 있습니다.

## 설정

메뉴에서 **스킬 수정**을 고르거나 대화창에서 바로 요청하세요.

- **규칙 변경**　“홍보문에서는 이모지를 그대로 둬.”
- **용도 추가**　“발표 대본을 새 용도로 추가해 줘.”
- **변경 내역**　“내가 바꾼 규칙을 보여 줘.”
- **복원**　“블로그 규칙을 기본값으로 돌려줘.”

### 설정 파일 위치와 업데이트

| 경로 | 쓰는 경우 |
| --- | --- |
| `~/.config/unslop-ko` | 같은 컴퓨터의 Claude Code와 Codex가 공유하는 기본 폴더 |
| `~/.claude/unslop-ko` | 기본 폴더가 없고 예전 설정이 남아 있을 때 |
| `UNSLOP_KO_HOME` | 직접 지정한 경로를 우선 사용. 앱마다 다르게 지정하면 설정도 따로 보관 |

직접 고친 규칙은 업데이트 후에도 남습니다. 기본값으로 복원하면 기존 파일은 백업합니다.

## 비교 시험

AI가 쓴 글 16편을 Codex로 다듬었습니다. 편집에 참여하지 않은 Codex 심사자 둘에게 어떤 방법을 썼는지 가리고 보여 줬습니다. 항목마다 총 32표입니다.

| 스킬 없이 한 요청 | 평가 항목 | unslop-ko | 일반 요청 | 동점 |
| --- | --- | ---: | ---: | ---: |
| “AI 티 안 나게 자연스럽게 고쳐 줘” | 자연스러움 | 1 | 30 | 1 |
| | 내용과 구조 보존 | 32 | 0 | 0 |
| 위 요청에 사실과 구성을 지키라는 조건 추가 | 자연스러움 | 18 | 14 | 0 |
| | 내용과 구조 보존 | 23 | 7 | 2 |

짧게 부탁한 쪽이 더 자연스럽다는 판정이 많았지만, 이때는 16편 중 15편에서 문단 수가 달라졌습니다. 표본이 작고 편집과 심사에 같은 모델을 썼다는 점도 감안해 주세요.

[시험 방법과 한계](docs/evidence.md#codex-비교-시험) · [개별 판정 CSV](docs/codex-comparison.csv) · [Claude로 진행한 이전 시험](docs/evidence.md#claude로-비교한-이전-방식)

## 사용 전 확인

- **작업 폴더를 공유하기 전에** 원문, 초안, 수정 목록, 고친 글이 남아 있는지 확인하세요.
- 숫자를 대조해도 대상이나 단위가 달라질 수 있습니다. 사실관계는 보내기 전에 직접 확인하세요.
- AI 탐지기 우회에는 사용할 수 없습니다.

## 개발

[로컬 설치](docs/development.md#로컬-설치) · [동작 방식](docs/development.md#동작-방식) · [테스트](docs/development.md#테스트) · [버전 이력](https://github.com/ProblmZro/unslop-ko/releases) · [MIT 라이선스](LICENSE)

### 참고한 프로젝트 (MIT)

- [humanizer-kr](https://github.com/hjongc/humanizer-kr) — 뜻이 달라지면 안 되는 항목
- [humanizer-ko](https://github.com/IsaacEryn/humanizer-ko) — 표현의 반복 횟수에 따른 편집 기준
- [im-not-ai](https://github.com/epoko77-ai/im-not-ai) — 편집과 점검의 분리, 코드로 원문 대조
