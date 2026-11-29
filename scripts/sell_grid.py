"""매도 숫자 그리드 — 과거 신호 거래를 매도 규칙 조합마다 다시 흉내 내서 KNIME 이 비교할 표를 만든다 (D-23).

사용자 2026-11-30 승인: "매도 숫자를 KNIME 으로 정하자" → 계산은 여기서, 비교 · 선택 그림은 KNIME 에서.
- 대상: `data/knime/news_dataset.csv` 에서 5분 안 +5% 신호가 난 거래 중 진입 상승률 ≤ 매수 상한(지금 +7%)
  = 실제 엔진이 샀을 거래. 1분봉은 `data/backfill/bars.jsonl` (이미 받아 둔 것 · API 호출 없음 · 비용 0)
- 시뮬레이션은 데이터셋과 똑같은 `strategy.backtest.simulate` · 같은 칸 금액 · 같은 수수료 · 같은 장 끝 시각
  → 기준 규칙(BASELINE_EXIT = 데이터셋을 만든 규칙)으로 다시 돌린 결과가 `sim_ret_pct` 와 같은지 먼저 확인한다 (다르면 멈춘다)
- 기간: 학습 = 발행일(미국 동부) 2026-08-31 까지 · 확인 = 2026-09-01 부터
- 고르는 규칙 (돌리기 전에 정함 · D-23): 학습 기간 평균 수익률이 가장 높은 조합 (같으면 승률) →
  그 조합의 확인 기간 평균 수익률이 기준 규칙의 확인 기간 평균 수익률보다 높을 때만 채택
- 결과 (2026-11-30 · 806건): 기준 SL7_TR5_T5on_TP5/10/15 학습 +0.214% · 확인 −0.393% → 채택 SL7_TR5_T5off_TP10/20/30 학습 +0.794% · 확인 +0.383%
- 출력: data/knime/sell_grid.csv (조합 하나 = 한 줄 · KNIME 입력) · 화면에 요약
"""

from __future__ import annotations

import argparse
import copy
import csv
import itertools
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from hbwb.clock import ET, ms_to, parse_iso_ms  # noqa: E402
from hbwb.config import load_settings  # noqa: E402
from hbwb.strategy.backtest import simulate  # noqa: E402

SPLIT_DAY = "2026-09-01"          # 이 날부터 확인 기간 (미국 동부 날짜)

# 비교 기준 = 데이터셋을 만들 때의 매도 규칙 (D-9 · 이전 프로그램). D-23 뒤 settings 는 바뀌었어도 기준은 이것
BASELINE_EXIT = {"stop_loss_pct": -7.0, "trail_pct": 5.0, "time_stops": [[15, 5.0], [5, 2.0]],
                 "take_profits": [[15.0, 0.3], [10.0, 0.3], [5.0, 0.3]]}

# 시험할 값 (사용자 2026-11-30 승인 · D-23)
STOPS = [-5.0, -7.0, -10.0]
TRAILS = [3.0, 5.0, 8.0]
TIME5 = {"on": [[15, 5.0], [5, 2.0]], "off": [[15, 5.0]]}
LADDERS = {"5/10/15": [[15.0, 0.3], [10.0, 0.3], [5.0, 0.3]], "10/20/30": [[30.0, 0.3], [20.0, 0.3], [10.0, 0.3]]}

COLS = ["combo", "baseline", "stop_loss_pct", "trail_pct", "time_stop_5m", "take_profit_ladder",
        "train_n", "train_win_rate_pct", "train_avg_ret_pct", "train_median_ret_pct", "train_worst_ret_pct",
        "test_n", "test_win_rate_pct", "test_avg_ret_pct", "test_median_ret_pct", "test_worst_ret_pct",
        "all_avg_ret_pct", "chosen"]


def session_end_ms(pub_ms: int) -> int:
    """데이터셋(build_dataset.after_close_ms)과 같은 값: 그날 ET 20:00."""
    t = ms_to(pub_ms, ET)
    return int(t.replace(hour=20, minute=0, second=0, microsecond=0).timestamp() * 1000)


def combos(base_exit: dict):
    for stop, trail, t5, lad in itertools.product(STOPS, TRAILS, TIME5, LADDERS):
        x = copy.deepcopy(base_exit)
        x.update(stop_loss_pct=stop, trail_pct=trail, time_stops=TIME5[t5], take_profits=LADDERS[lad])
        name = f"SL{abs(stop):g}_TR{trail:g}_T5{t5}_TP{lad}"
        yield name, {"stop": stop, "trail": trail, "t5": t5, "lad": lad}, x


def matches(p: dict, base_exit: dict) -> bool:
    return (p["stop"] == base_exit["stop_loss_pct"] and p["trail"] == base_exit["trail_pct"]
            and TIME5[p["t5"]] == base_exit["time_stops"] and LADDERS[p["lad"]] == base_exit["take_profits"])


def stats(rets: list[float]) -> dict:
    if not rets:
        return {"n": 0, "win": None, "avg": None, "med": None, "worst": None}
    return {"n": len(rets), "win": round(100 * sum(r > 0 for r in rets) / len(rets), 2),
            "avg": round(statistics.fmean(rets), 4), "med": round(statistics.median(rets), 4), "worst": round(min(rets), 4)}


