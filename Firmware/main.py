"""
GPIO pinout:
34: B-JW01
35: A-JW01
13: Data-HX711
12: Clock-HX711
23: BL-LCD
22: CS-LCD
21: SDA-LCD and SDA-DHT20
19: SCL-LCD and SCL-DHT20
18: DC-LCD
5: RES-LCD
17: Switch1 (other side to GND)
16: Switch2 (other side to GND)
4: A-Rotary
2: B-Rotary
15: Switch-Rotary (other side to GND)
"""

import time
import network
import ujson
from machine import I2C, Pin, SPI, UART
from umqtt.simple import MQTTClient

from dht20 import DHT20
from hx711_gpio import HX711

# Optional local driver wrappers.
from JW01 import JW01


# ------------------------------
# User configuration
# ------------------------------
WIFI_SSID = "YOUR_WIFI_SSID"
WIFI_PASSWORD = "YOUR_WIFI_PASSWORD"

MQTT_BROKER = "192.168.1.100"
MQTT_PORT = 1883
MQTT_USER = None
MQTT_PASSWORD = None
MQTT_CLIENT_ID = "bed-sensor"
MQTT_BASE_TOPIC = b"home/bed_sensor"

PUBLISH_INTERVAL_S = 5

# HX711 calibration values, tune these for your load cells.
HX711_SCALE = 1000.0
HX711_OFFSET = 0.0


def connect_wifi(ssid, password, timeout_s=20):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if wlan.isconnected():
        return wlan

    wlan.connect(ssid, password)
    start = time.ticks_ms()
    while not wlan.isconnected():
        if time.ticks_diff(time.ticks_ms(), start) > timeout_s * 1000:
            raise RuntimeError("Wi-Fi connection timeout")
        time.sleep_ms(250)

    print("Wi-Fi connected:", wlan.ifconfig())
    return wlan


def connect_mqtt():
    client = MQTTClient(
        client_id=MQTT_CLIENT_ID,
        server=MQTT_BROKER,
        port=MQTT_PORT,
        user=MQTT_USER,
        password=MQTT_PASSWORD,
        keepalive=30,
    )
    client.connect()
    print("MQTT connected to", MQTT_BROKER)
    return client


def try_init_display():
    try:
        import st7735
    except Exception as exc:
        print("Display import failed:", exc)
        return None

    spi = SPI(1, baudrate=20_000_000, polarity=0, phase=0, sck=Pin(19), mosi=Pin(21))

    # Constructor signatures differ between ST7735 drivers, so try common ones.
    attempts = [
        lambda: st7735.ST7735(spi, 160, 128, reset=Pin(5), cs=Pin(22), dc=Pin(18), backlight=Pin(23), rotation=1),
        lambda: st7735.ST7735(spi, reset=Pin(5), cs=Pin(22), dc=Pin(18), backlight=Pin(23)),
        lambda: st7735.ST7735(spi, rst=Pin(5), cs=Pin(22), dc=Pin(18), bl=Pin(23)),
    ]

    for build in attempts:
        try:
            display = build()
            print("Display initialized")
            return display
        except Exception:
            pass

    print("Display init failed; using serial output only")
    return None


def render_lines(display, lines):
    if display is None:
        for line in lines:
            print(line)
        return

    # Most ST7735 Python drivers expose fill/text.
    if hasattr(display, "fill") and hasattr(display, "text"):
        display.fill(0)
        y = 0
        for line in lines:
            display.text(line[:20], 0, y, 0xFFFF)
            y += 12
        return

    # Fallback if this specific driver API differs.
    for line in lines:
        print(line)


def read_co2_ppm(sensor):
    # JW01.measure() can block forever when no frame arrives.
    # Use UART directly with a short timeout for a responsive loop.
    uart = sensor.uart
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < 800:
        data = uart.read()
        if not data or len(data) < 6:
            time.sleep_ms(50)
            continue

        for i in range(len(data) - 5):
            frame = data[i:i + 6]
            if frame[0] != sensor.ADDR:
                continue
            if (sum(frame[:5]) & 0xFF) != frame[5]:
                continue
            return frame[1] * 256 + frame[2]

    raise RuntimeError("No JW01 CO2 frame")


def safe_read_sensors(dht, co2_sensor, hx):
    readings = {
        "temperature_c": None,
        "humidity_pct": None,
        "co2_ppm": None,
        "bed_raw": None,
    }

    try:
        d = dht.measurements
        readings["temperature_c"] = round(d["t"], 2)
        readings["humidity_pct"] = round(d["rh"], 2)
    except Exception as exc:
        print("DHT20 read failed:", exc)

    try:
        readings["co2_ppm"] = int(read_co2_ppm(co2_sensor))
    except Exception as exc:
        print("JW01 read failed:", exc)

    try:
        readings["bed_raw"] = round(hx.get_value(), 2)
    except Exception as exc:
        print("HX711 read failed:", exc)

    return readings


def publish_readings(client, readings):
    payload = ujson.dumps(readings).encode("utf-8")
    client.publish(MQTT_BASE_TOPIC + b"/state", payload)

    # Also publish per-sensor topics for easier Home Assistant discovery templates.
    if readings["temperature_c"] is not None:
        client.publish(MQTT_BASE_TOPIC + b"/temperature_c", str(readings["temperature_c"]).encode("utf-8"))
    if readings["humidity_pct"] is not None:
        client.publish(MQTT_BASE_TOPIC + b"/humidity_pct", str(readings["humidity_pct"]).encode("utf-8"))
    if readings["co2_ppm"] is not None:
        client.publish(MQTT_BASE_TOPIC + b"/co2_ppm", str(readings["co2_ppm"]).encode("utf-8"))
    if readings["bed_raw"] is not None:
        client.publish(MQTT_BASE_TOPIC + b"/bed_raw", str(readings["bed_raw"]).encode("utf-8"))


def main():
    # Sensors
    i2c = I2C(0, scl=Pin(19), sda=Pin(21), freq=400000)
    dht = DHT20(0x38, i2c)

    uart = UART(1, baudrate=JW01.BAUDRATE, tx=Pin(35), rx=Pin(34), bits=JW01.BITS, parity=JW01.PARITY, stop=JW01.STOP)
    co2_sensor = JW01(uart)

    hx = HX711(clock=Pin(12, Pin.OUT), data=Pin(13, Pin.IN), gain=128)
    hx.set_scale(HX711_SCALE)
    hx.set_offset(HX711_OFFSET)
    try:
        hx.tare(10)
    except Exception as exc:
        print("HX711 tare skipped:", exc)

    display = try_init_display()

    # Network + MQTT
    connect_wifi(WIFI_SSID, WIFI_PASSWORD)
    mqtt = connect_mqtt()

    while True:
        readings = safe_read_sensors(dht, co2_sensor, hx)

        lines = [
            "Temp: {} C".format(readings["temperature_c"]),
            "Hum:  {} %".format(readings["humidity_pct"]),
            "CO2:  {} ppm".format(readings["co2_ppm"]),
            "Bed:  {}".format(readings["bed_raw"]),
        ]
        render_lines(display, lines)

        try:
            publish_readings(mqtt, readings)
            print("MQTT published")
        except Exception as exc:
            print("MQTT publish failed:", exc)
            try:
                mqtt = connect_mqtt()
            except Exception as reconnect_exc:
                print("MQTT reconnect failed:", reconnect_exc)

        time.sleep(PUBLISH_INTERVAL_S)


main()
