"""Render independent figures without shared pyplot state."""

from io import BytesIO
from textwrap import shorten
from threading import RLock

from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MaxNLocator

TEAL = "#087E78"
BLUE = "#4263CF"
LOCK = RLock()


def chart(data, *, daily=False):
    """Serialize Matplotlib rendering across concurrent Streamlit sessions."""
    with LOCK:
        fig = Figure(figsize=(6, max(3, len(data) * .38) if not daily else 3),
                     layout="constrained")
        ax = fig.subplots()
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors="#526581", labelsize=9, pad=8)
        ax.set_axisbelow(True)
        ax.grid(axis="y" if daily else "x", color="#E7EDF3")
        axis = ax.yaxis if daily else ax.xaxis
        axis.set_major_locator(MaxNLocator(5))
        axis.set_major_formatter(FuncFormatter(lambda n, _: f"{n:,.2f}".rstrip("0").rstrip(".")))
        values = list(map(float, data.values()))
        if daily:
            dates = list(data)
            # Start a separate segment after each missing business date.
            start = 0
            for i in range(1, len(dates) + 1):
                if i == len(dates) or (dates[i] - dates[i-1]).days > 1:
                    x, y = dates[start:i], values[start:i]
                    ax.plot(x, y, color=BLUE, linewidth=2.4,
                            marker="o" if len(dates) < 45 or len(x) == 1 else None)
                    ax.fill_between(x, y, color=BLUE, alpha=.08)
                    start = i
            ticks = sorted({dates[round(i * (len(dates)-1) / 4)] for i in range(5)})
            fmt = "%d %b" if dates[0].year == dates[-1].year else "%d %b %y"
            ax.set_xticks(ticks, [day.strftime(fmt) for day in ticks])
            ax.set_ylim(0, max(values) * 1.18 or 1)
        else:
            bars = ax.barh(range(len(data)), values, color=TEAL, height=.52)
            labels = [shorten(name, 23, placeholder="…") if " " in name else
                      name[:22] + "…" if len(name) > 23 else name for name in data]
            ax.set_yticks(range(len(data)), labels, parse_math=False)
            ax.invert_yaxis()
            ax.set_xlim(0, max(values) * 1.35 or 1)
            ax.bar_label(bars, labels=[f"{v:,.2f}" for v in data.values()],
                         padding=5, fontsize=9, color="#183450")
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=145)
        fig.clear()
        return buffer.getvalue()
