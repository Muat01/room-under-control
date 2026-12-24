"""docs/room-under-control.mp4: one real night (16-17 February) played twice, with two alarms on the wall.
python make_video.py        full render        python make_video.py 8 25     stills -> /tmp
Needs cairocffi, scipy and ffmpeg."""
import json, random, subprocess, sys
import numpy as np
from scipy.io import wavfile
from video_kit import *
from roomspc import *
import synth as Y
DUR = 48.0
tr, d3 = load(OFFICE["days_2_feb04"]), load(OFFICE["days_3_feb11"]); L = learn(tr, "co2"); MU, SG = textbook_chart(tr, "co2")
z = d3.loc["2015-02-16 20:00":"2015-02-17 09:30"]; CO, OCC, N = z.co2.to_numpy(), z.occupied.to_numpy(), len(z)
FULL = alarms(rise(d3.co2, L["window"]) > L["limit"]); I0 = d3.index.get_loc(z.index[0]); RING = [i - I0 for i in FULL if 0 <= i - I0 < N]
LOUD = np.abs(CO - MU) > 3 * SG; ARR = int(np.flatnonzero(OCC)[0]); S = json.load(open("results/summary.json"))
import pandas as pd
TB = pd.read_csv("results/detectors.csv"); TB = TB[(TB.channel == "co2") & (TB.days == "test")].set_index("method")
A1, A3 = (4.0, 14.5), (26.0, 35.0); M1 = 720                     # act 1 stops at 08:00, before anyone arrives
def m3(t): return min(N - 1, 700 * cl((t - A3[0]) / 4.5) if t < A3[0] + 4.5 else 700 + (t - A3[0] - 4.5) / 4.5 * 90)
t_of3 = lambda m: A3[0] + 4.5 * m / 700 if m < 700 else A3[0] + 4.5 + (m - 700) / 90 * 4.5
hm = lambda m: f"{(20 + int(m) // 60) % 24:02d}:{int(m) % 60:02d}"
LEAF, POT = rgb("#4FC38A"), rgb("#D9774A")

def sky(m):
    K = [(0, "#0D1230"), (600, "#0D1230"), (660, "#5B4A78"), (700, "#E08A5A"), (760, "#8FC0DC"), (900, "#8FC0DC")]
    for (a, x), (b, y) in zip(K, K[1:]):
        if m <= b: return mix(rgb(x), rgb(y), cl((m - a) / (b - a)))
    return rgb("#8FC0DC")

def plant(x, y, t, mood):
    """mood: noise (hands over ears), sleep, happy"""
    j = 7 * math.sin(t * 40) if mood == "noise" else 0; b = 4 * math.sin(t * 2)
    for i in range(5):
        a = -1.05 + i * .52 + .06 * math.sin(t * 1.7 + i) + (.25 * (i - 2) / 2 if mood == "noise" else 0); r = 150 - 14 * abs(i - 2) + b
        c.save(); c.translate(x + j, y - 118); c.rotate(a); el(0, -r / 2 - 8, 27, r / 2, mix(LEAF, BG, .12 * (i % 2))); line([(0, -8), (0, -r + 16)], 3, BG, .25); c.restore()
    c.new_path(); c.move_to(x - 84 + j, y - 128); c.line_to(x + 84 + j, y - 128); c.line_to(x + 62 + j, y); c.line_to(x - 62 + j, y); c.close_path(); src(POT); c.fill(); rr(x - 92 + j, y - 140, 184, 28, 9, mix(POT, INK, .18))
    ink = rgb("#3A1710")
    if mood == "sleep":
        for q in (-1, 1): curve((x+q*28-12, y-74), (x+q*28-5, y-66), (x+q*28+5, y-66), (x+q*28+12, y-74), 5, ink)
        el(x, y - 44, 6, 5 + 2 * math.sin(t * 2), ink)
        for q in range(3): k = (t * .4 + q / 3) % 1; text(x + 90 + 50 * k, y - 160 - 120 * k, "z", 28 + 28 * k, INK, math.sin(math.pi * k))
    elif mood == "noise":
        for q in (-1, 1): line([(x+j+q*40, y-84), (x+j+q*18, y-72), (x+j+q*40, y-62)], 5, ink); curve((x+j+q*66, y-60), (x+j+q*130, y-70), (x+j+q*124, y-112), (x+j+q*88, y-112), 17, LEAF)
        el(x + j, y - 38, 15, 11, ink)
    else:
        for q in (-1, 1): el(x + q * 28, y - 72, 7, 9, ink)
        curve((x - 18, y - 50), (x - 8, y - 34), (x + 8, y - 34), (x + 18, y - 50), 5, ink)

