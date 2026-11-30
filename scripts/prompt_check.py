"""새 Claude 프롬프트(D-24) 점검 — 예전에 Claude 가 판단한 과거 기사 몇 건을 새 프롬프트로 다시 판단해 비교한다.

- 실제 OpenRouter 를 부른다 (기본 20건 · 약 $0.2). 결과는 화면에만 · 저장하지 않는다
- 볼 것: ① JSON 형식 오류 0건인지 (오류면 그 기사는 매수 안 함) ② BUY 비율이 예전과 비교해 어떤지 ③ flags 가 어떻게 나오는지
- 실행: .venv/bin/python scripts/prompt_check.py [--n 20]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

import build_dataset as bd  # noqa: E402
from hbwb.ai import claude as claude_mod  # noqa: E402
from hbwb.ai.openrouter import OpenRouter, OpenRouterError  # noqa: E402
from hbwb.config import load_dotenv_file, load_secrets, load_settings  # noqa: E402


async def main(args) -> int:
    load_dotenv_file()
    cfg, sec = load_settings(), load_secrets()
    base = ROOT / cfg["paths"]["data_dir"] / "backfill"
    stores = {k: bd.Store(base / f"{k}.jsonl") for k in ("info", "daily", "bars", "jev", "claude")}
    arts = [a for a in bd.load_articles(Path(args.bodies), args) if a["k"] in stores["claude"].d]
    old_buy = [a for a in arts if stores["claude"].d[a["k"]].get("decision") == "BUY"]
    pick = (old_buy + [a for a in arts if a not in old_buy])[: args.n]
    print(f"예전에 Claude 가 판단한 기사 {len(arts)}건 중 {len(pick)}건 (예전 BUY {len(old_buy)}건 먼저)", flush=True)
    ai = OpenRouter(sec.get("openrouter_key"))
    sem, rows = asyncio.Semaphore(2), []

    async def one(a):
        uc, _ = bd.universe_of(a, cfg, stores)
        old = stores["claude"].d[a["k"]]
        async with sem:
            try:
                cr = await claude_mod.judge(ai, cfg, a["ticker"], a["title"], a["text"], bd.price_ctx(a, uc, stores["bars"]))
                rows.append((a["ticker"], old, cr))
            except OpenRouterError as e:
                rows.append((a["ticker"], old, None))
                print("오류", e.status, str(e)[:100], flush=True)

    try:
        await asyncio.gather(*(one(a) for a in pick))
    finally:
        await ai.aclose()
    print(f"\n{'종목':8} {'예전':12} {'새 등급':>6}  {'flags (true 만)':40} 새 판단")
    for t, old, cr in rows:
        o = f"{old.get('decision')}/{old.get('grade')}"
        if cr is None:
            print(f"{t:8} {o:12} {'-':>6}  {'호출 실패':40}")
            continue
        fl = ",".join(k for k, v in cr.flags.items() if v) or "-"
        print(f"{t:8} {o:12} {str(cr.impact_grade):>6}  {fl:40} {cr.decision}{' · 형식오류 ' + cr.parse_error if cr.parse_error else ''}")
    ok = [cr for _, _, cr in rows if cr is not None]
    print(f"\n새 BUY {sum(c.buy for c in ok)}/{len(ok)} · 예전 BUY {sum(o.get('decision') == 'BUY' for _, o, _ in rows)}/{len(rows)}"
          f" · 형식 오류 {sum(c.parse_error is not None for c in ok)} · 호출 실패 {len(rows) - len(ok)}"
          f" · 비용 ${sum(c.usage.cost_usd or 0 for c in ok):.3f}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--bodies", default=str(bd.DEFAULT_BODIES))
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--limit", type=int)
    raise SystemExit(asyncio.run(main(ap.parse_args())))
