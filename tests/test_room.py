import json, subprocess, sys, threading, urllib.request, urllib.error
from datetime import datetime
from http.server import ThreadingHTTPServer
from pathlib import Path
import numpy as np, pandas as pd, pytest
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "esp32")]
from roomspc import *
import main as board, my_room, server, study
TRAIN = load(OFFICE["days_2_feb04"])


def test_data_is_complete():
    assert [len(load(p)) for p in OFFICE.values()] == [2665, 8143, 9752]
    assert not any(load(p).isna().any().any() for p in OFFICE.values())


def test_rise_ignores_a_glitch_but_sees_a_step():
    x = np.full(60, 500.); x[30] = 1200
    assert rise(x, 5).max() == 0
    x = np.r_[np.full(30, 500.), np.full(30, 560.)]
    assert rise(x, 5).max() == 60 and np.argmax(rise(x, 5) > 20) == 32


def test_learning_never_uses_test_days_and_finds_a_gap():
    L = learn(TRAIN, "co2")
    assert L["window"] == 10 and L["quiet_max"] < L["limit"] < L["arrival_min"]
    assert learn(TRAIN, "temperature") is None


def test_live_detector_equals_batch():
    L, x = learn(TRAIN, "co2"), TRAIN.co2.to_numpy()[:3000]
    d = RiseDetector(L["window"], L["limit"])
    assert np.allclose([d.push(v)[0] for v in x], rise(x, L["window"]))


def test_browser_detector_equals_python():
    L, x = learn(TRAIN, "co2"), TRAIN.co2.to_numpy()[2000:4000]
    out = json.loads(subprocess.run(["node", ROOT / "web/parity.js"], input=json.dumps(dict(x=list(x), w=L["window"], limit=L["limit"])), capture_output=True, text=True, check=True).stdout)
    assert np.allclose(out["rise"], rise(x, L["window"])) and out["alarms"] == alarms(rise(x, L["window"]) > L["limit"])


def test_alarms_merge():
    s = np.zeros(200, bool); s[[5, 6, 30, 100]] = True
    assert alarms(s) == [5, 100] and alarms(np.zeros(5, bool)) == []


def test_textbook_chart_is_right_on_independent_data():
    """The chart is not broken: on independent noise it signals about 0.27% of the time."""
    x = np.random.default_rng(0).normal(20, 1, 200_000)
    d = pd.DataFrame(dict(x=x, empty_min=9999))
    m, s = textbook_chart(d, "x")
    assert .001 < np.mean(np.abs(x - m) > 3 * s) < .005


def test_published_numbers(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "R", tmp_path)
    T, _ = study.main()
    pd.testing.assert_frame_equal(pd.read_csv(tmp_path / "detectors.csv"), pd.read_csv(ROOT / "results/detectors.csv"))
    r = T[(T.channel == "co2") & (T.method == "rise") & (T.days == "test")].iloc[0]
    assert (r.arrivals, r.detected, r.median_delay_min, r.alarms_empty) == (9, 7, 9, 11)


# --- the board -------------------------------------------------------------------------------------------------------
def test_scd41_decoding_and_checksum():
    assert board.crc8(b"\xbe\xef") == 0x92                       # Sensirion's published check value
    w = lambda v: bytes([v >> 8, v & 255, board.crc8(bytes([v >> 8, v & 255]))])
    c, t, h = board.decode_scd41(w(500) + w(0x6667) + w(0x5EB9))  # the datasheet example: 500 ppm, 25 C, 37 %
    assert c == 500 and abs(t - 25) < .01 and abs(h - 37) < .01
    with pytest.raises(ValueError):
        board.decode_scd41(b"\x01\xf4\x00" + w(1) + w(1))


def test_board_buffer_keeps_order_and_age():
    b = board.Buffer(size=3)
    for i in range(5): b.add(i * 60000, {"co2": i})
    p = b.payload(5 * 60000, lambda a, c: a - c)
    assert [r["co2"] for r in p] == [2, 3, 4] and [r["age_s"] for r in p] == [180, 120, 60]
    b.sent(2); assert len(b.items) == 1


# --- the server ------------------------------------------------------------------------------------------------------
@pytest.fixture
def site(tmp_path):
    s = ThreadingHTTPServer(("127.0.0.1", 0), server.handler(server.Store(tmp_path)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}", tmp_path
    s.shutdown(); s.server_close()

def post(u, body, kind="application/json"):
    try: return urllib.request.urlopen(urllib.request.Request(u, json.dumps(body).encode(), {"Content-Type": kind})).status
    except urllib.error.HTTPError as e: return e.code

def test_server_round_trip(site):
    u, _ = site
    assert post(u + "/api/readings", [dict(temperature=25, humidity=60, co2=700, age_s=60), dict(temperature=999)]) == 200
    assert post(u + "/api/event", {"event": "in"}) == 200
    s = json.load(urllib.request.urlopen(u + "/api/state"))
    assert len(s["readings"]) == 1 and s["readings"][0]["co2"] == "700.0" and s["events"][0]["event"] == "in"
    assert b"Room Under Control" in urllib.request.urlopen(u + "/").read()

def test_server_refuses_bad_input(site):
    u, _ = site
    assert post(u + "/api/event", {"event": "=cmd()"}) == 400
    assert post(u + "/api/readings", "hello") == 400 and post(u + "/api/readings", [1]) == 400
    assert post(u + "/api/readings", [], kind="text/plain") == 415
    assert post(u + "/nothing", {}) == 404
    with pytest.raises(urllib.error.HTTPError): urllib.request.urlopen(u + "/../server.py")

def test_learning_your_own_room(tmp_path):
    d = TRAIN.reset_index()
    d.rename(columns={"index": "time"})[["time", "temperature", "humidity", "co2"]].to_csv(tmp_path / "log.csv", index=False)
    e = d[d.occupied.diff().fillna(1) != 0]
    pd.DataFrame(dict(time=e.time, event=np.where(e.occupied == 1, "in", "out"))).to_csv(tmp_path / "events.csv", index=False)
    my_room.main(tmp_path)
    assert json.loads((tmp_path / "learned.json").read_text())["co2"] == learn(TRAIN, "co2")


def test_page_is_built_from_current_sources():
    p = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    assert all((ROOT / "web" / f).read_text(encoding="utf-8") in p for f in ("detect.js", "src/app.js", "src/style.css"))