def waves(x, y, col, t, n=3):
    for i in range(n):
        k = (t * 1.8 + i / n) % 1; r = 60 + 90 * k
        for a in (0, math.pi): c.new_path(); c.arc(x, y, r, a - .6, a + .6); c.set_line_width(8); src(col, 1 - k); c.stroke()
def siren(x, y, t, on):
    if on: waves(x, y - 26, BAD, t); el(x, y - 30, 150, 130, BAD, .13 + .1 * math.sin(t * 12))
    c.new_path(); c.arc(x, y - 30, 42, math.pi, TAU); c.line_to(x + 42, y); c.line_to(x - 42, y); c.close_path(); src(BAD if on else rgb("#6F8179")); c.fill(); rr(x - 54, y - 2, 108, 26, 8, rgb("#D5DDD8"))
    if on: el(x + 24 * math.cos(t * 12), y - 30, 10, 14, INK, .9)
def bell(x, y, t, on):
    if on: waves(x, y - 30, EM, t)
    col = EM if on else rgb("#8E9C95"); c.save(); c.translate(x, y - 80); c.rotate(.3 * math.sin(t * 22) if on else 0); el(0, 104, 13, 13, col); c.new_path(); c.move_to(-56, 94); c.curve_to(-38, 74, -40, 60, -38, 40); c.curve_to(-36, -12, 36, -12, 38, 40); c.curve_to(40, 60, 38, 74, 56, 94); c.close_path(); src(col); c.fill(); el(0, 0, 9, 9, col); c.restore()

def person(x, t, walk):
    y = 880; sk, sh = rgb("#C98F5F"), rgb("#5B92F0"); k = math.sin(t * 9) * walk
    line([(x - 14, y - 160), (x - 14 + 44 * k, y - 8)], 36, rgb("#22324A")); line([(x + 14, y - 160), (x + 14 - 44 * k, y - 8)], 36, rgb("#22324A")); rr(x - 58, y - 350, 116, 210, 46, sh)
    curve((x - 44, y - 316), (x - 86, y - 270), (x - 80 - 30 * k, y - 210), (x - 74 - 46 * k, y - 186), 28, sh); el(x - 74 - 46 * k, y - 180, 15, 15, sk)
    up = 0 if walk else ease(1); curve((x + 44, y - 316), (x + 94, y - 290), (x + 104, y - 340 - 40 * up), (x + 92 + 14 * math.sin(t * 12) * up, y - 420 * up - 200 * (1 - up)), 28, sh); el(x + 92 + 14 * math.sin(t * 12) * up, y - 424 * up - 194 * (1 - up), 15, 15, sk)
    el(x, y - 402, 54, 58, sk); c.new_path(); c.arc(x, y - 410, 55, TAU * .5, TAU); c.close_path(); src(rgb("#231815")); c.fill()
    for q in (-1, 1): el(x + q * 19 - 6, y - 402, 5.5, 7.5, BG)
    curve((x - 20, y - 380), (x - 10, y - 366), (x + 4, y - 366), (x + 12, y - 380), 5, rgb("#5A1F1A"))

