"""docs/index.html: the demo (real office days inside) and, when server.py serves it, the live dashboard."""
import json, sys
from pathlib import Path
W = Path(__file__).parent; S = W / "src"; sys.path.insert(0, str(W.parent))
from roomspc import load, OFFICE, textbook_chart
out = json.loads((W.parent / "results" / "summary.json").read_text())
tr = load(OFFICE["days_2_feb04"])
d = load(OFFICE["days_3_feb11"]).loc["2015-02-11 20:00":"2015-02-17 23:59"]
data = dict(start=str(d.index[0]), co2=[round(float(v)) for v in d.co2], humidity=[round(float(v), 1) for v in d.humidity], temperature=[round(float(v), 1) for v in d.temperature],
            occupied="".join(map(str, d.occupied)), learned=out["learned"], chart={c: [round(float(v), 4) for v in textbook_chart(tr, c)] for c in ("co2", "humidity", "temperature")})
rd = lambda p: p.read_text(encoding="utf-8")
h = rd(S / "page.html")
for t, x in dict(FONTS=rd(S / "fonts.css"), STYLE=rd(S / "style.css"), DATA="const OFFICE=" + json.dumps(data, separators=(",", ":")) + ";", DETECT=rd(W / "detect.js"), APP=rd(S / "app.js")).items():
    h = h.replace(f"/*{t}*/", x, 1)
(W.parent / "docs" / "index.html").write_text(h, encoding="utf-8")
