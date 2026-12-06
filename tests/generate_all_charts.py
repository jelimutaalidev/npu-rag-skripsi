"""Generate all charts for BAB IV from results_FINAL.json (latest data).

Reads category labels from eval_questions.jsonl to group questions.
"""
import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

OUT_DIR = "figures"
os.makedirs(OUT_DIR, exist_ok=True)

# === Load eval questions with category labels ===
EVAL_PATH = "data/eval/eval_questions.jsonl"
with open(EVAL_PATH, encoding="utf-8") as f:
    eval_qs = [json.loads(line) for line in f]

# Build category index: {"S1": [0,1,2], "S2": [3,4,5], "S3": [6,7,8]}
cat_map = {}  # category -> list of indices
for i, q in enumerate(eval_qs):
    cat = q.get("category", "unknown")
    cat_map.setdefault(cat, []).append(i)

CAT_ORDER = ["S1", "S2", "S3"]
cat_indices = [cat_map[c] for c in CAT_ORDER]
cat_labels = ["S1\nSingle-hop", "S2\nIntra-section", "S3\nCross-section"]

# === Load results ===
DATA_PATH = "data/results/results_FINAL.json"
with open(DATA_PATH, encoding="utf-8") as f:
    data = json.load(f)

baseline = data["baseline"]
agentic = data["agentic"]

conv_questions = baseline["questions"]
agt_questions = agentic["questions"]

conv_m = baseline["overall_metrics"]
agt_m = agentic["overall_metrics"]

METRICS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]
METRICS_LABELS = ["Faithfulness", "Answer Relevancy", "Context Precision", "Context Recall"]


def get_faithfulness(q):
    """Extract faithfulness score (handles both flat value and majority-vote dict)."""
    r = q["ragas"]
    f = r.get("faithfulness")
    if isinstance(f, dict):
        return f["mean"]
    return f or 0


# === Style ===
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Segoe UI', 'DejaVu Sans', 'Arial'],
    'font.size': 11,
    'axes.edgecolor': '#d0d0d0',
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.color': '#cccccc',
})

# ====================================================================
# CHART 1: Resilience Chart (Faithfulness per Category)
# ====================================================================
conv_f = []
agt_f = []
for indices in cat_indices:
    cv = sum(get_faithfulness(conv_questions[i]) for i in indices) / len(indices)
    av = sum(get_faithfulness(agt_questions[i]) for i in indices) / len(indices)
    conv_f.append(cv)
    agt_f.append(av)

fig, ax = plt.subplots(figsize=(7, 4.5))
x = np.arange(len(cat_labels))
width = 0.32

colors_conv = '#5a8ec9'
colors_agt = '#e8833a'

bars1 = ax.bar(x - width/2, conv_f, width,
               label='Conventional RAG',
               color=colors_conv, edgecolor='white', linewidth=0.6, zorder=3)

bars2 = ax.bar(x + width/2, agt_f, width,
               label='Self-Correcting Agent',
               color=colors_agt, edgecolor='white', linewidth=0.6, zorder=3)

for bars in [bars1, bars2]:
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., h + 0.015,
                f'{h:.3f}', ha='center', va='bottom',
                fontsize=9, fontweight='bold', color='#444444')

for i in range(len(cat_labels)):
    delta = agt_f[i] - conv_f[i]
    mid_x = x[i]
    y_max = max(conv_f[i], agt_f[i])
    ax.annotate(f'Δ {delta:+.3f}',
                xy=(mid_x, y_max + 0.065),
                ha='center', va='bottom',
                fontsize=8.5, fontstyle='italic',
                color='#2d6a4f' if delta > 0 else '#c1121f',
                fontweight='bold')

ax.set_xticks(x)
ax.set_xticklabels(cat_labels, fontsize=10)
ax.set_ylabel('Faithfulness', fontsize=11, fontweight='bold', color='#333333')
ax.set_ylim(0, 1.25)

legend = ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=False,
                   fontsize=9, edgecolor='#dddddd')
legend.get_frame().set_facecolor('#fafafa')

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#d0d0d0')
ax.spines['bottom'].set_color('#d0d0d0')
ax.tick_params(colors='#555555', grid_alpha=0.3)
ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.2f'))

plt.tight_layout()
fig.savefig(f"{OUT_DIR}/resilience_chart.png", dpi=250, bbox_inches='tight', facecolor='white')
plt.close()
print(f"1. Resilience chart: {OUT_DIR}/resilience_chart.png")

# ====================================================================
# CHART 2: Iteration Distribution Donut
# ====================================================================
iters = []
for q in agt_questions:
    if "iterations_avg" in q:
        iters.append(q["iterations_avg"])
    else:
        iters.append(q.get("iterations", 0))

iter_counts = {0: 0, 1: 0, 2: 0, "3+": 0}
for it in iters:
    if it >= 3:
        iter_counts["3+"] += 1
    else:
        iter_counts[it] = iter_counts.get(it, 0) + 1

fig2, ax2 = plt.subplots(figsize=(5.5, 4.5))

