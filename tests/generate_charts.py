"""Generate modern visualizations for BAB IV."""
import json, os, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

OUT_DIR = "figures"
os.makedirs(OUT_DIR, exist_ok=True)

# === Load data ===
with open("data/results/agentic-v2.1-bakup/summary.json", encoding="utf-8") as f:
    v21_sum = json.load(f)
with open("data/results/conventional/summary.json", encoding="utf-8") as f:
    conv_sum = json.load(f)

conv_m = conv_sum.get("metrics", {})
v21_m = v21_sum.get("metrics", {})

METRICS = ["faithfulness", "answer_relevancy", "context_precision", "context_recall"]

# Per-category data
def load_results(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f]

conv = load_results("data/results/conventional/results.jsonl")
v21 = load_results("data/results/agentic-v2.1-bakup/results.jsonl")

S1 = [0, 1, 2]
S2 = [3, 4, 5]
S3 = [6, 7, 8]

categories = ["S1\nSingle-hop", "S2\nIntra-section", "S3\nCross-section"]
cat_indices = [S1, S2, S3]

# Faithfulness per category
conv_f = [sum(conv[i].get("faithfulness", 0) or 0 for i in idx) / len(idx) for idx in cat_indices]
agt_f = [sum(v21[i].get("faithfulness", 0) or 0 for i in idx) / len(idx) for idx in cat_indices]

# All 4 metrics averages per category
conv_avg_all = []
agt_avg_all = []
for idx in cat_indices:
    n = len(idx)
    cv = sum(sum(conv[i].get(m, 0) or 0 for m in METRICS) for i in idx) / (n * len(METRICS))
    av = sum(sum(v21[i].get(m, 0) or 0 for m in METRICS) for i in idx) / (n * len(METRICS))
    conv_avg_all.append(cv)
    agt_avg_all.append(av)

# Iteration data
iters = [json.loads(l).get("iterations", 0) for l in open("data/results/agentic-v2.1-bakup/results.jsonl", encoding="utf-8")]
iter_counts = {0: 0, 1: 0, 2: 0, "3+": 0}
for it in iters:
    if it >= 3:
        iter_counts["3+"] += 1
    else:
        iter_counts[it] = iter_counts.get(it, 0) + 1

# ====================================================================
# VISUALIZATION 1: Resilience Chart (Grouped Bar - Faithfulness)
# ====================================================================
plt.rcParams.update({
    'font.family': 'sans-serif',
    'font.sans-serif': ['Segoe UI', 'DejaVu Sans', 'Arial'],
    'font.size': 11,
    'axes.edgecolor': '#d0d0d0',
    'axes.grid': True,
    'grid.alpha': 0.3,
    'grid.color': '#cccccc',
})

fig, ax = plt.subplots(figsize=(7, 4.5))

x = np.arange(len(categories))
width = 0.32

colors_conv = '#5a8ec9'
colors_agt = '#e8833a'

bars1 = ax.bar(x - width/2, conv_f, width,
               label='Conventional RAG',
               color=colors_conv,
               edgecolor='white',
               linewidth=0.6,
               zorder=3)

bars2 = ax.bar(x + width/2, agt_f, width,
               label='Self-Correcting Agent',
               color=colors_agt,
               edgecolor='white',
               linewidth=0.6,
               zorder=3)

# Value labels on bars
for bars in [bars1, bars2]:
    for bar in bars:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., h + 0.015,
                f'{h:.3f}',
                ha='center', va='bottom',
                fontsize=9, fontweight='bold',
                color='#444444')

# Delta labels between bars
for i in range(len(categories)):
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
ax.set_xticklabels(categories, fontsize=10)
ax.set_ylabel('Faithfulness', fontsize=11, fontweight='bold', color='#333333')
ax.set_ylim(0, 1.25)

# Legend
legend = ax.legend(loc='upper left', frameon=True, fancybox=True, shadow=False,
                   fontsize=9, edgecolor='#dddddd')
legend.get_frame().set_facecolor('#fafafa')

# Clean spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#d0d0d0')
ax.spines['bottom'].set_color('#d0d0d0')
ax.tick_params(colors='#555555', grid_alpha=0.3)
ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.2f'))

plt.tight_layout()
fig.savefig(f"{OUT_DIR}/resilience_chart.png", dpi=250, bbox_inches='tight', facecolor='white')
plt.close()
print(f"✅ Resilience chart: {OUT_DIR}/resilience_chart.png")

# ====================================================================
# VISUALIZATION 2: Iteration Distribution Donut Chart
# ====================================================================
fig2, ax2 = plt.subplots(figsize=(5.5, 4.5))

labels = ['0 (Langsung Jawab)', '1 Iterasi', '2 Iterasi']
sizes = [iter_counts[0], iter_counts[1], iter_counts[2]]
total = sum(sizes)
percentages = [f'{s/total*100:.0f}%' for s in sizes]

# Modern color palette
pie_colors = ['#5a8ec9', '#f0a85c', '#e86a58']
explode = (0, 0.03, 0.03)

wedges, texts, autotexts = ax2.pie(
    sizes,
    labels=None,
    autopct='',
    startangle=90,
    colors=pie_colors,
    explode=explode,
    wedgeprops=dict(width=0.42, edgecolor='white', linewidth=2),
    pctdistance=0.82,
)

# Custom annotations inside each wedge
label_texts = []
for i, (wedge, pct) in enumerate(zip(wedges, percentages)):
    ang = (wedge.theta2 - wedge.theta1) / 2. + wedge.theta1
    x = np.cos(np.deg2rad(ang))
    y = np.sin(np.deg2rad(ang))
    # Donut inner labels
    ax2.annotate(f'{sizes[i]} soal',
                 xy=(x*0.65, y*0.65),
                 ha='center', va='center',
                 fontsize=10, fontweight='bold',
                 color='white')
    ax2.annotate(pct,
                 xy=(x*0.45, y*0.45),
                 ha='center', va='center',
                 fontsize=8, color='white', alpha=0.85)

# Legend outside
legend_labels = [f'{labels[i]} ({sizes[i]} soal)' for i in range(len(sizes))]
legend2 = ax2.legend(legend_labels, loc='center left', bbox_to_anchor=(0.85, 0.5),
                     frameon=True, fancybox=True, fontsize=9,
                     edgecolor='#dddddd')
legend2.get_frame().set_facecolor('#fafafa')

ax2.set_title('Distribusi Jumlah Iterasi Agen', fontsize=12, fontweight='bold',
              color='#333333', pad=15)

plt.tight_layout()
fig2.savefig(f"{OUT_DIR}/iteration_dist.png", dpi=250, bbox_inches='tight', facecolor='white')
plt.close()
print(f"✅ Iteration donut: {OUT_DIR}/iteration_dist.png")