def room(m, t, sir=None, bel=None, mood="sleep", who=None, dark=True):
    src(rgb("#1D4F40")); c.paint(); rr(0, 880, W, 200, 0, rgb("#C08F55")); rr(0, 868, W, 14, 0, rgb("#143A2E"))
    rr(110, 150, 430, 360, 18, rgb("#B98046")); rr(132, 172, 386, 316, 10, sky(m))
    if m < 640: el(420, 260, 38, 38, INK); el(404, 250, 36, 36, sky(m)); r = random.Random(2); [el(r.uniform(150, 500), r.uniform(190, 460), 3, 3, INK, .5 + .5 * math.sin(t * 2 + i)) for i in range(14)]
    elif m > 680: el(325, 520 - 200 * cl((m - 680) / 120), 40, 40, GOLD); rr(132, 488, 386, 22, 0, rgb("#B98046"))
    line([(325, 172), (325, 488)], 14, rgb("#B98046")); line([(132, 330), (518, 330)], 14, rgb("#B98046"))
    rr(1580, 300, 250, 570, 12, rgb("#8A5A2F")); rr(1604, 326, 202, 536, 8, rgb("#22324A") if who is not None and who > 1500 else rgb("#A06C3B")); el(1630, 610, 12, 12, GOLD)
    rr(560, 690, 520, 26, 8, rgb("#D9A866")); rr(590, 716, 24, 164, 0, rgb("#A97842")); rr(1026, 716, 24, 164, 0, rgb("#A97842"))
    rr(840, 560, 190, 124, 10, rgb("#22282B")); rr(852, 572, 166, 100, 6, rgb("#14181A")); rr(920, 682, 34, 10, 0, rgb("#22282B"))
    if sir is not None: siren(1010, 330, t, sir); text(1010, 420, "Textbook chart", 34, INK, 1, True, "c")
    if bel is not None: bell(1370, 330, t, bel); text(1370, 420, "This project", 34, INK, 1, True, "c")
    if who is not None: person(who, t, abs(who - 1160) > 6)
    if dark: src(rgb("#050A14"), .42 * cl((720 - m) / 90)); c.paint()
    plant(690, 690, t, mood)

def trace(m, y0=898, lim=True, w=N):
    src(BG); c.rectangle(0, 890, W, 190); c.fill(); x0, pw = 200, 1660; lo, hi = 420, 920; f = lambda v: 1062 - (v - lo) / (hi - lo) * 150; g = lambda i: x0 + i / (w - 1) * pw
    if lim: rr(x0, f(MU + 3 * SG), pw, max(6, f(MU - 3 * SG) - f(MU + 3 * SG)), 0, EM, .75); text(x0 - 16, f(MU) + 9, "“normal”", 28, EM, 1, True, "r")
    n = max(2, int(m) + 1); line([(g(i), f(CO[i])) for i in range(0, n, 2)], 4, INK); el(g(n - 1), f(CO[n - 1]), 9, 9, GOLD); text(x0 - 16, f(CO[0]) + 10, "CO2", 30, SOFT, 1, True, "r")
def clockbox(m, note, col=INK):
    rr(600, 40, 930, 150, 22, BG, .92); w = text(640, 146, hm(m), 92, col); text(640 + w + 36, 132, note, 42, SOFT, 1, False)
def title(s, a=1, size=70, y=1005): src(BG); c.rectangle(0, 890, W, 190); c.fill(); text(W/2, y, s, size, INK, a, True, "c")

