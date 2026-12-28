# 개발과 테스트

## 로컬 설치

저장소 루트에서 실행합니다. 로컬 마켓플레이스는 이 폴더를 참조합니다.

```sh
codex plugin marketplace add "$PWD"
codex plugin add unslop-ko@unslop-ko
codex plugin list --marketplace unslop-ko
```

Claude Code에서 임시로 불러오려면 같은 위치에서 `claude --plugin-dir "$PWD"`를 실행합니다. 개인 설정을 건드리지 않고 설치만 확인하려면 아래의 [테스트](#테스트)를 실행하세요.

## 동작 방식

`용도 선택` → `원문 분석` → `수정 목록 생성` → `적용` → `대조와 점검`

### 수정 목록 만들기

챗봇이 덧붙인 말을 떼고 `count`로 글자 수와 표현을 셉니다. 아래에서 처음 맞는 경로를 택합니다.

| 조건 | 편집 담당 | 처리 방식 |
| --- | --- | --- |
| 어색한 곳만 요청 | 주 에이전트 | 구절과 이유만 알려 주고 종료 |
| `dense=true`이고 보통 이상 | 주 에이전트 → 새 편집 에이전트 | 두 번째 편집자는 초안과 용도별 주의사항만 봄. `diff`로 원문과 대조해 수정 목록 생성 |
| 500자 이하 | 주 에이전트 | 바꿀 구절만 목록으로 작성 |
| 500자 초과 | 편집 에이전트 | 바꿀 구절만 목록으로 작성 |

### 적용과 점검

1. `apply`로 수정 목록을 원문에 적용하고 `compare`로 숫자, 문단과 목록, 쉼표, 변경률을 대조합니다.
2. 별도 점검 에이전트가 수정 이유를 보지 않고 원문과 결과를 비교합니다. 빠지거나 새로 생긴 내용이 있으면 해당 수정만 바로잡거나 되돌린 뒤 다시 대조합니다.

Claude Code는 등록된 에이전트를 호출합니다. Codex는 새 하위 에이전트에 같은 역할 파일을 전달합니다. 대화를 분리할 수 없으면 한 대화에서 편집과 점검을 차례로 진행하고 결과에 표시합니다.

### 수정량 제한

`unslop_check.py`는 파이썬 `SequenceMatcher`로 두 글을 문자 단위로 비교합니다. 일치율을 1에서 뺀 값을 변경 비율로 봅니다. 한도를 넘으면 덜 중요한 수정부터 되돌립니다.

| 강도 | 일반 글 | AI 티가 심한 글 |
| --- | ---: | ---: |
| 약하게 | 10% | 10% |
| 보통 | 25% | 50% |
| 강하게 | 50% | 60% |

강하게를 선택해도 두 번 다듬을 때는 문단과 목록의 수를 유지합니다. [판정 기준](evidence.md#티가-심한-글)은 용도별 규칙과 별도로 적용합니다.

## 저장소 구조

```text
.
├── plugin.json                  Codex 플러그인 정보
├── .agents/plugins/             Codex 마켓플레이스
├── .claude-plugin/              Claude Code 플러그인과 마켓플레이스
├── skills/unslop-ko/
│   ├── SKILL.md                 요청 분류, 용도와 강도 선택
│   ├── references/              윤문 절차와 설정 변경 절차
│   ├── profiles/                용도별 규칙
│   └── prompts/                 공통, 편집, 새로 쓰기, 점검 지침
├── agents/                      편집자와 점검자
├── scripts/                     설정 관리, 수정 목록 생성과 적용, 대조
├── docs/                        비교 시험과 개발 문서
└── tests/                       단위 테스트와 설치 검증
```

[SKILL.md](../skills/unslop-ko/SKILL.md)는 처음에 불러올 내용만 담습니다. 상세 절차는 [윤문과 점검](../skills/unslop-ko/references/workflow.md) 또는 [스킬 수정](../skills/unslop-ko/references/settings.md)에 추가하세요. 개인 설정을 반영해야 하는 규칙은 `unslop_config.py show`로 읽습니다.

## 스크립트만 쓰기

파이썬 3만 있으면 됩니다. 다음 명령은 모델이나 네트워크를 쓰지 않습니다. 초안은 미리 준비합니다.

```text
python3 scripts/unslop_check.py count 원문.txt
python3 scripts/unslop_diff.py 원문.txt 초안.txt 수정.json
python3 scripts/unslop_apply.py 원문.txt 수정.json 고친글.txt
python3 scripts/unslop_check.py compare 원문.txt 고친글.txt normal
```

| 명령 | 결과 |
| --- | --- |
| `count` | 글자 수, 표현별 개수, 두 번 다듬을 후보인지(`dense`) 표시 |
| `diff` | 문단 수가 같을 때만 수정 목록 생성. 문단 주변 공백과 빈 줄은 원문 유지 |
| `apply` | 수정 목록 적용. 끝에 `--skip 2,5`를 붙이면 2번과 5번 제외 |
| `compare` | `light`, `normal`, `strong` 중 하나로 대조. 숫자나 순서가 다르면 종료 코드 1, 변경률·쉼표·문단·목록 기준을 벗어나면 2 |

목록은 줄 머리 기호 등으로 추정합니다. 단위와 숫자의 연결, 문단 순서, 의미 변화는 사람이 다시 확인하세요.

## 테스트

```sh
python3 -B -m unittest discover -s tests
python3 -B tests/smoke_plugins.py
claude plugin validate .
```

| 검사 | 확인하는 내용 |
| --- | --- |
| 단위 테스트 | 스크립트 동작, 버전 일치, 진입 문서 크기와 참조 경로 |
| 설치 시험 | 두 CLI로 임시 폴더에 설치한 지침과 원본 대조, 설정 공유·복원, 수정 목록 생성·적용·대조 |
| Claude 플러그인 검증 | 플러그인과 마켓플레이스 구성 |

세 명령 모두 모델을 호출하지 않습니다. 설치 시험에는 Codex CLI와 Claude Code가 필요합니다. 확인한 버전은 각각 `0.177.4`와 `2.1.358`입니다.

### Codex에서 직접 확인하기

로컬 설치 후 새 대화에서 아래 요청을 각각 실행합니다. 단위 테스트의 3 KiB 기준은 이 저장소에서 지침이 다시 길어지는 것을 막기 위해 정한 값입니다.

| 요청 | 확인할 내용 |
| --- | --- |
| `$unslop-ko:unslop-ko 이 메일 다듬어 줘. 내일 오후 2시에 뵙겠습니다.` | `references/workflow.md`를 읽고 숫자와 약속을 유지 |
| `$unslop-ko:unslop-ko 내가 바꾼 규칙을 보여 줘.` | `references/settings.md`를 읽고 용도 선택 없이 `status` 실행 |

두 요청 모두 지침이 잘렸다는 경고가 없는지 확인합니다.

## 버전 관리

버전을 올릴 때는 `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`의 버전을 함께 바꿉니다.

## 버전 이력

| 버전 | 변경 사항 |
| --- | --- |
| 0.3.1 | Codex에서 긴 지침이 잘리던 문제 수정. 윤문과 설정 변경 절차 분리, README와 개발 문서 정리 |
| 0.3.0 | Codex 지원. Claude Code와 편집·점검 지침, 용도별 규칙, Python 스크립트 공유 |
| 0.2.0 | 용도 6종, 강도 3단계, 두 번 다듬기, 편집과 점검 분리, 부분 복원, 규칙과 프롬프트 설정 추가 |
| 0.1.1 | 500자를 넘으면 기호 개수와 관계없이 에이전트 셋이 처리. 굵은 머리 문장, 괄호, 라벨, “아니라”, 따옴표 집계 추가 |
| 0.1.0 | 첫 공개 |
