"""Learn on 4-10 February, test on the other days. Writes results/. Run: python study.py"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from roomspc import *

R = Path(__file__).parent / "results"


def score(sig, d, w=0, horizon=60):
    """An arrival counts as detected only if a NEW alarm starts within an hour of it. An alarm that was
    already sounding tells nobody anything."""
    q, starts = quiet(d, w), alarms(sig)
    delay = [next((s - a for s in starts if a <= s < a + horizon), None) for a in arrivals(d)]
    settling = ~q & (d["occupied"].to_numpy() == 0)
    return dict(settling=sum(bool(settling[s]) for s in starts), alarms=len(alarms(sig & q)), minutes=int((sig & q).sum()), quiet=int(q.sum()), delay=delay)


def main():
    D = {k: load(p) for k, p in OFFICE.items()}
    train, test = D["days_2_feb04"], [D["days_1_feb02"], D["days_3_feb11"]]
    out, rows = {"rows": {k: len(d) for k, d in D.items()}, "quiet_hours": {k: round(quiet(d).sum() / 60, 1) for k, d in D.items()}}, []
    out["lag1"] = {c: round(float(np.mean([pd.Series(d[c][quiet(d)].to_numpy()).autocorr(1) for d in D.values()])), 4) for c in CHANNELS}
    out["learned"] = {c: learn(train, c) for c in CHANNELS}
    for c in CHANNELS:
        mu, s = textbook_chart(train, c)
        a, phi, se = residual_chart(train, c)
        L = out["learned"][c]
        methods = {"textbook": (lambda x: np.abs(x - mu) > 3 * s, 0),
                   "residual": (lambda x: np.abs(np.r_[0, x[1:] - a - phi * x[:-1]]) > 3 * se, 0)}
        if L:
            methods["rise"] = (lambda x: rise(x, L["window"]) > L["limit"], L["window"])
        for name, (f, w) in methods.items():
            for part, days in (("train", [train]), ("test", test)):
                z = [score(f(d[c].to_numpy(float)), d, w) for d in days]
                dl = sum((v["delay"] for v in z), [])
                hit = [v for v in dl if v is not None]
                rows.append(dict(channel=c, method=name, days=part, arrivals=len(dl), detected=len(hit), median_delay_min=float(np.median(hit)) if hit else None,
                                 alarms_empty=sum(v["alarms"] for v in z), alarms_first_2h_after_leaving=sum(v["settling"] for v in z), hours_empty=round(sum(v["quiet"] for v in z) / 60, 1),
                                 pct_minutes_signalling_empty=round(100 * sum(v["minutes"] for v in z) / sum(v["quiet"] for v in z), 1), delays=" ".join("-" if v is None else str(v) for v in dl)))
    T = pd.DataFrame(rows)
    T.to_csv(R / "detectors.csv", index=False)
    # where the false alarms of the chosen rule fall
    L, ev = out["learned"]["co2"], []
    for k in ("days_1_feb02", "days_3_feb11"):
        d = D[k]; r = rise(d.co2, L["window"]); q = quiet(d, L["window"])
        ev += [dict(time=str(d.index[i]), co2=float(d.co2.iloc[i]), night=str((d.index[i] - pd.Timedelta(hours=12)).date())) for i in alarms((r > L["limit"]) & q)]
    out["co2_alarms_empty"] = ev
    # largest one-minute jump in a quiet room: sensor glitches
    out["glitch_ppm"] = float(max(np.abs(np.diff(d.co2.to_numpy()))[quiet(d)[1:] & quiet(d)[:-1]].max() for d in D.values()))
    (R / "summary.json").write_text(json.dumps(out, indent=1))
    return T, out


if __name__ == "__main__":
    T, out = main()
    print(T.to_string(index=False)); print(json.dumps(out, indent=1))
