"""Small synthesiser: every sound in the video is computed here (no samples)."""
import numpy as np
from scipy.signal import lfilter, butter
from scipy.io import wavfile
SR = 44100
rng = np.random.default_rng(3)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
T = lambda d: np.arange(int(d * SR)) / SR
env = lambda t, a, d: np.minimum(1, t / a) * np.exp(-t / d)
def filt(x, lo, hi):
    b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], "band"); return lfilter(b, a, x)
noise = lambda d: rng.normal(size=int(d * SR))

def pluck(m, d=1.4, bright=.5):
    N = int(SR / hz(m)); x = np.zeros(int(d * SR)); x[:N] = rng.uniform(-1, 1, N)
    x = lfilter([bright, 1 - bright], [1], x); a = np.zeros(N + 2); a[0] = 1; a[N] = a[N + 1] = -.4975
    y = lfilter([1], a, x); return y / (np.abs(y).max() + 1e-9) * np.minimum(1, (d - T(d)) / .05)
def kick(): t = T(.28); return np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t / .09)
def wood(m=79): t = T(.09); return (np.sin(2 * np.pi * hz(m) * t) + .5 * np.sin(2 * np.pi * hz(m) * 2.7 * t)) * np.exp(-t / .016)
def hat(d=.05): return filt(noise(d + .03), 7000, 15000) * np.exp(-T(d + .03) / d * 2.5)
def snap(): return filt(noise(.16), 1200, 5000) * np.exp(-T(.16) / .04)
def bass(m, d=.42): t = T(d); f = hz(m); return (np.sin(2*np.pi*f*t) + .35*np.sin(4*np.pi*f*t) + .12*np.sin(6*np.pi*f*t)) * env(t, .006, d * .6) * np.minimum(1, (d - t) / .03)
def pad(ms, d): t = T(d); e = np.minimum(1, t / .12) * np.minimum(1, (d - t) / .15); return sum(np.sin(2*np.pi*hz(m)*t + .4*np.sin(2*np.pi*hz(m)*t)) + .4*np.sin(2*np.pi*hz(m)*1.004*t) for m in ms) * e / len(ms)
def bell(m, d=2.6): t = T(d); f = hz(m); return sum(a * np.sin(2*np.pi*f*r*t) * np.exp(-t / (d * q)) for r, a, q in ((1, 1, .3), (2.76, .5, .16), (5.4, .25, .08), (.5, .3, .35)))
def brass(m0, m1, d): t = T(d); f = hz(m0 + (m1 - m0) * (t / d) ** 2) * (1 + .012 * np.sin(2*np.pi*6*t) * np.minimum(1, t / .3)); ph = 2*np.pi*np.cumsum(f)/SR; x = sum(np.sin(k*ph)/k for k in range(1, 12)); b, a = butter(2, 1100/(SR/2)); return lfilter(b, a, x) * np.minimum(1, t/.04) * np.minimum(1, (d - t)/.1)
def whoosh(d, up=True): n = noise(d); t = T(d); k = t / d if up else 1 - t / d; lo = filt(n, 200, 900); hi = filt(n, 1500, 6000); return (lo * (1 - k) + hi * k) * np.sin(np.pi * t / d) ** 1.5
def snore(): t = T(1.1); return filt(noise(1.1), 90, 420) * np.sin(np.pi * t / 1.1) ** 2 * (.6 + .4 * np.sign(np.sin(2*np.pi*34*t)))
def pop(m): t = T(.12); return np.sin(2*np.pi*np.cumsum(hz(m) * (1 + 1.2 * t / .12))/SR) * np.exp(-t/.035)
