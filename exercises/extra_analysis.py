"""Số liệu phụ cho ANSWERS.md (không sửa main() của các bài).

    python extra_analysis.py > extra_analysis.txt
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _loader import load_impl  # noqa: E402

# Bài 1 câu 2: escalation cost H để A (Sonnet) và B (Haiku) có cùng cost per resolved ticket.
# cost_per_resolved(H) = (fixed + unresolved × H) / resolved, tuyến tính theo H -> giải trực tiếp.
ex1 = load_impl("ex01_unit_economics", "cost_calculator")


def fixed_and_slope(model, calls, resolved, n=100):
    t0 = ex1.build_scenario(model, calls, resolved, n=n, human_cost_usd=0.0)
    return sum(ex1.ticket_cost(t) for t in t0), n - resolved, resolved


fa, ua, ra = fixed_and_slope("claude-sonnet-5-5", 3, 92)
fb, ub, rb = fixed_and_slope("claude-haiku-5-5", 4, 70)
h = (fa * rb - fb * ra) / (ub * ra - ua * rb)
a = ex1.cost_per_resolved_ticket(ex1.build_scenario("claude-sonnet-5-5", 3, 92, human_cost_usd=h))
b = ex1.cost_per_resolved_ticket(ex1.build_scenario("claude-haiku-5-5", 4, 70, human_cost_usd=h))
assert abs(a - b) < 1e-12
print("== Bài 1: escalation cost hoà vốn")
print(f"A: model+tool ${fa:.4f}/100 ticket, {ua} escalate, {ra} resolved")
print(f"B: model+tool ${fb:.4f}/100 ticket, {ub} escalate, {rb} resolved")
print(f"H* = ({fa:.2f}×{rb} − {fb:.2f}×{ra}) / ({ub}×{ra} − {ua}×{rb}) = ${h:.4f}/ticket "
      f"-> cả hai ${a:.5f}/resolved")
b15 = ex1.build_scenario("claude-haiku-5-5", 4, 70)
human = sum(t.human_escalation_cost_usd for t in b15)
print(f"B @ $1.50: human escalation chiếm {human / sum(ex1.ticket_cost(t) for t in b15):.1%} tổng cost")

# Bài 3 câu 2: chạy lại sweep/choose_threshold với human_cost_usd=1.5.
ex3 = load_impl("ex03_cascade_pareto", "cascade")
data = ex3.generate_eval_dataset()
ths = [round(0.1 * i, 1) for i in range(11)]
for hc in (0.0, 1.5):
    base = ex3.large_only(data, hc)
    res = ex3.sweep(data, ths, hc)
    best = ex3.choose_threshold(res, 0.90)
    print(f"\n== Bài 3: human_cost_usd={hc}")
    print(f"Sonnet-only: ${base['cost_per_resolved']:.5f}/resolved")
    for r in res:
        flag = "đắt hơn Sonnet-only" if r["cost_per_resolved"] > base["cost_per_resolved"] else ""
        print(f"  th {r['threshold']:.1f}: resolution {r['resolution_rate']:.1%}, "
              f"${r['cost_per_resolved']:.5f}/resolved {flag}")
    print(f"Chọn ngưỡng {best['threshold']}: ${best['cost_per_resolved']:.5f}/resolved, "
          f"so với Sonnet-only {best['cost_per_resolved'] / base['cost_per_resolved'] - 1:+.1%}")
