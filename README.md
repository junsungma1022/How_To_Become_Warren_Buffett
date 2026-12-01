<div align="center">

# How To Become Warren Buffett

**생성형 AI가 호재 보도자료를 읽고 사고파는 미국 주식 자동매매 프로그램**

[![ci](https://github.com/junsungma1022/How_To_Become_Warren_Buffett/actions/workflows/ci.yml/badge.svg)](https://github.com/junsungma1022/How_To_Become_Warren_Buffett/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![KNIME](https://img.shields.io/badge/KNIME-5.12-FDD800?logo=knime&logoColor=black)
![mode](https://img.shields.io/badge/mode-paper%20%241000-2E7D32)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

[**📑 발표 자료 (PDF)**](docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf) ·
[설계](docs/ARCHITECTURE.md) ·
[결정 기록](docs/DECISIONS.md) ·
[KNIME 워크플로우](knime/README.md) ·
[보안](docs/SECURITY.md)

<a href="docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf">
  <img src="docs/images/slide-flow.jpg" alt="기사 한 건이 매매가 되기까지 여덟 단계 — 발표 자료 3쪽" width="860">
</a>

<sub>이미지를 누르면 발표 자료 전체(13쪽 PDF)가 열린다</sub>

</div>

> [!WARNING]
> 투자 권유가 아니다. 이 프로젝트는 **가상 계좌(paper $1,000)** 로만 돌렸고, 목적은 수익이 아니라 시스템 구현과 검증이다.
> 소형주 뉴스 매매는 손실 가능성이 크다.

강원대학교 AI융합학과 「오픈소스프로그래밍」 기말 프로젝트 (2026-2 · 개인).

## 목차

- [한눈에 보기](#한눈에-보기)
- [발표 자료](#발표-자료)
- [어떻게 동작하나](#어떻게-동작하나)
- [생성형 AI 두 단계](#생성형-ai-두-단계)
- [매매 규칙](#매매-규칙)
- [KNIME 으로 정한 숫자](#knime-으로-정한-숫자)
- [실측 결과 (11/27 ~ 12/1)](#실측-결과-1127--121)
- [빠른 시작](#빠른-시작)
- [폴더 구조](#폴더-구조)
- [개발 과정](#개발-과정)
- [보안](#보안)
- [데이터 출처와 한계](#데이터-출처와-한계)

## 한눈에 보기

- **문제**: 소형주는 보도자료 한 건에 몇 분 만에 수십 % 가 움직인다. 사람이 읽고 판단하면 이미 늦다.
- **아이디어**: 생성형 AI 가 본문을 읽고 BUY / PASS 를 정한다. 싼 모델(Jev)이 먼저 거르고, 좋은 모델(Claude)은 남은 것만 본다. 사는 경우 한국어 매수 근거 리포트를 남긴다.
- **차별점**: AI 가 사라고 해도 **가격이 따라와야** 산다 (발행 5분 안 +5% ~ +7%). 매수 상한과 매도 숫자는 과거 데이터를 **KNIME** 으로 분석해 정했다.
- **결과**: 맥 한 대에서 24시간 무인으로 돈다. 11/27 ~ 12/1 실측에서 기사 1,964건을 처리했고 매수는 0건 — 규칙이 "안 오르는 종목"과 "이미 너무 오른 종목"을 둘 다 걸렀다 ([실측 결과](#실측-결과-1127--121)).

## 발표 자료

| AI 판단 채점 (KNIME) | 매도 숫자 비교 (KNIME) | 실측 깔때기 |
|:---:|:---:|:---:|
| [<img src="docs/images/slide-knime-a.jpg" alt="KNIME 워크플로우 A — AI 의 BUY 는 실제로 더 많이 이겼나" width="280">](docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf) | [<img src="docs/images/slide-knime-sell.jpg" alt="매도 숫자 36개 조합을 학습 · 확인 기간으로 비교" width="280">](docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf) | [<img src="docs/images/slide-funnel.jpg" alt="기사 1,964건 → 매수 0건" width="280">](docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf) |

👉 [**발표 자료 전체 보기 (PDF · 13쪽)**](docs/How_To_Become_Warren_Buffett%20%E2%80%94%20%EA%B8%B0%EB%A7%90%20%EB%B0%9C%ED%91%9C.pdf) — 아이디어 · 전체 흐름 · AI 역할 · 매매 규칙 · 프로토타입 · Git · KNIME 3쪽 · 실측 결과

## 어떻게 동작하나

```mermaid
flowchart LR
    N["📰 RTPR<br/>실시간 보도자료"] --> U["🔎 종목 확인<br/>미국 보통주만"]
    U --> J["🧮 Jev<br/>5단계 분류"]
    J -- "작은 · 큰 호재" --> C["🧠 Claude Sonnet 5.5<br/>등급 · 제외 조건"]
    C -- "코드가 BUY 판정" --> W["⏱️ 발행 5분 안<br/>+5% ~ +7%?"]
    W -- 예 --> T["💸 3칸 중 1칸 매수<br/>→ 사다리 매도"]
    T --> D["🔔 Discord 5채널<br/>· 10:00 일일 보고서"]
    K["📊 KNIME<br/>과거 데이터 분석"] -. "매수 상한 +7% (D-22)<br/>매도 숫자 (D-23)" .-> W
```

| 단계 | 하는 일 | 코드 |
|---|---|---|
| 1. 뉴스 | RTPR WebSocket 으로 보도자료 알림과 본문을 받는다 | [`news/rtpr.py`](src/hbwb/news/) |
| 2. 종목 확인 | NASDAQ · NYSE · AMEX 보통주만 (ETF · 워런트 제외 · 시가총액 제한 없음) | [`universe.py`](src/hbwb/universe.py) |
| 3. Jev | 30분 안 주가 방향을 5단계로 분류 → 작은 · 큰 호재만 통과 | [`ai/jev.py`](src/hbwb/ai/) |
| 4. Claude | 사실 정리 → 제외 조건 3개 → 영향 등급 1 ~ 5 · BUY 면 한국어 리포트 | [`ai/claude.py`](src/hbwb/ai/) |
| 5. 가격 신호 | 발행 전 가격 대비 5분 안에 +5% ~ +7% 일 때만 | [`strategy/rules.py`](src/hbwb/strategy/) |
| 6. 매수 | 자금 3칸 중 1칸 · 지정가 = 신호 가격 +0.7% | [`engine/runner.py`](src/hbwb/engine/) |
| 7. 매도 | 손절 · 사다리 익절 · 트레일링 · 시간 손절 | [`strategy/rules.py`](src/hbwb/strategy/) |
| 8. 알림 · 보고 | Discord 5채널 · 매일 10:00 KST 일일 보고서 · 로컬 대시보드 | [`report/`](src/hbwb/report/) · [`notify/`](src/hbwb/notify/) |

## 생성형 AI 두 단계

모든 기사를 비싼 모델에 보내면 비용이 감당되지 않는다. 그래서 아주 싼 모델로 먼저 거르고, 남은 것만 좋은 모델에 보낸다. 실측 1,964건을 처리하는 데 AI 비용은 $1.77 이었다.

| | Jev · 1차 거르기 | Claude Sonnet 5.5 · 최종 판단 |
|---|---|---|
| 모델 | `typesafe/jev-1.13` (OpenRouter · decide API) | `anthropic/claude-sonnet-5.5` (OpenRouter) |
| 하는 일 | 호재 · 악재 5단계 분류 → 작은 · 큰 호재만 통과 ("쓰레기만 거르는 최소 컷") | 사실 정리 → 제외 조건 3개 (희석 · 홍보성 · 발행 전 급등) → 영향 등급 1 ~ 5 → BUY 면 한국어 리포트 |
| 가격 | 입력 100만 토큰 $0.042 | 입력 $2 · 출력 $10 / 100만 토큰 |
| BUY 판정 | — | **코드가 정한다**: 등급 4 이상 + 제외 조건 3개가 모두 false (D-24) |

- Claude 에게는 발행 **전** 가격까지만 준다. 발행 뒤 상승은 엔진이 가격으로 직접 본다.
- JSON 형식이 깨지면 사지 않는다 (fail-closed). 실측 Claude 판단 173건 중 형식 오류 0건.
- 프롬프트 원문: [`src/hbwb/ai/jev.py`](src/hbwb/ai/jev.py) · [`src/hbwb/ai/claude.py`](src/hbwb/ai/claude.py) — 매매 규칙 설명은 [`config/settings.yaml`](config/settings.yaml) 에서 자동으로 만들어 넣는다.

## 매매 규칙

모든 숫자는 [`config/settings.yaml`](config/settings.yaml) 에 있다. 바꿀 때마다 이유를 [`docs/DECISIONS.md`](docs/DECISIONS.md) 에 남긴다.

| 구분 | 규칙 |
|---|---|
| 자금 | 3칸 · 한 칸 = 자금의 1/3 · 3칸이 다 차면 사지 않는다 |
| 매수 | Claude BUY 뒤, 발행 5분 안에 발행 전 가격 대비 **+5% ~ +7%** → 지정가 +0.7% 로 한 번에 |
| 익절 | **+10 / +20 / +30%** 에서 30% 씩 · 나머지는 고점 대비 −5% 트레일링 |
| 손절 | −7% · 15분 뒤 +5% 미만이면 전량 · 애프터마켓 끝나기 5분 전 전량 |
| 안전장치 | 하루 실현손실 −10% 또는 3연패 → 그날 중단 · 자산 −40% → 정지 · 같은 종목은 하루 한 번 |

## KNIME 으로 정한 숫자

과거 보도자료 11,260건 (2026-05 ~ 10) 에 같은 AI · 같은 매수 신호 · 같은 매도 규칙을 적용한 데이터셋을 만들고, 수업(12 · 13주차)에서 배운 노드로 분석했다. 워크플로우는 [`knime/`](knime/) 에 있다.

| 질문 | 워크플로우 | 결과 | 바꾼 것 |
|---|---|---|---|
| AI 의 BUY 가 실제로 더 많이 이겼나? | CSV Reader → Row Filter → **Scorer** | 신호만으로 샀을 때 WIN 35.9% → Jev 호재의 Precision **37.4%** (+1.5%p) | Jev 혼자로는 약하다 → Claude 2단계 유지 |
| 이길 거래를 규칙으로 배울 수 있나? | Table Partitioner → **Decision Tree** → Scorer | Accuracy 61.7% < 전부 LOSS 로 찍기 68.4% · 맨 위 갈림은 세션 | 입력값으로는 못 맞힌다는 결과를 그대로 기록 |
| 얼마나 오른 뒤에 사면 안 되나? | **Scatter Plot** (진입 상승률 × 수익) | +7% 위에서 산 37건 중 1승 | 매수 상한 +10% → **+7%** (D-22) |
| 매도 숫자는 무엇이 나은가? | `sell_grid.py` 36개 조합 → **Scatter Plot** (학습 × 확인 기간) | 확인 기간 평균 −0.39% → **+0.38%** · 36개 중 25개가 두 기간 모두 기준보다 나음 | 5분 시간손절 끔 · 익절 +5/+10/+15 → **+10/+20/+30%** (D-23) |

> 매도 조합은 고르는 규칙(학습 기간 1등을 확인 기간으로 검증)을 결과를 보기 전에 정해 커밋했다. 다만 평균은 소수의 큰 승리에서 나오고, 중앙값은 여전히 마이너스다.

## 실측 결과 (11/27 ~ 12/1)

paper 가상 계좌 $1,000 · 맥 한 대에서 launchd 로 무인 가동 · 집계 11/27 18:11 ~ 12/1 00:31 KST.

```
받은 보도자료     1,964
종목 확인 통과    1,181
Jev 호재           237
Claude 판단        173   (형식 오류 0)
Claude BUY          18   (모두 프롬프트를 고친 D-24 뒤 · 그 전 34건은 BUY 0)
실제 매수            0
```

| Claude BUY 18건이 사지 않은 이유 | 건수 |
|---|---|
| 5분 안에 +5% 까지 안 오름 | 13 |
| 5분 안에 +7% 상한을 넘어 추격 안 함 (QNME 최대 +75.3% 등) | 3 |
| 지정가 미체결 | 1 |
| 빈 칸 없음 (3칸이 5분 대기 중) | 1 |

**다음에 고칠 점** (실측에서 찾음 · 아직 고치지 않음)
- 5분 동안 가격을 지켜보는 종목도 칸을 차지해서, 정각에 기사가 몰릴 때 Jev 를 통과한 기사 24건이 Claude 판단도 받지 못하고 버려졌다.
- OpenRouter 새 계정의 분당 20회 제한(429)으로 Claude 호출 12건이 실패했다.

## 빠른 시작

> 맥 기준 · Python 3.10 이상. 기본은 **paper 모드**(주문을 보내지 않는다).

```bash
git clone https://github.com/junsungma1022/How_To_Become_Warren_Buffett.git
cd How_To_Become_Warren_Buffett
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

cp .env.example .env && chmod 600 .env          # 키는 편집기로 직접 입력 (아래 표)
brew install pre-commit gitleaks && pre-commit install

.venv/bin/python -m pytest -q                       # 시험 100개 (네트워크 안 씀)
.venv/bin/python scripts/check_setup.py --discord   # 키 · 토스 · AI · Discord 점검 (주문 없음)
.venv/bin/python scripts/run_live.py --mode paper   # 가상 계좌 $1000 로 한 번 돌리기 (Ctrl+C 로 끔)
```

<details>
<summary><b>필요한 키</b> (<code>.env</code> · 저장소에 올라가지 않는다)</summary>

| 이름 | 용도 |
|---|---|
| `HBWB_RTPR_KEY` | RTPR 실시간 보도자료 |
| `HBWB_OPENROUTER_KEY` | Jev · Claude (OpenRouter) |
| `HBWB_TOSS_CLIENT_ID` · `HBWB_TOSS_CLIENT_SECRET` | 토스증권 Open API (시세 · 종목정보) |
| `HBWB_DISCORD_WEBHOOK_ENTRIES` · `_EXITS` · `_WARNINGS` · `_CRITICAL` · `_DAILY_SUMMARY` | Discord 알림 5채널 |

토스 Open API 는 허용 IP 에 이 맥의 공인 IP 를 등록해야 한다 (IP 가 바뀌면 403).

</details>

<details>
<summary><b>한 줄 명령 · 대시보드 · 24/7 무인 운영</b></summary>

```bash
echo "alias hbwb='bash $HOME/Projects/How_To_Become_Warren_Buffett/scripts/hbwb.sh'" >> ~/.zshrc && source ~/.zshrc   # 한 번만
hbwb start | stop | restart | status   # 엔진 (paper · 24/7)
hbwb dash                              # 대시보드 http://127.0.0.1:8765 (가상 계좌 · 오늘 깔때기 · 보유 · 기사 · 거래 · AI 비용)
hbwb watch                             # 터미널에서 실시간 한 줄씩
hbwb report | history | check | errors
```

```bash
bash scripts/install_launchd.sh --engine paper    # 엔진 상시 실행 + 10:00 보고서 + 10분 감시 + 잠자기 방지
bash scripts/install_launchd.sh --status          # 상태 · 마지막 종료 코드 · heartbeat
bash scripts/install_launchd.sh --stop-engine     # 엔진만 내림
```

- 엔진이 오류로 죽으면 60초 뒤 자동으로 다시 켜지고, 재시작해도 그날 손실 한도 · 연패 · 산 종목 기록이 이어진다
- 매일 10:00 KST: 일일 보고서를 보내고 하루 손실 · 연패 카운터를 리셋한다
- 대시보드는 이 맥에서만 열리고(127.0.0.1) 파일을 읽기만 한다
- 노트북은 뚜껑을 열고 전원에 연결해 둔다

실거래 경로도 있지만 꺼져 있다: `settings.yaml` 의 `mode.live_enabled: true` 와 `--mode live` 가 **둘 다** 있어야 주문한다.

</details>

<details>
<summary><b>KNIME 데이터셋 다시 만들기 · 분석 스크립트</b></summary>

```bash
.venv/bin/python scripts/build_dataset.py --stage prices   # 토스 1분봉 · 일봉 · 종목정보
.venv/bin/python scripts/build_dataset.py --estimate       # AI 비용 추정
.venv/bin/python scripts/build_dataset.py --stage jev
.venv/bin/python scripts/build_dataset.py --stage claude --claude-max 50
.venv/bin/python scripts/build_dataset.py --stage build    # → data/knime/news_dataset.csv

.venv/bin/python scripts/sell_grid.py      # 매도 조합 36개 비교 → data/knime/sell_grid.csv (API 호출 없음)
.venv/bin/python scripts/replay_live.py    # 실시간 기사를 1분봉으로 "샀다면?" 재생 → data/knime/live_replay.csv
.venv/bin/python scripts/prompt_check.py   # 프롬프트를 바꾼 뒤 과거 기사 20건을 다시 판단 (실제 API · 약 $0.2)
```

노드 구성과 설정은 [`knime/README.md`](knime/README.md).

</details>

## 폴더 구조

```
config/settings.yaml        매매 설정 (비밀값 아님)
src/hbwb/
  news/                     RTPR WebSocket 알림 · 기사 본문
  universe.py               종목 범위 (거래소 · 보통주 · 시가총액 기록)
  ai/jev.py · claude.py     1단계 · 2단계 AI (OpenRouter)
  broker/                   토스 Open API
  strategy/rules.py         3칸 · 매수 신호 · 사다리 매도 (순수 함수 · 실시간과 시뮬레이션이 같이 씀)
  strategy/backtest.py      1분봉 시뮬레이션 (KNIME 정답 라벨)
  engine/runner.py          전체 흐름 · 보유 관리 · paper 계좌
  report/ · notify/         일일 보고서 · Discord
  ledger.py · eventlog.py   기사 · 거래 기록 (CSV) · 이벤트 로그 (JSONL)
scripts/                    run_live · hbwb.sh · dashboard · watchdog · install_launchd · build_dataset · sell_grid · replay_live · prompt_check
knime/KNIME_project/        워크플로우 A · B (Scorer · Decision Tree · Scatter Plot)
knime/HBWB_sell_grid/       매도 숫자 비교 (Scatter Plot · Row Filter)
tests/                      pytest 100개 (네트워크 차단 · 키 유출 검사 포함)
docs/                       발표 자료 · 설계 · 결정 기록 · 보안 · 인수인계
```

## 개발 과정

- **브랜치 → 시험 → main 병합**: 기능마다 `feature/*` 브랜치를 만들고 `--no-ff` 로 병합했다 (12/1 기준 커밋 49 · 병합 20 · 브랜치 20).
- **결정 기록**: 설계 · 숫자를 바꿀 때마다 이유를 [`docs/DECISIONS.md`](docs/DECISIONS.md) 에 남겼다 (D-1 ~ D-24). 예: D-22 매수 상한 +7% · D-23 매도 숫자 · D-24 BUY 판정을 코드로.
- **CI**: push 마다 GitHub Actions 가 Python 3.10 · 3.14 에서 pytest 를 돌리고, gitleaks 로 전체 이력의 키 유출을 검사한다 ([`ci.yml`](.github/workflows/ci.yml)).
- **시험이 실제 API 를 부르지 않는다**: [`tests/conftest.py`](tests/conftest.py) 가 네트워크를 막는다.

## 보안

API 키는 `.env` 에만 있고 저장소에는 들어가지 않는다. `.gitignore` · pre-commit(gitleaks) · 시험 · GitHub Actions 이력 검사 · 로그 마스킹의 다섯 겹으로 막는다. 토스 계좌번호는 어디에도 저장하지 않는다. 자세한 내용은 [`docs/SECURITY.md`](docs/SECURITY.md).

## 데이터 출처와 한계

- **뉴스**: RTPR — 원문 · 과거 자료는 약관상 저장소에 포함하지 않는다 (`data/` 는 `.gitignore`).
- **시세 · 종목정보**: 토스증권 Open API — 미국 시세는 일부 거래소 기준이고 NBBO 가 아니다.
- 과거 데이터셋의 시가총액은 현재 발행주식수로 근사한다 (그 사이 분할 · 증자가 있으면 오차).
- 1분봉 시뮬레이션은 한 봉 안에서 손절이 먼저 닿았다고 보는 보수적 가정을 쓴다.
- 실측 기간이 짧고(11/27 ~ 12/1 · 중간에 엔진 멈춤 · 주말) 매수가 0건이라, 실제 매매 성과는 아직 검증하지 못했다.
- 결정트리는 기준선(전부 LOSS)보다 못했다 — 지금 입력값으로는 이길 거래를 미리 맞히기 어렵다.

## 라이선스

[MIT](LICENSE) © 2026 junsungma1022
