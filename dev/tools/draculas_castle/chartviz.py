"""Plot a chart over the song's onset strength: one row per 8 bars, lanes 0-7 bottom to top."""
import json, os, sys
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
# usage: python3 chartviz.py DIFF [FEATURES.npz CHART_DIR]
CH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'charts', 'draculas_castle')
d = sys.argv[1]
FEAT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(CH, 'features.npz')
DIR = sys.argv[3] if len(sys.argv) > 3 else CH
OUT = f'{DIR}/{d}.png'
F = np.load(FEAT)
notes = json.load(open(f'{DIR}/{d}.json'))
rows = [(0, 32), (32, 64), (64, 96), (96, 128), (128, 160), (160, 188), (188, 216), (216, 234)]
fig, axs = plt.subplots(len(rows), 1, figsize=(30, 3.0 * len(rows)))
col = {0: '#ff4060', 2: '#40a0ff', 1: '#ffd040'}
for ax, (b0, b1) in zip(axs, rows):
    n0, n1 = b0 * 4, min(b1 * 4, len(F['t']))
    x = np.arange(n0, n1) / 4
    ax.bar(x, np.clip(F['all'][n0:n1], 0, 2.5) / 2.5 * 8.4 - 0.6, width=0.2, bottom=-0.5, color='0.85', zorder=0)
    lead = F['lead_on'][n0:n1] > 0.12
    ax.scatter(x[lead], np.full(lead.sum(), 8.3), marker='v', c='m', s=30)
    for b in range(b0, b1 + 1):
        ax.axvline(b, color='0.3' if b % 4 == 0 else '0.75', lw=1.2 if b % 4 == 0 else 0.4, zorder=1)
    ax.axhline(3.5, color='k', lw=0.8)
    for n, l, h in notes:
        if n0 <= n < n1:
            q = 0 if n % 4 == 0 else (2 if n % 2 == 0 else 1)
            if h > 0:
                ax.add_patch(plt.Rectangle((n / 4, l - 0.2), h / 4, 0.4, color='#40d070', alpha=0.6, zorder=2))
            ax.scatter([n / 4], [l], marker='s', s=55, c=col[q], edgecolors='k', linewidths=0.6, zorder=3)
    ax.set_xlim(b0, b1); ax.set_ylim(-0.7, 8.6); ax.set_yticks(range(8)); ax.set_yticklabels(list('ASDFJKL;'))
    ax.set_xticks(range(b0, b1 + 1, 4))
plt.suptitle(f"Dracula's Castle - {d}", fontsize=18)
plt.tight_layout(); plt.savefig(OUT, dpi=42); plt.close()