labels = ['0 (Langsung Jawab)', '1 Iterasi', '2 Iterasi']
sizes = [iter_counts[0], iter_counts[1], iter_counts[2]]
total = sum(sizes)
percentages = [f'{s/total*100:.0f}%' for s in sizes]

pie_colors = ['#5a8ec9', '#f0a85c', '#e86a58']
explode = (0, 0.03, 0.03)

wedges, texts, autotexts = ax2.pie(
    sizes, labels=None, autopct='', startangle=90,
    colors=pie_colors, explode=explode,
    wedgeprops=dict(width=0.42, edgecolor='white', linewidth=2),
    pctdistance=0.82,
)

for i, (wedge, pct) in enumerate(zip(wedges, percentages)):
    ang = (wedge.theta2 - wedge.theta1) / 2. + wedge.theta1
    xc = np.cos(np.deg2rad(ang))
    yc = np.sin(np.deg2rad(ang))
    ax2.annotate(f'{sizes[i]} soal',
                 xy=(xc*0.65, yc*0.65), ha='center', va='center',
                 fontsize=10, fontweight='bold', color='white')
    ax2.annotate(pct,
                 xy=(xc*0.45, yc*0.45), ha='center', va='center',
                 fontsize=8, color='white', alpha=0.85)

legend_labels = [f'{labels[i]} ({sizes[i]} soal)' for i in range(len(sizes))]
legend2 = ax2.legend(legend_labels, loc='center left', bbox_to_anchor=(0.85, 0.5),
                     frameon=True, fancybox=True, fontsize=9, edgecolor='#dddddd')
legend2.get_frame().set_facecolor('#fafafa')

ax2.set_title('Distribusi Jumlah Iterasi Agen', fontsize=12, fontweight='bold',
              color='#333333', pad=15)

plt.tight_layout()
fig2.savefig(f"{OUT_DIR}/iteration_dist.png", dpi=250, bbox_inches='tight', facecolor='white')
plt.close()
print(f"2. Iteration donut: {OUT_DIR}/iteration_dist.png")

# ====================================================================
# CHART 3: Metrics Comparison Bar Chart (4 RAGAS metrics)
# ====================================================================
conv_vals = [conv_m.get(m, 0) or 0 for m in METRICS]
agent_vals = [agt_m.get(m, 0) or 0 for m in METRICS]

x = np.arange(len(METRICS_LABELS))
width = 0.35

fig3, ax3 = plt.subplots(figsize=(8, 5))
bars1 = ax3.bar(x - width/2, conv_vals, width, label='Conventional RAG',
                color='#6baed6', edgecolor='#08519c', linewidth=1.2)
bars2 = ax3.bar(x + width/2, agent_vals, width, label='Self-Correcting Agent',
                color='#fd8d3c', edgecolor='#a63603', linewidth=1.2)

ax3.set_ylabel('Skor RAGAS', fontsize=12)
ax3.set_title('Perbandingan Metrik RAGAS', fontsize=13, fontweight='bold')
ax3.set_xticks(x)
ax3.set_xticklabels(METRICS_LABELS, fontsize=10)
ax3.legend(fontsize=10)
ax3.set_ylim(0, 1.0)
ax3.axhline(y=0, color='gray', linewidth=0.5)
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)

for bars in [bars1, bars2]:
    for rect in bars:
        height = rect.get_height()
        ax3.annotate(f'{height:.3f}',
                     xy=(rect.get_x() + rect.get_width() / 2, height),
                     xytext=(0, 3), textcoords="offset points",
                     ha='center', va='bottom', fontsize=9)

plt.tight_layout()
fig3.savefig(f"{OUT_DIR}/metrics_comparison.png", dpi=200, bbox_inches='tight')
plt.close()
print(f"3. Metrics comparison: {OUT_DIR}/metrics_comparison.png")

# ====================================================================
# Summary
# ====================================================================
print("\n=== Summary ===")
print(f"Baseline metrics:  F={conv_m['faithfulness']:.4f}  Rel={conv_m['answer_relevancy']:.4f}  Prec={conv_m['context_precision']:.4f}  Rec={conv_m['context_recall']:.4f}")
print(f"Agentic metrics:   F={agt_m['faithfulness']:.4f}  Rel={agt_m['answer_relevancy']:.4f}  Prec={agt_m['context_precision']:.4f}  Rec={agt_m['context_recall']:.4f}")
print(f"Iteration dist:    0={iter_counts[0]}  1={iter_counts[1]}  2={iter_counts[2]}  3+={iter_counts['3+']}")
print(f"\nCategory grouping (from eval_questions.jsonl):")
for cat, indices in zip(CAT_ORDER, cat_indices):
    print(f"  {cat}: indices={indices} ({len(indices)} questions)")
print(f"\nFaithfulness per category:")
for i, cat in enumerate(CAT_ORDER):
    print(f"  {cat}: Conv={conv_f[i]:.4f}  Agt={agt_f[i]:.4f}  Δ={agt_f[i]-conv_f[i]:+.4f}")
