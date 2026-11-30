"""2단계: Claude (settings 의 claude.model · 지금 Sonnet 5.5 · D-19) 가 메인 판단을 하고, 매수할 때는 한국어 '매수 근거 리포트'를 쓴다 (생성형 AI 의 역할).

응답은 JSON 하나. 형식이 깨지면 매수하지 않는다 (fail-closed · 이유는 기록).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

from .openrouter import OpenRouter, Usage

SYSTEM = """You grade one press release for an automated news-trading experiment on {UNIVERSE}
(including pre-market and after-hours). You see the press release and the price change BEFORE publication only;
you do not see what the price did after publication.

{RULES}
So the news that matters is news strong enough to keep the price rising for minutes, not just a brief spike.

Work in this order, and report it in the same order:
1. Facts: up to 4 key facts, quoting numbers exactly as written (amounts, named counterparties, regulatory
   decisions, durations).
2. Flags, each true or false:
   - dilution_in_release: the same release contains an offering, warrants, convertible notes, an ATM or other
     financing terms that offset the news.
   - promotional_or_reiteration: promotional fluff, a reiteration of old news, conference/webinar participation,
     or a law-firm solicitation.
   - risen_before_publication: the stock already rose sharply BEFORE publication (see "Change before
     publication"), so the news looks leaked or priced in.
3. impact_grade 1-5, judging the magnitude relative to the company's market cap. New, concrete, company-specific
   facts (numbers, named counterparties, regulatory decisions) grade higher; routine or procedural items grade 3.
   Grade honestly: do not inflate or deflate the grade.

You do not decide the trade. The engine buys only when impact_grade is {MIN_GRADE} or higher and every flag is false.

Respond with ONE JSON object and nothing else, keys in this order:
{
  "key_facts": [up to 4 short strings],
  "flags": {"dilution_in_release": true or false, "promotional_or_reiteration": true or false, "risen_before_publication": true or false},
  "catalyst_type": short English label (e.g. "FDA approval", "large contract", "offering"),
  "impact_grade": integer 1-5 (1 big negative, 2 small negative, 3 neutral, 4 small positive, 5 big positive),
  "confidence": number 0-1,
  "risks": [up to 3 short strings],
  "report_ko": "등급이 {MIN_GRADE} 이상이고 flags 가 모두 false 일 때만 한국어 매수 근거 리포트 4~8줄 (무슨 기사인지, 왜 사는지, 핵심 숫자, 위험 요인) · 아니면 비워 둔다"
}"""

FLAGS = ("dilution_in_release", "promotional_or_reiteration", "risen_before_publication")

REPORT_LINE = ',\n  "report_ko": "등급이 {MIN_GRADE} 이상이고 flags 가 모두 false 일 때만 한국어 매수 근거 리포트 4~8줄 (무슨 기사인지, 왜 사는지, 핵심 숫자, 위험 요인) · 아니면 비워 둔다"'
assert REPORT_LINE in SYSTEM
SYSTEM_BRIEF = SYSTEM.replace(REPORT_LINE, "")      # 데이터셋용: 리포트 없이 판단만


def rules_text(cfg: dict) -> str:
    """엔진의 실제 매수 · 매도 규칙을 settings.yaml 숫자로 설명한다 (규칙이 바뀌어도 프롬프트가 따라간다 · D-18)."""
    e, x = cfg["entry"], cfg["exit"]
    cap = e.get("trigger_max_rise_pct")
    band = (f"+{e['trigger_rise_pct']:g}% to +{float(cap):g}% above the last pre-news price (no chase above +{float(cap):g}%)"
            if cap is not None else f"at least +{e['trigger_rise_pct']:g}% above the last pre-news price")
    tps = ", ".join(f"+{lvl:g}%" for lvl, _ in sorted(x["take_profits"]))
    part = round(100 * x["take_profits"][0][1])
    times = " or ".join(f"below +{p:g}% after {m:g} minutes" for m, p in sorted(x["time_stops"], key=lambda t: t[0]))
    top = max(lvl for lvl, _ in x["take_profits"])
    return ("How the engine trades after a BUY decision (so you judge the right horizon):\n"
            f"- It buys only if, within {e['trigger_window_min']:g} minutes of publication, the price trades {band}.\n"
            f"  One position uses 1/{cfg['capital']['slots']} of the capital.\n"
            f"- Exits: stop-loss {x['stop_loss_pct']:g}%; sell {part}% each at {tps}; after +{top:g}% a trailing stop "
            f"{x['trail_pct']:g}% below the peak;\n"
            f"  sell all if still {times}; close before the session ends.")


def universe_text(cfg: dict) -> str:
    u = cfg["universe"]
    lo, hi = u.get("min_market_cap_usd"), u.get("max_market_cap_usd")
    if lo is None and hi is None:
        return "US-listed common stocks of any size"
    m = lambda v: f"${v / 1e6:,.0f}M"  # noqa: E731
    rng = f"{m(lo)}–{m(hi)}" if lo is not None and hi is not None else (f"at least {m(lo)}" if lo is not None else f"up to {m(hi)}")
    return f"US-listed common stocks (market cap {rng})"


def system_prompt(cfg: dict, with_report: bool = True) -> str:
    return ((SYSTEM if with_report else SYSTEM_BRIEF).replace("{RULES}", rules_text(cfg))
            .replace("{UNIVERSE}", universe_text(cfg)).replace("{MIN_GRADE}", str(int(cfg["claude"]["buy_min_grade"]))))


@dataclass
class ClaudeResult:
    decision: str                   # BUY | PASS
    impact_grade: int | None
    confidence: float | None
    catalyst_type: str = ""
    key_facts: list = field(default_factory=list)
    risks: list = field(default_factory=list)
    report_ko: str = ""
    usage: Usage = field(default_factory=Usage)
    parse_error: str | None = None
    raw: str = ""
    flags: dict = field(default_factory=dict)     # D-24: 제외 조건 (LLM 이 true/false 로 표시 · 판정은 코드)

    @property
    def buy(self) -> bool:
        return self.decision == "BUY" and self.parse_error is None


CTX_LABELS = (("market_cap_usd", "Market cap (USD)"), ("session", "Session"),
              ("minutes_since_publish", "Minutes since publication"), ("prev_close", "Previous close"),
              ("pre_news_price", "Last price before publication"),
              ("change_before_pub_pct", "Change before publication (% vs previous close)"))
# D-24: 발행 뒤 가격(지금 가격 · 발행 뒤 움직임)은 Claude 에 주지 않는다 — 등급 판단을 끌어당긴다 · 매수 신호는 엔진이 본다


def user_message(ticker: str, title: str, body: str, ctx: dict, body_max: int) -> str:
    """가격 맥락: 발행 전 가격 · 발행 전 등락만 준다 (D-21 → D-24: 발행 뒤 움직임은 빼고 기록만)."""
    lines = [f"Ticker: {ticker}", f"Headline: {title}"]
    for k, label in CTX_LABELS:
        if ctx.get(k) is not None:
            lines.append(f"{label}: {ctx[k]}")
    lines += ["", "Press release:", (body or "")[:body_max]]
    return "\n".join(lines)


def price_context(prev_close: float | None, pre_news: float | None, last: float | None) -> dict:
    """발행 전 가격(기준가) · 지금 가격 → Claude 에 줄 등락률 두 개."""
    pct = lambda a, b: round(100 * (a / b - 1), 2) if a and b else None  # noqa: E731
    return {"prev_close": prev_close, "pre_news_price": pre_news, "last_price": last,
            "change_before_pub_pct": pct(pre_news, prev_close), "move_since_pub_pct": pct(last, pre_news)}


_OBJ = re.compile(r"\{.*\}", re.S)


def parse_reply(text: str, usage: Usage, min_grade: int = 4) -> ClaudeResult:
    """D-24: Claude 는 등급 · 제외 조건(flags)만 낸다 → BUY/PASS 는 여기서 코드로 정한다 (재현 가능 · 기준을 바꿔도 재호출 불필요).
    flags 가 빠지거나 true/false 가 아니면 매수하지 않는다 (fail-closed · 이유 기록)."""
    m = _OBJ.search(text or "")
    if not m:
        return ClaudeResult("PASS", None, None, usage=usage, parse_error="no_json", raw=(text or "")[:500])
    try:
        d = json.loads(m.group(0))
    except ValueError as e:
        return ClaudeResult("PASS", None, None, usage=usage, parse_error=f"bad_json: {e}"[:120], raw=text[:500])
    try:
        grade = int(d["impact_grade"]) if d.get("impact_grade") is not None else None
        if grade is not None and not 1 <= grade <= 5:
            raise ValueError(grade)
        conf = float(d["confidence"]) if d.get("confidence") is not None else None
    except (TypeError, ValueError) as e:
        return ClaudeResult("PASS", None, None, usage=usage, parse_error=f"bad_field: {e}"[:120], raw=text[:500])
    fl = d.get("flags")
    if not isinstance(fl, dict) or any(not isinstance(fl.get(k), bool) for k in FLAGS):
        return ClaudeResult("PASS", grade, conf, usage=usage, parse_error="bad_flags", raw=text[:500])
    flags = {k: fl[k] for k in FLAGS}
    dec = "BUY" if grade is not None and grade >= min_grade and not any(flags.values()) else "PASS"
    return ClaudeResult(dec, grade, conf, str(d.get("catalyst_type") or "")[:80],
                        [str(x)[:200] for x in (d.get("key_facts") or [])][:4],
                        [str(x)[:200] for x in (d.get("risks") or [])][:3],
                        str(d.get("report_ko") or "")[:1500] if dec == "BUY" else "", usage, None, text[:2000], flags)


async def judge(client: OpenRouter, cfg: dict, ticker: str, title: str, body: str, ctx: dict,
                with_report: bool = True) -> ClaudeResult:
    c = cfg["claude"]
    msgs = [{"role": "system", "content": system_prompt(cfg, with_report)},
            {"role": "user", "content": user_message(ticker, title, body, ctx, cfg["news"]["body_max_chars"])}]
    text, usage = await client.chat(c["model"], msgs, max_tokens=c["max_tokens"] if with_report else 700,
                                    reasoning_effort=c.get("reasoning_effort"), timeout=c.get("timeout_s", 60))
    return parse_reply(text, usage, int(c["buy_min_grade"]))
