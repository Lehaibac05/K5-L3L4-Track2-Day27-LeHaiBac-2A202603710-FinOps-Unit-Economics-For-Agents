"""Vẽ pareto.png từ pareto.csv (chạy trong exercises/ sau cascade.py)."""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

GATE = 0.90

with open("pareto.csv", encoding="utf-8") as f:
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]

x = [r["cost_per_resolved"] for r in rows]
y = [r["resolution_rate"] for r in rows]
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.plot(x, y, "-o", color="#2a6fdb")
labels = {}  # các ngưỡng trùng điểm (0.0–0.3) gộp chung một nhãn
for r in rows:
    labels.setdefault((r["cost_per_resolved"], r["resolution_rate"]), []).append(r["threshold"])
for xy, ths in labels.items():
    text = f"{ths[0]:.1f}" if len(ths) == 1 else f"{ths[0]:.1f}–{ths[-1]:.1f}"
    ax.annotate(text, xy, textcoords="offset points", xytext=(5, -10), fontsize=8)
ax.axhline(GATE, color="#c0392b", ls="--", lw=1, label=f"eval gate {GATE:.0%}")
ax.set_xlabel("Cost per resolved ticket (USD)")
ax.set_ylabel("Resolution rate")
ax.set_title("Cascade Haiku 5.5 → Sonnet 5.5: Pareto theo ngưỡng confidence")
ax.legend(loc="lower right")
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig("pareto.png", dpi=150)
print("Đã ghi pareto.png")
