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

1. 용도와 강도를 정하고 챗봇이 덧붙인 말을 뗍니다.
2. 일반 글은 바꿀 구절만 목록으로 만듭니다. 500자 이하면 주 에이전트가, 더 길면 편집 에이전트가 맡습니다.
3. AI 티가 심한 글을 보통이나 강하게로 요청하면 2번 대신 주 에이전트가 초안을 씁니다. 새 편집 에이전트에게 초안과 용도별 주의사항만 주고 한 번 더 다듬게 합니다. 스크립트가 원문과 대조해 문장이나 문장 묶음별로 수정 목록을 만듭니다.
4. 목록을 원문에 적용하고 숫자, 문단과 목록, 쉼표, 바뀐 비율을 대조합니다. 별도 점검 에이전트는 수정 이유를 보지 않고 원문과 결과에서 빠지거나 새로 생긴 내용을 찾습니다.
5. 뜻이 달라진 부분만 바로잡거나 되돌린 뒤 다시 대조합니다. "3번은 원래대로"라고 하면 해당 수정만 뺍니다.

| 파일 | 하는 일 |
| --- | --- |
| `plugin.json`, `.agents/plugins/marketplace.json` | Codex 플러그인 정보와 설치 목록 |
| `.claude-plugin/` | Claude Code 플러그인 정보와 설치 목록 |
| `skills/unslop-ko/SKILL.md` | 용도 메뉴, 전체 절차, 스킬 수정 |
| `skills/unslop-ko/profiles/` | 용도 규칙 |
| `skills/unslop-ko/prompts/` | 공통, 편집, 새로 쓰기, 점검 프롬프트 |
| `agents/` | 편집, 점검 에이전트 |
| `scripts/unslop_config.py` | 메뉴, 규칙 읽기, 고치기, 되돌리기 |
| `scripts/unslop_diff.py` | 두 번 다듬은 글에서 수정 목록 만들기 |
| `scripts/unslop_apply.py` | 수정 목록 적용과 되돌리기 |
| `scripts/unslop_check.py` | 기호 세기와 원문 대조 |

Claude Code에서는 플러그인에 등록된 에이전트를 호출합니다. Codex에서는 새 하위 에이전트가 같은 역할 파일을 읽습니다. 대화를 분리할 수 없으면 한 대화 안에서 편집과 점검을 차례로 진행하고 결과에 표시합니다.

### 수정량 제한

`unslop_check.py`는 파이썬 `SequenceMatcher`로 두 글을 문자 단위로 비교합니다. 일치율을 1에서 뺀 값을 변경 비율로 봅니다. 한도를 넘으면 덜 중요한 수정부터 되돌립니다.

| 강도 | 일반 글 | AI 티가 심한 글 |
| --- | ---: | ---: |
| 약하게 | 10% | 10% |
| 보통 | 25% | 50% |
| 강하게 | 50% | 60% |

강하게를 선택해도 두 번 다듬을 때는 문단과 목록의 수를 유지합니다. [판정 기준](evidence.md#티가-심한-글)은 용도별 규칙과 별도로 적용합니다.

## 스크립트만 쓰기

파이썬 3만 있으면 됩니다. 다음 명령은 모델이나 네트워크를 쓰지 않습니다. 초안은 미리 준비합니다.

```text
python3 scripts/unslop_check.py count 원문.txt
python3 scripts/unslop_diff.py 원문.txt 초안.txt 수정.json
python3 scripts/unslop_apply.py 원문.txt 수정.json 고친글.txt
python3 scripts/unslop_check.py compare 원문.txt 고친글.txt normal
```

`count`는 글자 수, 표현별 개수, 두 번 다듬을 후보인지(`dense`)를 표시합니다. `diff`는 문단 수가 같을 때만 목록을 만듭니다. 문단 주변 공백과 빈 줄은 원문대로 둡니다. `apply` 끝에 `--skip 2,5`를 붙이면 2번과 5번 수정을 뺍니다.

`compare`의 강도는 `light`, `normal`, `strong` 중 하나입니다. 숫자가 빠지거나 늘거나 순서가 달라지면 종료 코드 1을 냅니다. 변경 비율, 연결어미 뒤 쉼표, 문단과 목록 수 등에서 문제가 발견되면 2를 냅니다. 목록은 줄 머리 기호 등으로 추정합니다. 단위와 숫자의 연결, 문단 순서, 의미 변화는 사람이 다시 확인하세요.

## 테스트

```sh
python3 -B -m unittest discover -s tests
python3 -B tests/smoke_plugins.py
claude plugin validate .
```

첫 명령은 Python만 있으면 됩니다. 두 번째 명령은 Codex와 Claude Code CLI로 임시 사용자 폴더에 플러그인을 설치하고, 한쪽에서 고친 설정을 다른 쪽에서 읽고 복원하는지 확인합니다. 각 설치본에서 예시 글의 수정 목록을 만들고 적용한 뒤 대조합니다. 마지막 명령은 Claude 플러그인 구성을 검사합니다. 세 명령 모두 모델을 호출하지 않습니다. Codex CLI 0.177.4와 Claude Code 2.1.358에서 확인했습니다.

버전을 올릴 때는 `plugin.json`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`의 버전을 함께 바꿉니다.

## 버전 이력

- **0.3.0** Codex 설치를 지원합니다. Claude Code와 Codex가 같은 편집·점검 지침, 용도별 규칙, Python 스크립트를 사용합니다.
- **0.2.0** 용도 여섯 가지와 강도 세 단계를 추가했습니다. AI 티가 심한 글은 보통 이상에서 두 번 다듬고, 수정 목록에서 원하는 항목만 되돌릴 수 있습니다. 구 끝 마침표와 낫표를 점검하고, 정보가 모자란 곳은 따로 짚어 줍니다. 편집과 점검을 두 에이전트로 나누고 스킬 수정 메뉴에서 용도 규칙과 프롬프트를 바꿀 수 있게 했습니다.
- 0.1.1: 500자를 넘는 글은 기호 개수와 상관없이 에이전트 셋을 거칩니다. 0.1.0은 기호가 5개 이하면 긴 글도 주 에이전트가 직접 고쳤습니다. 스크립트가 굵은 머리 문장, 괄호, "라벨: 내용" 줄, "아니라", 따옴표 개수도 셉니다.
- 0.1.0: 첫 공개.
