"""Load a room log. Columns: time, temperature, humidity, co2 (optional), occupied (optional)."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
CHANNELS = ("co2", "humidity", "temperature")
OFFICE = {k: ROOT / "data" / "office" / f"{k}.csv" for k in ("days_1_feb02", "days_2_feb04", "days_3_feb11")}


def load(path):
    d = pd.read_csv(path, parse_dates=["time"]).sort_values("time").drop_duplicates("time")
    d = d.set_index("time").resample("1min").mean(numeric_only=True)
    for c in CHANNELS:
        if c in d:
            d[c] = d[c].interpolate(limit=5)              # short radio drop-outs only
    if "occupied" in d:
        o = d["occupied"].ffill().fillna(0).round().astype(int)
        d["occupied"], n, e = o, 0, []
        for v in o:                                       # minutes since anyone was in the room
            n = 0 if v else n + 1
            e.append(n)
        d["empty_min"] = np.array(e)
    return d
