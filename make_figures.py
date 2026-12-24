"""README figures. Run after study.py: python make_figures.py"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.dates as md, numpy as np, pandas as pd
from roomspc import *
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.titlelocation": "left", "axes.titlesize": 11, "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight"})
G, B, O, K = "#0C7F54", "#2F65C2", "#B8720A", "#30363A"
tr, d = load(OFFICE["days_2_feb04"]), load(OFFICE["days_3_feb11"]); L = learn(tr, "co2"); T = pd.read_csv("results/detectors.csv")

def day(ax, a, b, band=True):
    z = d.loc[a:b]; mu, s = textbook_chart(tr, "co2")
    if band: ax.axhspan(mu - 3 * s, mu + 3 * s, color=G, alpha=.45, lw=0, label="Textbook limits (mean \u00b1 3 sigma)")
    ax.plot(z.index, z.co2, color=K, lw=1.3, label="CO2 reading, one per minute")
    ax.fill_between(z.index, 0, 1, where=z.occupied > 0, transform=ax.get_xaxis_transform(), color=B, alpha=.18, lw=0, label="Someone in the room")
    al = [d.index[i] for i in alarms(rise(d.co2, L["window"]) > L["limit"])]; al = [t for t in al if z.index[0] <= t <= z.index[-1]]
    ax.plot(al, [1.03] * len(al), "v", color=O, ms=8, clip_on=False, transform=ax.get_xaxis_transform(), label="Alarm from the rise rule")
    ax.xaxis.set_major_locator(md.HourLocator(byhour=range(0, 24, 3))); ax.xaxis.set_major_formatter(md.DateFormatter("%H:%M")); ax.set_ylabel("CO2 (ppm)"); ax.set_xlim(z.index[0], z.index[-1])

def make():
    f, ax = plt.subplots(2, 1, figsize=(8, 6), layout="constrained")
    day(ax[0], "2015-02-16 03:00", "2015-02-16 23:59"); ax[0].set_title("A good day: Monday 16 February", pad=16)
    day(ax[1], "2015-02-17 15:00", "2015-02-18 09:19"); ax[1].set_title("A bad night: Tuesday 17 to Wednesday 18 February", pad=16); ax[1].set_xlabel("Time of day")
    h, l = ax[0].get_legend_handles_labels(); f.legend(h, l, loc="outside lower center", ncols=2)
    f.savefig("docs/days.png")
    c = T[(T.channel == "co2") & (T.days == "test")].set_index("method").loc[["textbook", "residual", "rise"]]; n = ["Textbook chart", "AR(1) residual chart", "Rise rule (this project)"]
    g, ax = plt.subplots(1, 2, figsize=(8, 2.6), sharey=True, layout="constrained"); col = ["#8A9691", "#8A9691", G]
    for a, k, t, m in ((ax[0], c.detected, "Arrivals that started a new alarm (of 9)", 9), (ax[1], c.pct_minutes_signalling_empty, "Minutes signalling in an empty room (%)", 100)):
        a.barh(n, k, color=col, height=.55); a.set_title(t); a.set_xlim(0, m * 1.12); a.invert_yaxis() if a is ax[0] else None
        for i, v in enumerate(k): a.text(v + m * .02, i, f"{v:g}", va="center")
        a.tick_params(axis="y", length=0)
    ax[0].set_xticks(range(0, 10, 3)); g.savefig("docs/methods.png"); return f, g
if __name__ == "__main__": make()
