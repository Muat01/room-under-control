"""Teach the detector your own room from the buttons you pressed ("I came in", "I left").
python my_room.py           writes data/my_room/learned.json, which the dashboard then uses"""
import json, sys
from pathlib import Path
import pandas as pd
from roomspc import load, learn, arrivals, quiet, CHANNELS


def label(folder):
    folder = Path(folder)
    d = load(folder / "log.csv")
    e = pd.read_csv(folder / "events.csv", parse_dates=["time"])
    e = e[e.event.isin(["in", "out"])].sort_values("time")
    if e.empty:
        raise SystemExit('No "in" or "out" events yet. Press the buttons on the dashboard for a few days first.')
    d = d[d.index >= e.time.iloc[0].floor("min")]             # nothing is known before the first button
    o = pd.Series((e.event == "in").astype(int).to_numpy(), index=e.time.dt.floor("min")).groupby(level=0).last()
    d["occupied"] = o.reindex(d.index.union(o.index)).ffill().reindex(d.index).astype(int)
    n, out = 0, []
    for v in d["occupied"]:
        n = 0 if v else n + 1
        out.append(n)
    d["empty_min"] = out
    return d


def main(folder="data/my_room"):
    d, res = label(folder), {}
    print(f"{len(arrivals(d))} arrivals after an empty hour, {quiet(d).sum() / 60:.0f} quiet hours")
    if len(arrivals(d)) < 4 or quiet(d).sum() < 24 * 60:
        raise SystemExit("Not enough yet. Wait for at least 4 arrivals and 24 quiet hours.")
    for c in CHANNELS:
        if c in d and d[c].notna().mean() > .9:
            res[c] = learn(d.assign(**{c: d[c].ffill().bfill()}), c)
            print(c, res[c] or "cannot tell an arrival from an empty room here")
    (Path(folder) / "learned.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:2])
