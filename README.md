<p align="center">
  <img src="./assets/hero.jpg" alt="아파트 입구 차단기 옆에서 로봇이 체크 표시가 뜬 태블릿을 들고 방문차량을 맞이하는 모습" width="100%">
</p>

<h1 align="center">아파트스토리 방문차량 예약 스킬</h1>

<p align="center">
  AI 에이전트에게 <b>"내일 12가3456 방문차량 등록해줘"</b>라고 말하면<br>
  아파트스토리 웹사이트에 로그인해서 대신 예약합니다.
</p>

<p align="center">
  <a href="#빠른-시작">빠른 시작</a> ·
  <a href="#도구별-설치와-호출">도구별 설치</a> ·
  <a href="#이렇게-말하면-됩니다">사용 예시</a> ·
  <a href="#터미널에서-직접-쓰기">CLI</a> ·
  <a href="#문제가-생기면">문제 해결</a>
</p>

---

방문차량 예약을 **조회, 등록, 수정, 삭제**하고 자주 오는 차를 **즐겨찾기**로 관리합니다. Claude Code, Codex, Grok Build, OpenCode, Antigravity 등 `SKILL.md`를 읽는 에이전트에서 같은 폴더 하나로 동작합니다.

![휴대폰으로 말하면 로봇이 예약을 처리하고 차가 차단기를 통과하는 3단계 그림](./assets/flow.jpg)

1. **말합니다.** 평소 쓰는 에이전트에 차량번호와 날짜를 말합니다.
2. **에이전트가 확인합니다.** 스킬을 읽고, 보낼 내용을 미리 보여줍니다.
3. **예약됩니다.** 아파트스토리에 등록한 뒤 목록을 다시 조회해 확인합니다.

## 빠른 시작