def load_trades(dataset: Path, cap: float | None) -> list[dict]:
    out = []
    with open(dataset, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["triggered"] != "yes" or not r["sim_entry_rise_pct"]:
                continue
            if cap is not None and float(r["sim_entry_rise_pct"]) > cap:
                continue
            pub = parse_iso_ms(r["published_utc"])
            out.append({"id": r["article_id"], "pub_ms": pub, "day": ms_to(pub, ET).strftime("%Y-%m-%d"),
                        "base_ret": float(r["sim_ret_pct"])})
    return out


def load_bars(path: Path, ids: set[str]) -> dict[str, list]:
    got: dict[str, list] = {}
    with open(path, encoding="utf-8") as f:
        for ln in f:
            k = ln[7:ln.find('"', 7)] if ln.startswith('{"k": "') else None
            aid = k.rstrip("/").rsplit("/", 1)[-1] if k else None
            if aid not in ids:
                continue
            got[aid] = json.loads(ln).get("bars") or []     # 같은 키는 마지막 줄이 이긴다 (Store 와 같음)
    return got


def run(trades: list[dict], bars: dict, cfg: dict, slot_usd: float, fee: float) -> tuple[list[dict], dict]:
    cfg = copy.deepcopy(cfg)
    cfg["exit"].update(copy.deepcopy(BASELINE_EXIT))          # 그 밖의 매도 설정(grace · 장 끝 등)은 settings 그대로
    base_exit = cfg["exit"]
    # 1) 데이터셋 규칙으로 다시 돌린 값 = 데이터셋 값인지 확인
    mism = []
    for t in trades:
        s = simulate(bars[t["id"]], t["pub_ms"], cfg, slot_usd, fee, session_end_ms(t["pub_ms"]))
        if not s.triggered or abs(s.ret_pct - t["base_ret"]) > 1e-3:
            mism.append((t["id"], s.triggered, s.ret_pct, t["base_ret"]))
    check = {"trades": len(trades), "mismatch": len(mism), "examples": mism[:5]}
    if mism:
        return [], check
    rows = []
    for name, p, x in combos(base_exit):
        c = copy.deepcopy(cfg)
        c["exit"] = x
        tr, te = [], []
        for t in trades:
            s = simulate(bars[t["id"]], t["pub_ms"], c, slot_usd, fee, session_end_ms(t["pub_ms"]))
            (tr if t["day"] < SPLIT_DAY else te).append(s.ret_pct)
        a, b = stats(tr), stats(te)
        rows.append({"combo": name, "baseline": "yes" if matches(p, base_exit) else "no",
                     "stop_loss_pct": p["stop"], "trail_pct": p["trail"], "time_stop_5m": p["t5"], "take_profit_ladder": p["lad"],
                     "train_n": a["n"], "train_win_rate_pct": a["win"], "train_avg_ret_pct": a["avg"],
                     "train_median_ret_pct": a["med"], "train_worst_ret_pct": a["worst"],
                     "test_n": b["n"], "test_win_rate_pct": b["win"], "test_avg_ret_pct": b["avg"],
                     "test_median_ret_pct": b["med"], "test_worst_ret_pct": b["worst"],
                     "all_avg_ret_pct": stats(tr + te)["avg"], "chosen": "no"})
    return rows, check


def choose(rows: list[dict]) -> dict:
    """사전 등록 규칙 (D-23)."""
    cur = next(r for r in rows if r["baseline"] == "yes")
    best = max(rows, key=lambda r: (r["train_avg_ret_pct"], r["train_win_rate_pct"]))
    adopt = best is not cur and best["test_avg_ret_pct"] > cur["test_avg_ret_pct"]
    pick = best if adopt else cur
    pick["chosen"] = "yes"
    return {"current": cur, "best_train": best, "adopt": adopt, "pick": pick}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dataset", default=str(ROOT / "data" / "knime" / "news_dataset.csv"))
    ap.add_argument("--bars", default=str(ROOT / "data" / "backfill" / "bars.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "data" / "knime" / "sell_grid.csv"))
    args = ap.parse_args(argv)
    cfg = load_settings()
    slot_usd = cfg["capital"]["budget_usd"] / cfg["capital"]["slots"]      # 데이터셋과 같은 칸 금액
    fee = cfg["fees"]["commission_rate_default"]
    trades = load_trades(Path(args.dataset), cfg["entry"].get("trigger_max_rise_pct"))
    bars = load_bars(Path(args.bars), {t["id"] for t in trades})
    trades = [t for t in trades if bars.get(t["id"])]
    n_tr = sum(t["day"] < SPLIT_DAY for t in trades)
    print(f"거래 {len(trades)}건 (학습 {n_tr} · 확인 {len(trades) - n_tr}) · 조합 {len(list(combos(cfg['exit'])))}개")
    rows, check = run(trades, bars, cfg, slot_usd, fee)
    print(f"데이터셋 규칙 재현: {check['trades'] - check['mismatch']}/{check['trades']} 일치")
    if check["mismatch"]:
        print("데이터셋과 다르게 나온 거래가 있어 멈춘다:", check["examples"])
        return 2
    res = choose(rows)
    rows.sort(key=lambda r: -r["train_avg_ret_pct"])
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    for k in ("current", "best_train"):   # current = 비교 기준 (데이터셋 규칙)
        r = res[k]
        print(f"{k:10} {r['combo']:28} 학습 평균 {r['train_avg_ret_pct']:+.3f}% 승률 {r['train_win_rate_pct']}% · "
              f"확인 평균 {r['test_avg_ret_pct']:+.3f}% 승률 {r['test_win_rate_pct']}%")
    print("채택" if res["adopt"] else "채택 안 함 (지금 설정 유지)", "→", res["pick"]["combo"])
    print(f"저장: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
