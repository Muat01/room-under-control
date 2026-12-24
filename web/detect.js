/* Port of roomspc/detect.py: rise(t) = median of the last w minutes - median of the w before. Checked by web/parity.js. */
(function (root) {
  const med = (a) => { const s = a.slice().sort((x, y) => x - y), n = s.length; return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2; };
  function rise(x, w) { return x.map((_, i) => i < 2 * w - 1 ? 0 : med(x.slice(i + 1 - w, i + 1)) - med(x.slice(i + 1 - 2 * w, i + 1 - w))); }
  function alarms(sig, gap = 30) { const o = []; let last = -1e9; sig.forEach((s, i) => { if (s) { if (i - last > gap) o.push(i); last = i; } }); return o; }
  const E = { rise, alarms }; if (typeof module !== "undefined") module.exports = E; else root.Detect = E;
})(this);