**준비물:** Python 3.9 이상, 아파트스토리 웹사이트 아이디와 비밀번호, 우리 단지 주소(`https://단지코드.aptstory.com`, 모르면 [이렇게 찾습니다](#단지-주소-찾기)). 추가로 설치할 Python 패키지는 없습니다.

### 1. 스킬 설치

Node.js가 있다면 한 줄이면 됩니다. 설치할 에이전트를 고르는 화면이 나옵니다.

```bash
npx skills add mammonite/APTstory_auto-public-skill -g
```

Node.js가 없다면 [수동 설치](#수동-설치)를 보세요.

### 2. 로그인 정보 저장

macOS / Linux:

```bash
mkdir -p ~/.config/aptstory
curl -fsSL https://raw.githubusercontent.com/mammonite/APTstory_auto-public-skill/main/skills/aptstory-web-reservation/.env.example -o ~/.config/aptstory/.env
chmod 600 ~/.config/aptstory/.env
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.config\aptstory" | Out-Null
Invoke-WebRequest https://raw.githubusercontent.com/mammonite/APTstory_auto-public-skill/main/skills/aptstory-web-reservation/.env.example -OutFile "$HOME\.config\aptstory\.env"
notepad "$HOME\.config\aptstory\.env"
```

파일을 열어 세 줄을 채웁니다.

```dotenv
APTSTORY_BASE_URL=https://your-apartment.aptstory.com
APTSTORY_USERNAME=내아이디
APTSTORY_PASSWORD=내비밀번호
```

비밀번호는 이 파일에만 적고 **채팅창에는 붙여넣지 마세요.**

### 단지 주소 찾기

주소의 앞부분은 `gsa`, `cwby`처럼 단지마다 달라서 이름만 보고 짐작하기 어렵습니다. 스킬에 찾는 기능이 있습니다. 에이전트에게는 이렇게 말하세요.

```text
우리 아파트 단지 주소 찾아줘. 그랑시티자이야.
```

터미널에서는 이렇게 합니다. 로그인은 필요 없습니다.

```bash
cd ~/.agents/skills/aptstory-web-reservation   # 설치한 스킬 폴더 (Claude Code만 설치했다면 ~/.claude/skills/...)
python3 scripts/aptstory_web_cli.py find-site 그랑시티 --format text
```

도로명 주소와 관리사무소 번호가 함께 나옵니다. **우리 집이 맞는지 확인한 뒤** 그 주소를 저장하세요.

```bash
python3 scripts/aptstory_web_cli.py find-site grancityxi --save
```

이름 검색에서 안 나오면 함께 표시되는 검색 링크를 열거나, 다음 방법으로 확인하세요.

- **아파트스토리 앱이나 안내문:** 관리비 고지서, 승강기 게시물, 가입 안내문에 적힌 `…aptstory.com` 주소를 찾습니다.
- **브라우저 검색:** `단지이름 site:aptstory.com`으로 검색합니다.
- **[아파트스토리 오픈 안내 게시판](https://www.aptstory.kr/home/m_board.php?ps_db=board1):** 제목에서 단지를 찾으면 글 안에 링크가 있습니다.
- **관리사무소:** 가장 확실합니다.

찾은 주소는 `find-site 주소`로 확인할 수 있습니다. 안내된 자체 주소(`이름.com`)가 만료됐으면 `이름.aptstory.com`을 대신 확인해 알려줍니다. 일부 단지는 `aptstory.com`이 아닌 자체 주소를 씁니다. 이런 주소는 자동 저장하지 않으니, 관리사무소에 확인한 뒤 `.env`에 직접 적으세요.

### 3. 확인

에이전트를 새로 열고 말해 보세요.

```text
아파트스토리 방문차량 예약 목록 보여줘
```

조회만 하는 요청이라 예약은 바뀌지 않습니다. 목록이 나오면 준비가 끝난 것입니다.

## 도구별 설치와 호출

자연어로 말하면 대부분 알아서 스킬을 고릅니다. 확실하게 지정하고 싶을 때는 "직접 호출"을 쓰세요.

| 도구 | 설치 | 직접 호출 | 개인 스킬 폴더 |
|---|---|---|---|
| **Claude Code** | `npx skills add mammonite/APTstory_auto-public-skill -g -a claude-code` | `/aptstory-web-reservation` | `~/.claude/skills/` |
| **Codex** | `npx skills add mammonite/APTstory_auto-public-skill -g -a codex` | `$aptstory-web-reservation` | `~/.agents/skills/` |
| **Grok Build** | `npx skills add mammonite/APTstory_auto-public-skill -g -a grok` | `/aptstory-web-reservation` | `~/.grok/skills/` 또는 `~/.agents/skills/` |
| **OpenCode** (Big Pickle) | `npx skills add mammonite/APTstory_auto-public-skill -g -a opencode` | 자연어로 요청 | `~/.agents/skills/` |
| **Antigravity** | `npx skills add mammonite/APTstory_auto-public-skill -g -a antigravity` | 자연어로 요청 | `~/.gemini/config/skills/` |
| **Cursor** | `npx skills add mammonite/APTstory_auto-public-skill -g -a cursor` | 자연어로 요청 | `~/.agents/skills/` |
| **OpenClaw** | `npx skills add mammonite/APTstory_auto-public-skill -g -a openclaw` | 자연어로 요청 | `~/.openclaw/skills/` |
| **Hermes** | `npx skills add mammonite/APTstory_auto-public-skill -g -a hermes-agent` | 자연어로 요청 | `~/.hermes/skills/` |

<details>
<summary><b>Claude Code: 플러그인으로 설치하기</b></summary>

```text
/plugin marketplace add mammonite/APTstory_auto-public-skill
/plugin install aptstory@aptstory
```

이 방식으로 설치하면 직접 호출 이름이 `/aptstory:aptstory-web-reservation`이 됩니다. 위 표의 방법과 둘 중 하나만 쓰세요.
</details>

<details>
<summary><b>피클(Big Pickle): OpenCode에서 쓰기</b></summary>

Big Pickle은 OpenCode에서 고르는 모델입니다. 스킬은 OpenCode에 한 번만 설치하면 어떤 모델을 골라도 쓸 수 있습니다.

```bash
opencode -m opencode/big-pickle
```

> **개인정보 주의:** 무료 제공 기간의 Big Pickle은 입력 내용을 모델 개선에 사용할 수 있다고 안내합니다. 예약 목록에는 차량번호, 전화번호, 동·호수가 들어 있으니 신경 쓰인다면 다른 모델을 고르세요. 최신 조건은 [OpenCode Zen 문서](https://opencode.ai/docs/zen)에서 확인하세요.
</details>

<details>
<summary><b>그록봇(Grok Bot): 클라우드에서 도는 봇</b></summary>

Grok Bot은 내 컴퓨터가 아니라 클라우드에서 실행되므로 위 폴더 설치가 적용되지 않습니다. **아직 직접 시험해 보지 못한 방법**이니 조회부터 해보세요.

```text
https://github.com/mammonite/APTstory_auto-public-skill 의
skills/aptstory-web-reservation 폴더를 받아서 SKILL.md대로 쓰는 스킬로 저장해줘.
예약은 만들지 말고, 먼저 --dry-run으로 실행되는지만 확인해줘.
```

실제로 쓰려면 아파트 로그인 정보를 봇의 클라우드 환경에 저장해야 합니다. 그게 부담스럽다면 내 컴퓨터에서 도는 **Grok Build**를 권합니다.
</details>

### 수동 설치

저장소를 받아 `skills/aptstory-web-reservation` 폴더를 통째로 위 표의 "개인 스킬 폴더"에 복사합니다. 폴더 이름은 바꾸지 마세요.

```bash
git clone https://github.com/mammonite/APTstory_auto-public-skill.git
mkdir -p ~/.claude/skills
cp -R APTstory_auto-public-skill/skills/aptstory-web-reservation ~/.claude/skills/
```

### 업데이트와 예전 버전에서 옮기기

```bash
npx skills update -g
```

예전에 `APTstory_auto-public-skill/APTstory_auto-public-skill` 폴더를 연결해 두었다면 그 연결을 지우고 다시 설치하세요. 스킬 폴더가 `skills/aptstory-web-reservation`으로 바뀌었습니다. 스킬 이름과 환경 변수 이름은 그대로입니다.

## 이렇게 말하면 됩니다

| 하고 싶은 일 | 말하는 예 |
|---|---|
| 목록 보기 | "방문차량 예약 최근 5개 보여줘" |
| 차량으로 찾기 | "12가3456 예약돼 있어?" |
| 하루 등록 | "내일 12가3456 방문차량 등록해줘" |
| 며칠 등록 | "12가3456 3월 10일부터 12일까지 등록해줘. 메모는 부모님" |
| 날짜 변경 | "12가3456 예약을 모레로 바꿔줘" |
| 취소 | "예약번호 123456 취소해줘" |
| 즐겨찾기 | "12가3456을 '부모님'으로 즐겨찾기 해줘" |

차량번호나 날짜가 빠지면 에이전트가 되묻고, 등록·수정·삭제 전에는 보낼 내용을 보여주도록 스킬에 적어 두었습니다. 다만 이건 에이전트에게 주는 지침이므로, 자동 승인 모드로 쓸 때는 결과를 직접 한 번 확인하세요.

## 터미널에서 직접 쓰기

에이전트 없이도 됩니다. 스킬 폴더에서 실행하세요.

```bash
cd skills/aptstory-web-reservation

# 조회
python3 scripts/aptstory_web_cli.py list-visits --limit 5 --format text
python3 scripts/aptstory_web_cli.py list-visits --car-no 12가3456 --format text
python3 scripts/aptstory_web_cli.py get-visit 123456

# 등록: 먼저 --dry-run으로 확인하고, 맞으면 빼고 다시 실행
python3 scripts/aptstory_web_cli.py create-visit --car-no 12가3456 --start-date 내일 --end-date 내일 --dry-run
python3 scripts/aptstory_web_cli.py create-visit --car-no 12가3456 --start-date 내일 --end-date 내일

# 수정과 삭제
python3 scripts/aptstory_web_cli.py update-visit 123456 --car-no 12가3456 --start-date 모레 --end-date 모레 --memo "부모님"
python3 scripts/aptstory_web_cli.py delete-visit 123456

# 즐겨찾기
python3 scripts/aptstory_web_cli.py list-bookmarks --format text
python3 scripts/aptstory_web_cli.py create-bookmark --car-no 12가3456 --title "부모님"
python3 scripts/aptstory_web_cli.py update-bookmark 42 --car-no 12가3456 --title "부모님 차"
python3 scripts/aptstory_web_cli.py delete-bookmark 42

# 단지 주소 찾기 (로그인 불필요)
python3 scripts/aptstory_web_cli.py find-site 래미안장안2차 --format text

# 단지 주차 설정
python3 scripts/aptstory_web_cli.py settings
```

Windows에서는 `python3` 대신 `python` 또는 `py`를 쓰세요.

| 옵션 | 설명 |
|---|---|
| `--format text` | 사람이 읽기 쉬운 표로 출력합니다. 기본값은 `json`입니다. |
| `--dry-run` | 등록·수정·삭제할 내용을 보여주기만 합니다. 로그인도 하지 않습니다. |
| `--start-date`, `--end-date` | `2026-03-10`, `오늘`, `내일`, `모레`, `+3`. 항상 한국 시간 기준입니다. |
| `--allow-any-car-no` | 임시번호판 등 특이한 번호의 형식 검사를 건너뜁니다. |
| `--env-file 경로` | 다른 로그인 정보 파일을 씁니다. |

로그인 정보는 **환경 변수 → 현재 폴더의 `.env` → `~/.config/aptstory/.env`** 순서로 찾고, 먼저 찾은 값을 씁니다.

> **수정할 때 주의:** `update-visit`과 `update-bookmark`는 내용 전체를 새로 씁니다. 전화번호, 메모, 제목을 유지하려면 함께 적어야 합니다.

## 문제가 생기면

| 증상 | 해결 |
|---|---|
| 에이전트가 스킬을 모른다고 함 | 에이전트를 새로 시작하세요. 그래도 안 되면 폴더 안에 `SKILL.md`가 바로 보이는지 확인하세요. |
| `APTSTORY_BASE_URL 이 필요합니다` | [단지 주소를 찾아](#단지-주소-찾기) `~/.config/aptstory/.env`에 저장하세요. |
| `로그인 실패` | 브라우저에서 단지 주소로 접속해 같은 아이디로 로그인되는지 확인하세요. 반복 시도는 계정이 잠길 수 있으니 피하세요. |
| `차량번호 형식이 이상합니다` | 번호가 맞다면 `--allow-any-car-no`를 붙이세요. |
| `네트워크 오류` | 등록이나 수정 중이었다면 이미 반영됐을 수 있습니다. 다시 실행하기 전에 목록부터 확인하세요. |
| 클라우드 에이전트에서만 접속 실패 | 실행 환경의 네트워크 허용 목록에 단지 주소를 추가하세요. |
| 표 대신 JSON이 나옴 | 단지의 응답 형식이 다른 경우입니다. 개인정보를 지우고 Issue로 알려주세요. |

## 알아두세요

- 아파트스토리의 공식 제품이 아닙니다. 웹사이트가 바뀌면 동작하지 않을 수 있습니다.
- 단지마다 메뉴와 설정이 다를 수 있습니다. 처음에는 조회부터 해보세요.
- 동·호수는 로그인한 계정에서 자동으로 정해집니다.
- 에이전트를 쓰면 조회 결과가 그 에이전트의 AI 서비스로 전달됩니다. 원치 않으면 터미널에서 직접 실행하세요.

## 개발

```text
.claude-plugin/                     Claude Code 플러그인 정보
assets/                             README 이미지 (Google Antigravity로 생성)
skills/aptstory-web-reservation/
├── SKILL.md                        에이전트가 읽는 지침
├── .env.example                    로그인 정보 양식
├── agents/openai.yaml              Codex 표시 정보
├── references/api-notes.md         확인된 API와 주의사항
└── scripts/                        CLI와 테스트
```

```bash
python3 skills/aptstory-web-reservation/scripts/test_aptstory_web_cli.py
```

테스트는 네트워크 없이 돌아가며 실제 사이트 동작을 보장하지는 않습니다. API 정보는 [api-notes.md](./skills/aptstory-web-reservation/references/api-notes.md)에 있습니다.

[MIT License](./LICENSE) · 아파트너용은 이미 있는데 아파트스토리용은 없어서 만들었습니다. 문의는 [Issues](https://github.com/mammonite/APTstory_auto-public-skill/issues)로 남겨주세요.
