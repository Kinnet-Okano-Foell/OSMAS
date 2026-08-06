# OSMAS — Outdoor Safety Monitoring & Alert System

A distributed motion-sensing safety alert system built around ESP32 microcontrollers, PIR sensors, and MQTT messaging, aggregated on a Raspberry Pi, with a self-hosted push-notification channel over a private VPN.

Full architecture and design rationale: [`docs/DESIGN.md`](docs/DESIGN.md)

<!-- FILL IN: hero image of the mounted garage node once installed -->
<!-- <img src="docs/images/garage-node.jpg" width="500" alt="Garage node mounted" /> -->

## Motivation

Built to support an eldercare need in my household — detecting outdoor movement around specific zones of the property so household members can be alerted regardless of whether they're near the house or away from it. The original design called for two sensing zones across two hardware tiers; this build deliberately started with a single mains-powered node to validate the full sensing-to-alert pipeline before adding hardware complexity like battery power and deep sleep.

## Hardware / Bill of Materials

| Component | Qty | Approx. Cost | Notes |
|---|---|---|---|
| ESP32-DevKitC / WROOM-32 | FILL IN | FILL IN | Node 2 |
| HC-SR501 PIR sensor | FILL IN | FILL IN | Node 2 |
| Raspberry Pi 5 | 1 | Already owned | Runs Mosquitto, aggregator, ntfy, Pi-hole, Tailscale |
| FILL IN — alarm panel components (buzzer, LEDs, resistors) | FILL IN | FILL IN | |
| FILL IN — enclosure filament | FILL IN | FILL IN | See Acknowledgements |

**Estimated total cost:** FILL IN

## Getting Started

### Prerequisites

- An ESP32 dev board (ESP32-DevKitC / WROOM-32 or similar) and an HC-SR501 PIR sensor
- A Raspberry Pi (or any always-on Linux machine) to run the broker and aggregator
- Arduino IDE or PlatformIO, with ESP32 board support installed
- Python 3.7 or newer, with `pip` (comes pre-installed on Python 2.7.9+ and Python 3.4+)
- [Tailscale](https://tailscale.com) (or another VPN) to keep push notifications on a private network rather than routing them through a third-party push service

### Installation

**Firmware (ESP32)**
```bash
# Install the PubSubClient library via Library Manager, or in platformio.ini:
lib_deps = knolleary/PubSubClient@^2.8
```

**Wiring (Node 2)**

| HC-SR501 pin | ESP32 pin | Notes |
|---|---|---|
| VCC | VIN | 5V, not 3V3 |
| GND | GND | Common ground |
| OUT | GPIO32 | Digital input |

Copy `firmware/node2/config.h.example` to `config.h` and fill in your WiFi SSID/password and broker IP. This file is gitignored and should never be committed. Flash `firmware/node2`.

**Broker (Raspberry Pi)**
```bash
sudo apt install -y mosquitto mosquitto-clients
```
Add to `/etc/mosquitto/conf.d/local.conf`:
```
listener 1883
allow_anonymous true
```
```bash
sudo systemctl restart mosquitto
```

**Aggregator (Raspberry Pi)**
```bash
cd aggregator
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Push notifications (self-hosted ntfy)**
```bash
sudo apt install -y ntfy
```
Set `listen-http` in `/etc/ntfy/server.yml` to an unprivileged port (e.g. `:2586`), then:
```bash
sudo systemctl enable ntfy --now
```
Subscribe from the ntfy app, pointing "server" at your Pi's Tailscale address.

## Usage/Examples

Run the aggregator:
```bash
python3 aggregator.py
```
```
[2026-08-02T14:06:48-07:00] Connected to Broker, subscribing to OSMAS/+/PIR
[2026-08-02T14:07:03-07:00] OSMAS/Node2/PIR: Motion detected at Node 2
[2026-08-02T14:07:03-07:00] Published alert: Node2: Low
```

Watch alerts directly on the broker:
```bash
mosquitto_sub -h localhost -t OSMAS/AlertPanel/Trigger
```

Query logged events:
```bash
sqlite3 aggregator/osmas_events.db "SELECT * FROM events ORDER BY id DESC LIMIT 5;"
```

A motion event at the garage node triggers, in order: an MQTT publish from the ESP32, a logged row in SQLite with a local time zone timestamp, a re-published alert on `OSMAS/AlertPanel/Trigger`, and a push notification reading "Motion detected: Garage (Low urgency)" delivered to any subscribed device over Tailscale.

<!-- FILL IN: side-by-side gallery once photos are ready -->
<!--
<p float="left">
  <img src="docs/images/garage-node.jpg" width="250" alt="Garage node mounted" />
  <img src="docs/images/breadboard.jpg" width="250" alt="Breadboard prototype" />
  <img src="docs/images/notification.png" width="250" alt="Push notification" />
</p>
-->

## Roadmap

- [x] Local, network-independent alarm panel (buzzer + LED), subscribing to `OSMAS/AlertPanel/Trigger`
- [x] Finish remixing the ESP32 enclosure to fit Node 2's board (see Acknowledgements) and finish/test the custom HC-SR501 angle restrictor; publish both under `/hardware/` once validated
- [x] Field testing and PIR sensitivity/debounce tuning
- [ ] Node 1 (driveway gate): battery-powered, deep-sleep node
- [ ] Low-quiescent LDO upgrade for battery nodes, pending real battery-life measurements
- [ ] PETG weatherproof enclosure redesign

## Questions?

Email: kinnet.okanofoell@gmail.com
LinkedIn: [linkedin.com/kinnet-okano-foell](https://www.linkedin.com/in/kinnet-okano-foell)

## Acknowledgements

- ["Gehäuse/case für ESP32- und ESP8266-Boards, Raspberry Pi Zero, Raspberry Pi pico, ESP32-CAM, diverse Sensoren und Displays"](https://www.thingiverse.com/thing:4738646) by [MatziK](https://www.thingiverse.com/MatziK), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Node 2's enclosure is a remix of this design, modified to fit the specific ESP32 board used here. Remixed files (once published — see Roadmap) will be released under the same CC BY-NC-SA 4.0 license, as required by its ShareAlike terms.
- [PubSubClient](https://github.com/knolleary/pubsubclient) — MQTT client library for the ESP32 firmware
- [Eclipse Mosquitto](https://mosquitto.org/) — MQTT broker
- [paho-mqtt](https://github.com/eclipse-paho/paho.mqtt.python) — MQTT client library for the Python aggregator
- [ntfy](https://ntfy.sh) — self-hosted push notification service
- [Tailscale](https://tailscale.com) — private networking for remote alerts