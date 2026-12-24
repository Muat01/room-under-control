/* The browser detector must equal the Python one. tests/test_room.py writes the input and reads the answer. */
const D = require("./detect.js"), i = JSON.parse(require("fs").readFileSync(0, "utf8")), r = D.rise(i.x, i.w);
console.log(JSON.stringify({ rise: r, alarms: D.alarms(r.map((v) => v > i.limit)) }));