rnd = np.random.default_rng(5); DICE = rnd.normal(0, 1, 60); SM = d3.loc["2015-02-16", "co2"].to_numpy()[::24]; SM = (SM - SM.mean()) / SM.std() * 1.3
def frame(t):
    if t < 4:
        room(0, t, False, False, "sleep"); title("An empty office. A real night." if t < 2 else "Two alarms on the wall.", ease((t % 2) / .3))
    elif t < 16:
        m = M1 * cl((t - A1[0] - .6) / (A1[1] - A1[0] - .6)); on = bool(LOUD[int(m)]) and t > A1[0] + .5
        room(m, t, on, None, "noise" if on else "sleep"); trace(m); clockbox(m, "Nobody is here." if t < 9.5 else f"Alarm on {100 * LOUD[:int(m) + 1].mean():.0f}% of minutes", BAD if on else INK)
        if t > A1[1]: k = back((t - A1[1]) / .35); c.save(); c.translate(W/2 + 130, 795); c.rotate(-.05); c.scale(k, k); rr(-520, -84, 1040, 150, 20, BAD); text(0, 22, "Nothing happened. All night.", 66, BG, 1, True, "c"); c.restore()
    elif t < 21:
        u = t - 16; src(rgb("#0E2A22")); c.paint(); text(W/2, 130, "Why does it panic?", 72, INK, ease(u / .3), True, "c")
        for q, (nm, sub, v, col, at) in enumerate((("What the textbook expects", "every reading independent, like dice", DICE, GOLD, .4), ("What a room does", "each reading remembers the last one", SM, EM, 1.7))):
            k = ease((u - at) / .4); x = 110 + q * 880
            if k <= 0: continue
            rr(x, 220, 820, 640, 28, rgb("#17483A"), k); text(x + 410, 300, nm, 48, INK, k, True, "c"); text(x + 410, 356, sub, 34, SOFT, k, False, "c"); n = int(60 * cl((u - at) / 1.6)); y = lambda i: 610 - v[i] * 55
            n > 1 and line([(x + 60 + i * 12, y(i)) for i in range(n)], 3, col, .5); [el(x + 60 + i * 12, y(i), 7, 7, col) for i in range(n)]
        text(W/2, 970, "Its limits were never made for this.", 50, INK, ease((u - 3.3) / .4), True, "c")
    elif t < 26:
        u = t - 21; src(rgb("#0E2A22")); c.paint(); text(W/2, 130, "A simpler question", 72, INK, ease(u / .3), True, "c"); i0 = RING[0] - 26; q_ = CO[i0:i0 + 27]; f = lambda v: 780 - (v - q_.min()) / np.ptp(q_) * 480
        for i in range(27): el(260 + i * 53, f(CO[i0 + i]), 11, 11, SOFT, ease((u - .2 - i * .03) / .2))
        e = min(26, 19 + int(7 * cl((u - 2.4) / 1.4)))
        if u > 1:
            for a, b, col, s in ((e - 19, e - 10, GOLD, "10 minutes before"), (e - 9, e, EM, "last 10 minutes")):
                v = float(np.median(CO[i0 + a:i0 + b + 1])); k = ease((u - 1) / .4); rr(236 + a * 53, 240, 53 * 10 - 6, 590, 14, col, .16 * k); line([(246 + a * 53, f(v)), (246 + b * 53 + 26, f(v))], 9, col, k); text(236 + a * 53 + 262, 225, s, 36, col, k, True, "c")
        text(W/2, 965, "Did the last ten minutes rise above the ten before?", 56, INK, ease((u - 1.4) / .4), True, "c")
    elif t < 37.5:
        m = m3(t); ring = any(i <= m for i in RING); w = None
        if m >= ARR - 3: w = 1700 + (1160 - 1700) * cl((m - ARR + 3) / 6)
        room(m, t, None, ring, "sleep" if m < ARR + 2 else "happy", w); trace(m, lim=False)
        clockbox(m, "Quiet. As it should be." if m < ARR - 2 else "Someone comes in." if not ring else f"The bell, {RING[0] - ARR} minutes later.", EM if ring else INK)
    elif t < 43.5:
        u = t - 37.5; src(rgb("#0E2A22")); c.paint(); a, b = TB.loc["textbook"], TB.loc["rise"]; text(W/2, 130, "All the test days, honestly counted", 58, SOFT, ease(u / .3), False, "c")
        for q, (nm, r, col) in enumerate((("Textbook chart", a, BAD), ("This project", b, EM))):
            k = back((u - .3 - q * 1.0) / .45) if u > .3 + q else 0
            if k <= 0: continue
            x = 510 + q * 900; c.save(); c.translate(x, 530); c.scale(k, k); rr(-400, -320, 800, 620, 30, rgb("#17483A")); text(0, -240, nm, 50, INK, 1, True, "c"); text(0, -60, f"{r.detected} of {r.arrivals}", 150, col, 1, True, "c"); text(0, 0, "arrivals caught", 40, SOFT, 1, False, "c")
            text(0, 130, f"{r.pct_minutes_signalling_empty:.0f}%", 90, col, 1, True, "c"); text(0, 190, "of quiet minutes spent ringing", 38, SOFT, 1, False, "c"); c.restore()
        text(W/2, 950, f"It still rang {b.alarms_empty} times in {b.hours_empty:.0f} quiet hours. Room for you to improve it.", 44, INK, ease((u - 2.8) / .4), False, "c")
    else:
        u = t - 43.5; src(rgb("#0E2A22")); c.paint(); text(W/2, 260, "Room Under Control", 150 * max(.01, back(u / .5)), INK, 1, True, "c"); text(W/2, 360, "One small board. One sensor. Your own room.", 52, SOFT, ease((u - .4) / .4), False, "c")
        rr(180, 770, 1560, 20, 8, rgb("#D9A866")); plant(560, 770, t, "happy"); k = ease((u - .5) / .4)
        rr(860, 620, 330, 150, 12, rgb("#1B3F8A"), k); rr(890, 650, 120, 90, 6, rgb("#C9D1D6"), k); [el(880 + i * 21, 632, 4, 4, GOLD, k) for i in range(15)]; el(1130, 700, 10, 10, EM if u % 1 < .5 else BG, k); curve((1190, 700), (1260, 700), (1240, 640), (1310, 640), 6, GOLD, k); rr(1310, 560, 130, 170, 12, INK, k); [rr(1330 + (i % 4) * 25, 580 + i // 4 * 28, 15, 15, 3, SOFT, k) for i in range(16)]
        text(W/2, 910, "github.com/Muat01/room-under-control", 56, EM, ease((u - .8) / .4), True, "c")
    for b in (16, 21, 26, 37.5, 43.5):
        if abs(t - b) < .18: src(BG, 1 - abs(t - b) / .18); c.paint()

def sound(path):
    SR = Y.SR; O = [np.zeros(int((DUR + 4) * SR)), np.zeros(int((DUR + 4) * SR))]
    def put(x, t, g=.3, pan=0.):
        i = int(t * SR); O[0][i:i+len(x)] += x * g * np.sqrt((1 - pan) / 2) * 1.41; O[1][i:i+len(x)] += x * g * np.sqrt((1 + pan) / 2) * 1.41
    scale = [57, 60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84]; tone = lambda v: scale[int(cl((v - 690) / 160) * (len(scale) - 1))]
    for i, n in enumerate((57, 64, 69, 72)): put(Y.pluck(n, 2), i * .5, .5, -.3 + .2 * i)
    put(Y.pop(70), 2.05, .3); put(Y.pop(76), 2.3, .3)
    # act 1: the siren never stops; under it the room's CO2 plays its calm melody
    d = A1[1] - A1[0] - .6; t = Y.T(d); f = np.where((t % 1) < .5, 660, 495); f = np.convolve(f, np.ones(900) / 900, "same"); x = np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f) / SR)); x = Y.filt(x, 300, 2200) * np.minimum(1, t / .05) * np.minimum(1, (d - t) / .02); put(x, A1[0] + .6, .16, .2)
    for i in range(20): tt = A1[0] + .6 + i * .5; put(Y.kick(), tt, .35); put(Y.hat(), tt + .25, .1); put(Y.pluck(tone(CO[int(M1 * i / 20)]), 1), tt, .22, -.4)
    put(Y.kick(), A1[1], .9); put(Y.brass(57, 50, .9), A1[1] + .05, .2)
    # why: random notes for the dice, a smooth line for the room
    for i in range(16): put(Y.pluck(int(np.clip(69 + DICE[i * 3] * 7, 50, 90)), .5, .9), 16.4 + i * .1, .24, -.5)
    for i in range(16): put(Y.pluck(scale[int(np.clip(5 + SM[i * 3] * 2, 0, 11))], 1.2), 17.7 + i * .1, .24, .5)
    put(Y.pad((45, 57, 60, 64), 4.8), 16.1, .14)
    # the question: a beat builds
    for i in range(20): tt = 21 + i * .25; i % 2 == 0 and put(Y.kick(), tt, .35); i > 7 and put(Y.hat(), tt + .125, .1, .3); i > 3 and put(Y.bass((45, 45, 48, 43)[i // 5 % 4] - 0, .22), tt, .3)
    put(Y.pluck(69), 22, .4, -.3); put(Y.pluck(76), 22.3, .4, .3)
    # act 3: a lullaby from the same data, then the door and the bell
    for i in range(18): put(Y.pluck(tone(CO[int(700 * i / 18)]), 1.8, .35), A3[0] + i * .25, .32, .3 * math.sin(i))
    put(Y.pad((45, 57, 60, 64), 4.6), A3[0], .14)
    ta, tr_ = t_of3(ARR), t_of3(RING[0]); [put(Y.wood(55 + (i % 2) * 3), ta - .2 + i * .24, .3, .6 - i * .1) for i in range(4)]
    for i in range(3): put(Y.bell(81), tr_ + i * .5, .19, .3); put(Y.bell(76), tr_ + i * .5 + .16, .15, .3)
    CHD = [(45, (60, 64, 69)), (41, (60, 65, 69)), (48, (60, 64, 67)), (43, (59, 62, 67))]
    for i, tt in enumerate(np.arange(tr_ + .02, 43.45, .125)):
        r, h = CHD[int((tt - tr_) // 2) % 4]; s = i % 16
        if s % 4 == 0: put(Y.kick(), tt, .45)
        if s in (0, 3, 6, 8, 11, 14): put(Y.bass(r - 5 + 5, .28), tt, .32)
        if s % 2: put(Y.hat(), tt, .09, .3)
        if s % 8 == 4: put(Y.snap(), tt, .2)
        if s in (0, 6, 12): put(Y.pad(h, .6), tt, .12)
        if s in (2, 5, 10, 13): put(Y.pluck(h[(i // 3) % 3] + 12, .8, .8), tt, .15, .4 * (-1) ** i)
    for i, n in enumerate((57, 60, 64, 69, 72, 76)): put(Y.pluck(n, 2.6, .7), 43.5 + i * .08, .32, -.5 + .2 * i)
    put(Y.pad((45, 57, 60, 64), 4), 43.5, .2); put(Y.bell(81), 44.2, .14)
    x = np.stack(O, 1)[:int(DUR * SR)]; x = x + sum(np.roll(x[:, ::-1], int(q * SR), 0) * g for q, g in ((.031, .1), (.053, .08), (.089, .05))); x = np.tanh(x * 1.5); x *= .89 / abs(x).max(); f = int(.8 * SR); x[-f:] *= np.linspace(1, 0, f)[:, None]
    wavfile.write(path, SR, (x * 32767).astype(np.int16))
    print([float(round(20 * np.log10(np.sqrt((x[int(a * SR):int((a + 2) * SR)] ** 2).mean()) + 1e-9), 1)) for a in range(0, 47, 2)])

if __name__ == "__main__":
    print("arrival", hm(ARR), "bell", [hm(i) for i in RING])
    if len(sys.argv) > 1:
        for t in map(float, sys.argv[1:]): frame(t); sf.write_to_png(f"/tmp/w_{t}.png")
        sys.exit()
    sound("/tmp/room.wav")
    p = subprocess.Popen(f"ffmpeg -y -loglevel error -f rawvideo -pix_fmt bgr0 -s {W}x{H} -r {FPS} -i - -i /tmp/room.wav -c:v libx264 -crf 20 -preset veryfast -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart -shortest docs/room-under-control.mp4".split(), stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): frame(i / FPS); sf.flush(); p.stdin.write(bytes(sf.get_data()))
    p.stdin.close(); p.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "5", "-t", "10.5", "-i", "docs/room-under-control.mp4", "-vf", "fps=12,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=80[p];[b][p]paletteuse=dither=none", "docs/room-under-control.gif"])
