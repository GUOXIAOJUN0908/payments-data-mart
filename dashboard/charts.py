"""Dashboard figures (static PNG, light theme), standing in for the first BI dashboards.

Colours come from a validated colour-blind-safe palette: categorical series in fixed order (blue, orange);
a highlighted series in orange against recessive grey context lines. One quantity per axis, and every series is
named in a legend or a direct label.
"""
from __future__ import annotations

import calendar
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter, PercentFormatter  # noqa: E402

BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK_2, MUTED, CONTEXT = "#0b0b0b", "#52514e", "#898781", "#c3c2b7"
GRID, AXIS, SURFACE = "#e1e0d9", "#c3c2b7", "#fcfcfb"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": INK_2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "xtick.color": MUTED, "ytick.color": INK_2,
    "xtick.labelsize": 9, "ytick.labelsize": 9, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE, "axes.spines.top": False, "axes.spines.right": False,
    "lines.linewidth": 2, "lines.solid_capstyle": "round",
})


def label(m: str) -> str:
    return f"{calendar.month_abbr[int(m[5:7])]} {m[2:4]}"


def _save(fig, path: Path, title: str, note: str | None = None):
    fig.suptitle(title, x=0.015, y=0.985, ha="left", va="top", fontsize=12, fontweight="bold", color=INK)
    if note:
        fig.text(0.015, 0.012, note, fontsize=8.5, color=MUTED, ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.05 if note else 0, 1, 0.97))
    fig.savefig(path, dpi=200, metadata={"Software": None})
    plt.close(fig)


def _grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def _months(ax, months, every=3):
    ax.set_xticks(range(0, len(months), every), [label(m) for m in months[::every]])


def kpi_trends(k, path: Path):
    months = list(k.month)
    x = range(len(months))
    panels = [("gmv_sgd", "GMV (SGD m)", 1e6, lambda v: f"{v:.1f}m"),
              ("net_revenue_sgd", "Net revenue (SGD k)", 1e3, lambda v: f"{v:.0f}k"),
              ("take_rate", "Take rate", None, lambda v: f"{v:.2%}"),
              ("active_merchants", "Active merchants", 1, lambda v: f"{v:.0f}")]
    fig, axes = plt.subplots(2, 2, figsize=(9, 5.4))
    for ax, (col, name, scale, fmt) in zip(axes.flat, panels):
        y = k[col].to_numpy() / (scale or 1)
        ax.plot(x, y, color=BLUE)
        ax.plot(len(months) - 1, y[-1], "o", color=BLUE, markersize=6, markeredgecolor=SURFACE)
        ax.annotate(fmt(y[-1]), (len(months) - 1, y[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=9, color=INK_2)
        ax.set_title(name, loc="left", fontsize=10, color=INK, pad=6)
        if col == "take_rate":
            ax.yaxis.set_major_formatter(PercentFormatter(1.0, decimals=2))
            ax.set_ylim(0, max(y) * 1.3)
        else:
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
            ax.set_ylim(0, max(y) * 1.2)
        ax.set_xlim(-0.5, len(months) + 2)
        _months(ax, months, 3)
        _grid(ax)
    _save(fig, path, "Finance dashboard: company KPIs by month", "Singapore months. Take rate = net revenue / GMV.")


def settlement_by_corridor(c, focus: str, focus_name: str, path: Path):
    piv = c.pivot(index="month", columns="corridor_key", values="median_settlement_hours")
    months = list(piv.index)
    x = range(len(months))
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for col in piv.columns:
        if col != focus:
            ax.plot(x, piv[col], color=CONTEXT, linewidth=1.4)
    ax.plot(x, piv[focus], color=ORANGE, linewidth=2.4)
    ax.annotate(f"{focus_name} {piv[focus].iloc[-1]:.0f}h", (len(months) - 1, piv[focus].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9, color=INK_2)
    ax.plot([], [], color=ORANGE, linewidth=2.4, label=focus_name)
    ax.plot([], [], color=CONTEXT, linewidth=1.4, label="Other corridors")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    ax.set_ylim(0, piv.max().max() * 1.15)
    ax.set_xlim(-0.5, len(months) + 2.5)
    ax.set_ylabel("Median hours, completion to settlement")
    _months(ax, months, 2)
    _grid(ax)
    _save(fig, path, "Settlement turnaround by corridor", "Median hours from payment completion to settlement, by month of payment.")


def corridor_pricing(c, corridor: str, name: str, change: str, path: Path):
    d = c[c.corridor_key == corridor].sort_values("month")
    months = list(d.month)
    x = range(len(months))
    cut = months.index(change)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    for ax, col, title, scale, fmt in ((axes[0], "gmv_sgd", "GMV (SGD m)", 1e6, "{:.1f}"),
                                       (axes[1], "net_revenue_sgd", "Net revenue (SGD k)", 1e3, "{:.0f}")):
        y = d[col].to_numpy() / scale
        colours = [BLUE if i < cut else ORANGE for i in range(len(months))]
        ax.bar(x, y, color=colours, width=0.72, edgecolor=SURFACE, linewidth=2)
        ax.axvline(cut - 0.5, color=AXIS, linewidth=1, linestyle=(0, (4, 3)))
        ax.set_title(title, loc="left", fontsize=10, color=INK, pad=6)
        ax.set_ylim(0, max(y) * 1.2)
        ax.text(cut - 0.3, max(y) * 1.15, "FX margin cut", ha="left", va="top", fontsize=8.5, color=INK_2)
        _months(ax, months, 3)
        _grid(ax)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    fig.legend(handles, ["Before the cut", "After the cut"], loc="upper right", frameon=False, fontsize=9, ncol=2)
    _save(fig, path, f"{name}: volume up, revenue down after the pricing change",
          "FX margin on this corridor cut from 1.2% to 0.6% on 1 Apr 2026.")


def risk_rating_gmv(r, path: Path):
    ratings = ["low", "medium", "high"]
    fig, ax = plt.subplots(figsize=(9, 3.8))
    h = 0.36
    for i, rating in enumerate(ratings):
        for off, col, colour in ((-h / 2, "at_payment", BLUE), (h / 2, "current", ORANGE)):
            v = r.at[rating, col] / 1e6
            ax.bar(i + off, v, width=h, color=colour, edgecolor=SURFACE, linewidth=2)
            ax.text(i + off, v + 1.5, f"{v:.0f}m", ha="center", va="bottom", fontsize=9, color=INK_2)
    ax.set_xticks(range(3), [x.title() for x in ratings])
    ax.set_ylabel("GMV, Oct 2025 to Sep 2026 (SGD m)")
    ax.set_ylim(0, r.max().max() / 1e6 * 1.2)
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)],
              labels=["Rating when the payment was made (type 2)", "Today's rating"], loc="upper right",
              frameon=False, fontsize=9)
    _grid(ax)
    _save(fig, path, "GMV by merchant risk rating: why the dimension keeps history",
          "Merchants re-rated to high risk in Jun 2026 would make their earlier payments look high-risk.")
