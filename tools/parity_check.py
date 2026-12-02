"""Compare the web page's numbers (from parity_check.js) with the Python library."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from autonomy_clock import Terms, design_deal, load_portfolio, load_workflows, portfolio_revenue  # noqa: E402

js = json.loads(Path(sys.argv[1]).read_text())


def close(a, b):
    """Exact for days and runs; within $1 for money (Python rounds half to even, JS rounds half up)."""
    if isinstance(a, list):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k]) if k not in ("days", "runs") else a[k] == b[k] for k in a)
    if a is None or b is None:
        return a is b
    return abs(a - b) <= 1

bad = 0
for key, j in js.items():
    if key == "book":
        py = [round(x) for x in portfolio_revenue(load_portfolio(), 12, Terms())]
        if not close(py, j):
            bad += 1; print("MISMATCH book", py, j)
        continue
    name, conf, share = key.split("|")
    d = design_deal(load_workflows(name), Terms(confidence=float(conf), supervised_share=float(share)))
    py = {"days": [c.graduation_day for c in d.clocks], "runs": [c.runs_needed for c in d.clocks], "pilot": d.pilot_days,
          "contract": d.contract_months, "rev1": round(d.revenue_month_one), "steady": round(d.revenue_steady_state),
          "net": round(d.customer_net_value_steady_state)}
    if not close(py, j):
        bad += 1; print("MISMATCH", key, py, j)
print(f"{len(js)} cases checked, {bad} mismatches")
sys.exit(1 if bad else 0)
