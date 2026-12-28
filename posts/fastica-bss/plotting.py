"""글에 쓰는 그림. 그림 안의 글자는 폰트 문제를 피하려고 영어로 쓴다."""
import matplotlib.pyplot as plt
import numpy as np

from metrics import match
from signals import FS

COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
MIX_COLOR = "#8c6bb1"


def _envelope(x, bins=1600):
    """긴 파형을 화면 폭에 맞춰 구간별 최솟값과 최댓값으로 줄인다."""
    m = len(x) // bins * bins
    r = x[:m].reshape(bins, -1)
    t = (np.arange(bins) + 0.5) * (m / bins) / FS
    return t, r.min(axis=1), r.max(axis=1)


def _stack(ax_col, signals, titles, color):
    for ax, x, title, c in zip(ax_col, signals, titles, color):
        t, lo, hi = _envelope(x)
        ax.fill_between(t, lo, hi, color=c, linewidth=0)
        ax.set_title(title, loc="left", fontsize=9)
        ax.set_yticks([])
        ax.margins(x=0)
    ax_col[-1].set_xlabel("time [s]")


def triplet(S, X, S_est, names):
    """소스, 혼합 채널, 분리 결과를 세 열로 나란히 그린다 (분리 결과는 순서와 부호를 맞춤)."""
    n = len(S)
    S_sorted, _, _ = match(S, S_est)
    fig, axes = plt.subplots(n, 3, figsize=(11, 1.25 * n + 0.8), constrained_layout=True,
                             sharex=True)
    axes = axes.reshape(n, 3)
    _stack(axes[:, 0], S, names, COLORS)
    _stack(axes[:, 1], X, [f"channel {i + 1}" for i in range(n)], [MIX_COLOR] * n)
    _stack(axes[:, 2], S_sorted, [f"estimated: {s}" for s in names], COLORS)
    for ax, head in zip(axes[0], ["Sources", "Mixed channels", "FastICA output"]):
        ax.annotate(head, (0.5, 1.45), xycoords="axes fraction", ha="center",
                    fontweight="bold")
    return fig


def scatter_steps(S, X, Z, S_est, n_pts=4000, seed=0):
    """2채널 예시에서 산점도가 어떻게 바뀌는지 네 단계로 보여 준다."""
    idx = np.random.default_rng(seed).choice(S.shape[1], n_pts, replace=False)
    panels = [("1. Sources s", S), ("2. Mixed x = A s", X),
              ("3. Whitened z", Z), ("4. FastICA output y", S_est)]
    fig, axes = plt.subplots(1, 4, figsize=(11, 2.9), constrained_layout=True)
    for ax, (title, D) in zip(axes, panels):
        ax.scatter(D[0, idx], D[1, idx], s=2, alpha=0.25, color="#34495e", linewidths=0)
        lim = np.abs(D[:, idx]).max() * 1.05
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_aspect("equal")
        ax.axhline(0, color="0.8", lw=0.8)
        ax.axvline(0, color="0.8", lw=0.8)
        ax.set_title(title, fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    return fig


def convergence(history, title):
    fig, ax = plt.subplots(figsize=(5.2, 3.2), constrained_layout=True)
    for i, h in enumerate(history):
        ax.semilogy(np.arange(1, len(h) + 1), np.maximum(h, 1e-17), marker="o", ms=3,
                    label=f"component {i + 1}", color=COLORS[i % 4])
    ax.axhline(1e-6, color="0.5", ls="--", lw=0.8)
    ax.text(ax.get_xlim()[1], 1.3e-6, "tol = 1e-6", ha="right", va="bottom", fontsize=8,
            color="0.4")
    ax.set_xlabel("iteration")
    ax.set_ylabel(r"$1 - |\langle w_{old}, w_{new}\rangle|$")
    ax.set_title(title, fontsize=10)
    ax.legend(fontsize=8)
    return fig
