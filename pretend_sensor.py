"""No hardware yet? This plays the ESP32: it sends a real office day to server.py, 60 times faster than life.
python server.py --data /tmp/demo        and in a second terminal:  python pretend_sensor.py"""
import argparse, json, time, urllib.request
from roomspc import load, OFFICE
a = argparse.ArgumentParser(); a.add_argument("--server", default="http://localhost:8000"); a.add_argument("--day", default="2015-02-12"); a.add_argument("--fast", action="store_true", help="send the whole day at once"); a = a.parse_args()
d = load(OFFICE["days_3_feb11"]).loc[a.day]
def send(items):
    r = urllib.request.Request(a.server + "/api/readings", json.dumps(items).encode(), {"Content-Type": "application/json"}); return json.load(urllib.request.urlopen(r, timeout=10))
items = [dict(temperature=float(r.temperature), humidity=float(r.humidity), co2=float(r.co2)) for r in d.itertuples()]
if a.fast:
    for i in range(0, len(items), 400): send([dict(r, age_s=60 * (len(items) - 1 - i - j)) for j, r in enumerate(items[i:i + 400])])
else:
    for r in items: send([r]); time.sleep(1)
print("sent", len(items), "readings")
