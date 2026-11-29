"""D-23 매도 그리드: 조합 · 고르는 규칙 · 지금 설정이 그리드 안에 있는지 (네트워크 · 파일 없음)."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("sell_grid", ROOT / "scripts" / "sell_grid.py")
sg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sg)


def _row(name, cur, tr, te, win=40.0):
    return {"combo": name, "baseline": "yes" if cur else "no", "train_avg_ret_pct": tr,
            "train_win_rate_pct": win, "test_avg_ret_pct": te, "chosen": "no"}


def test_grid_has_36_combos_and_settings_is_one_of_them(cfg):
    names = [n for n, p, x in sg.combos(cfg["exit"]) if sg.matches(p, cfg["exit"])]
    base = [n for n, p, x in sg.combos(cfg["exit"]) if sg.matches(p, sg.BASELINE_EXIT)]
    assert len(list(sg.combos(cfg["exit"]))) == 36
    assert names == ["SL7_TR5_T5off_TP10/20/30"]          # D-23 로 채택된 조합이 지금 settings
    assert base == ["SL7_TR5_T5on_TP5/10/15"]             # 비교 기준 = 데이터셋을 만든 규칙


def test_choose_adopts_only_when_test_period_also_better():
    rows = [_row("cur", True, 0.2, -0.4), _row("best", False, 0.8, 0.4), _row("mid", False, 0.5, 0.6)]
    res = sg.choose(rows)
    assert res["adopt"] and res["pick"]["combo"] == "best"            # 학습 1등을 확인 기간으로 검증 (확인 1등을 고르지 않는다)
    rows = [_row("cur", True, 0.2, 0.5), _row("best", False, 0.8, 0.1)]
    res = sg.choose(rows)
    assert not res["adopt"] and res["pick"]["combo"] == "cur"         # 확인 기간에서 못하면 지금 설정 유지


def test_stats():
    s = sg.stats([1.0, -2.0, 3.0])
    assert s["n"] == 3 and s["win"] == 66.67 and s["avg"] == 0.6667 and s["worst"] == -2.0
