"""MicroPython for ESP32. Reads a DHT22 and/or an SCD41 once a minute and posts to server.py.
Keeps up to 6 hours of readings if the Wi-Fi or the server is away."""
import time
import json

SCD = 0x62


def crc8(b):
    c = 0xFF
    for x in b:
        c ^= x
        for _ in range(8):
            c = ((c << 1) ^ 0x31) & 0xFF if c & 0x80 else (c << 1) & 0xFF
    return c


def decode_scd41(b):
    """9 bytes -> (CO2 ppm, temperature C, humidity %). Raises ValueError on a bad checksum."""
    v = []
    for i in (0, 3, 6):
        if crc8(b[i:i + 2]) != b[i + 2]:
            raise ValueError("SCD41 checksum")
        v.append(b[i] << 8 | b[i + 1])
    return v[0], -45 + 175 * v[1] / 65535, 100 * v[2] / 65535


class Buffer:
    """Unsent readings. Ages are sent instead of clock times, so the board needs no clock."""
    def __init__(self, size=360):
        self.size, self.items = size, []

    def add(self, now, reading):
        self.items.append((now, reading))
        self.items = self.items[-self.size:]

    def payload(self, now, diff, n=60):
        out = []
        for t, r in self.items[:n]:
            r = dict(r)
            r["age_s"] = diff(now, t) // 1000
            out.append(r)
        return out

    def sent(self, n):
        self.items = self.items[n:]


def run():
    import network
    import machine
    import requests
    import config
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    i2c = machine.I2C(0, sda=machine.Pin(config.SDA), scl=machine.Pin(config.SCL), freq=100000)
    has_co2 = SCD in i2c.scan()
    if has_co2:
        try:
            i2c.writeto(SCD, b"\x21\xb1")             # start periodic measurement (a new value every 5 s)
        except OSError:
            pass                                      # already running after a soft reset
    sensor = None
    if config.DHT_PIN is not None:
        import dht
        sensor = dht.DHT22(machine.Pin(config.DHT_PIN))
    buf = Buffer()
    time.sleep(6)
    while True:
        started, r = time.ticks_ms(), {}
        if sensor:
            try:
                sensor.measure()
                r["temperature"], r["humidity"] = sensor.temperature(), sensor.humidity()
            except OSError as e:
                print("DHT22", e)
        if has_co2:
            try:
                i2c.writeto(SCD, b"\xec\x05")
                time.sleep_ms(2)
                c, t, h = decode_scd41(i2c.readfrom(SCD, 9))
                r["co2"] = c
                if "temperature" not in r:
                    r["temperature"], r["humidity"] = round(t, 2), round(h, 2)
            except (OSError, ValueError) as e:
                print("SCD41", e)
        if r:
            buf.add(started, r)
        try:
            if not wlan.isconnected():
                wlan.connect(config.WIFI_NAME, config.WIFI_PASSWORD)
                for _ in range(20):
                    if wlan.isconnected():
                        break
                    time.sleep(.5)
            batch = buf.payload(time.ticks_ms(), time.ticks_diff)
            if batch and wlan.isconnected():
                a = requests.post(config.SERVER + "/api/readings", data=json.dumps(batch), headers={"Content-Type": "application/json"}, timeout=10)
                if a.status_code == 200:
                    buf.sent(len(batch))
                a.close()
        except OSError as e:
            print("network", e)
            wlan.disconnect()
        time.sleep_ms(max(0, 60000 - time.ticks_diff(time.ticks_ms(), started)))


if __name__ == "__main__":
    run()
