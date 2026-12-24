# Room Under Control

[![tests](https://github.com/Muat01/room-under-control/actions/workflows/tests.yml/badge.svg)](https://github.com/Muat01/room-under-control/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C98A.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org)

**What happens when you put a factory control chart in a real room?** It raises the alarm in 97% of the minutes when nobody is there. This project shows why with real sensor data, builds a rule that works better, and gives you the ESP32 code and dashboard to try it in your own room.

![The textbook chart on a quiet night](docs/room-under-control.gif)

- **Replay the real office:** https://muat01.github.io/room-under-control/ (English · العربية · Bahasa Indonesia)
- **Watch the video with sound:** [docs/room-under-control.mp4](docs/room-under-control.mp4) (48 s). The melody is the room's own CO2.

## The data are real

One office in Mons, Belgium: temperature, humidity and CO2 every minute for about 14 days in February 2015, and a label for when someone was in the room. It was published by Candanedo and Feldheim ([2016](https://doi.org/10.1016/j.enbuild.2015.11.071)); see [data/office/SOURCE.md](data/office/SOURCE.md).

I learned every limit on 4 to 10 February and tested on the other days: 9 arrivals in a room that had been empty for an hour, and about 135 quiet hours. "Quiet" means nobody for at least two hours.

## Results

![Three methods on the test days](docs/methods.png)

| CO2, test days | New alarm after an arrival | Median delay | Minutes signalling in a quiet room |
|---|---:|---:|---:|
| Textbook individuals chart (mean ± 3σ) | 0 of 9 | – | 97.3% |
| AR(1) residual chart (the usual cure) | 4 of 9 | 13.5 min | 21.2% |
| **Rise rule (this project)** | **7 of 9** | **9 min** | **4.7%** |

An arrival counts only if a **new** alarm starts within an hour. An alarm that never stops catches nothing.

### Why the textbook chart fails

It assumes that each reading is independent of the one before. Then ± 3σ is crossed about 0.27% of the time, and a test in this repository confirms it on independent numbers. A room is not like that: from one minute to the next, CO2 in a quiet room has a correlation of 0.98. The minute-to-minute change is tiny, so the limits are only 16 ppm apart, and the slow drift of a normal night walks straight out of them.

### The rule

> Alarm when the **median of the last 10 minutes** is more than **21 ppm** above the **median of the 10 minutes before**.

- A **difference** ignores slow drift.
- A **median** ignores sensor glitches. In this data CO2 once jumped by 746 ppm in one minute in an empty room.
- The window and the limit come from the learning week: the shortest window where the largest rise in a quiet room is smaller than the smallest rise after an arrival.

### Which sensor should you buy?

The same procedure on each sensor, on the test days:

| Sensor | Arrivals caught | Alarms in a quiet room |
|---|---:|---:|
| CO2 | 7 of 9 | 11 |
| Humidity | 8 of 9 | 15 |
| Temperature | no usable limit | – |

Humidity did surprisingly well, and it comes with a cheap DHT22. This was a dry, heated office in winter, so do not expect the same in a humid climate. That is a good question for your own room.

### Where it fails

![A good day and a bad night](docs/days.png)

- It rang **11 times in 132 quiet hours**, and 7 of those were in one night (17 to 18 February), when CO2 stayed near 1,500 ppm with nobody in the room. The data do not say why.
- It rang 7 more times in the first two hours after people left. I count those apart, because the air is still settling.
- It missed 2 of 9 arrivals because the alarm was already sounding.

## Try it in your room

**1. Without any hardware**, let a program play the sensor:

```bash
git clone https://github.com/Muat01/room-under-control.git
cd room-under-control
pip install -r requirements.txt
python server.py --data demo_room      # open http://localhost:8000
python pretend_sensor.py --fast        # in a second terminal
```

**2. With a board.** You need an ESP32, a DHT22 (temperature and humidity) and, if you can, an SCD41 (CO2).

| Part | Pin | ESP32 |
|---|---|---|
| DHT22 | VCC, GND, DATA | 3V3, GND, GPIO 4 (10 kΩ from DATA to 3V3 if the module has no resistor) |
| SCD41 | VCC, GND, SDA, SCL | 3V3, GND, GPIO 21, GPIO 22 |

1. Install [MicroPython for ESP32](https://micropython.org/download/ESP32_GENERIC/).
2. Copy `esp32/config_example.py` to `esp32/config.py` and fill in your Wi-Fi and the address of your computer. Git ignores that file.
3. Copy `config.py` and `main.py` to the board, for example with [Thonny](https://thonny.org).
4. Run `python server.py` and open the dashboard.

**3. Teach it your room.** Press *I came in* and *I left* on the dashboard for a few days, then run `python my_room.py`. It learns your own limits, and tells you if a sensor cannot tell an arrival from an empty room. Until then the dashboard uses the office limits.

> The board code passes its tests, and its decoding and buffering ran on MicroPython 1.29. **It has not yet run on a physical ESP32.** The server has no password: use it on your home network only.

## Limitations

- **One room, nine test arrivals.** 7 of 9 is a promising count, not a precise rate.
- **I compared several rules while building this**, and I saw test results before I settled on medians and on the strict definition of a caught arrival. Only new data, such as yours, can confirm the numbers.
- The labels come from photos, so they can be a minute or so off.
- The original data also hold light, which I left out: a lamp tells you directly that someone is there.

## Reproduce

```bash
pip install -r requirements-dev.txt
python -m pytest            # 14 tests; one recomputes the table above
python study.py             # results/
python make_figures.py      # figures
python web/build.py         # docs/index.html
python make_video.py        # video and GIF (needs ffmpeg)
```

```
roomspc/   loading, the two textbook charts, the rise rule, learning
esp32/     MicroPython for the board           server.py   home server and live dashboard
my_room.py learns your room's limits           web/        dashboard sources
```

## License

Code: MIT · Muatasem Hadi, MEng candidate in Industrial Engineering, Telkom University. The office data belong to their authors; please cite them.
