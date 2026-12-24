"""Two textbook charts, and the rule that works in a room.

rise(t) = median of the last w minutes - median of the w minutes before
Medians ignore single-minute sensor glitches, and a difference ignores slow drift."""
from __future__ import annotations
from collections import deque
from statistics import median
import numpy as np
import pandas as pd

SETTLE = 120        # minutes after the last person leaves before a room counts as quiet


def quiet(d, w=0):
    return (d["empty_min"] >= SETTLE + 2 * w).to_numpy()


def rise(x, w):
    m = pd.Series(np.asarray(x, float)).rolling(w).median()
    return (m - m.shift(w)).fillna(0).to_numpy()


class RiseDetector:
    """The same rule one reading at a time, for the live server. The browser runs a port of it."""
    def __init__(self, w, limit):
        self.w, self.limit, self.buf = w, limit, deque(maxlen=2 * w)

    def push(self, x):
        self.buf.append(float(x))
        if len(self.buf) < 2 * self.w:
            return 0.0, False
        b = list(self.buf)
        r = median(b[self.w:]) - median(b[:self.w])
        return r, r > self.limit


def alarms(signal, gap=30):
    """Merge signals into alarms: a new alarm needs more than `gap` silent minutes before it."""
    i = np.flatnonzero(signal)
    return [int(b) for a, b in zip(np.r_[-10 ** 9, i[:-1]], i) if b - a > gap] if len(i) else []


def arrivals(d, empty=60, stay=5):
    """Someone enters a room that was empty for an hour, and stays at least 5 of the next 30 minutes."""
    o, e = d["occupied"].to_numpy(), d["empty_min"].to_numpy()
    return [int(i) for i in np.flatnonzero(np.diff(o) == 1) + 1 if e[i - 1] >= empty and o[i:i + 30].sum() >= stay]


def learn(d, channel, windows=(3, 5, 7, 10, 15)):
    """From labelled days, take the shortest window where the largest rise in a quiet room is below the
    smallest rise after an arrival. The limit is their geometric mean. None: this sensor cannot tell them apart."""
    for w in windows:
        r = rise(d[channel], w)
        loud, faint = r[quiet(d, w)].max(), min(r[a:a + 60].max() for a in arrivals(d))
        if 0 < loud < faint:
            return dict(window=w, limit=float(np.sqrt(loud * faint)), quiet_max=float(loud), arrival_min=float(faint))
    return None


def textbook_chart(d, channel):
    """Shewhart individuals chart: mean of quiet minutes +/- 3 sigma, sigma = mean moving range / 1.128."""
    x, q = d[channel].to_numpy(float), quiet(d)
    both = q[1:] & q[:-1]
    return x[q].mean(), np.abs(np.diff(x))[both].mean() / 1.128


def residual_chart(d, channel):
    """The usual cure for autocorrelation: chart the one-step errors of an AR(1) model fitted to quiet minutes."""
    x, q = d[channel].to_numpy(float), quiet(d)
    i = np.flatnonzero(q[1:] & q[:-1]) + 1
    a, phi = np.linalg.lstsq(np.c_[np.ones(len(i)), x[i - 1]], x[i], rcond=None)[0]
    e = x[i] - a - phi * x[i - 1]
    return a, phi, np.abs(np.diff(e)).mean() / 1.128
