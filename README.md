# OSMAS — Outdoor Safety Monitoring & Alert System

A distributed motion-sensing safety alert system built around ESP32 microcontrollers, PIR sensors, and MQTT messaging, aggregated on a Raspberry Pi, with self-hosted push notifications and remote arm/disarm control over a private VPN.

Full architecture and design rationale: [`docs/DESIGN.md`](docs/DESIGN.md)

<img src="docs/images/OSMAS-Garage-Node.jpg" width="500" alt="Garage node mounted" />

## Motivation

Built to support an eldercare need in my household — detecting outdoor movement around specific zones of the property so household members can be alerted regardless of whether they're near the house or away from it. The original design called for two sensing zones across two hardware tiers; this build deliberately started with a single mains-powered node to validate the full sensing-to-alert pipeline before adding hardware complexity like battery power and deep sleep.

## Hardware / Bill of Materials

| Component | Qty | Approx. Cost | Notes |
|---|---|---|---|
| [ESP32-DevKitC / WROOM-32](https://www.amazon.com/dp/B0D8T53CQ5) | 1 | $5.66 | Node 2. Pack of 3 cost $16.99; only 1 board used |
| [HC-SR501 PIR Sensor](https://www.amazon.com/dp/B07KBWVJMP) | 1 | $1.90 | Node 2. Pack of 5 cost $9.49; only 1 sensor used |
| Raspberry Pi 5 | 1 | Already owned | Runs Mosquitto, aggregator, ntfy, Pi-hole, Tailscale |
| Enclosure filament | 43.08 g | $0.85 | Printed on a Bambu Lab P1S |
| [Female-to-Female breadboard jumper cables](https://www.amazon.com/dp/B0BRTKTV64) | 3 | $0.12 | Node 2. Pack of 40 cost $4.59; only 3 cables used |
| Miscellaneous hardware | 10 screws (varying types/sizes), 5 nuts (varying sizes) | $0.35 | Node 2 + Mount |

**Estimated total cost:** $8.88

## Getting Started

### Prerequisites

- An ESP32 dev board (ESP32-DevKitC / WROOM-32 or similar) and an HC-SR501 PIR sensor
- A Raspberry Pi (or any always-on Linux machine) to run the broker and aggregator
- Arduino IDE or PlatformIO, with ESP32 board support installed
- Python 3.7 or newer, with `pip` (comes pre-installed on Python 2.7.9+ and Python 3.4+)
- [Tailscale](https://tailscale.com) (or another VPN) to keep push notifications and remote control on a private network rather than routing them through a third-party service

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
| OUT | GPIO27 | Digital input |

Copy `firmware/node2/include/config.h.example` to `config.h` in the same folder and fill in your WiFi SSID/password and broker IP. Flash `firmware/node2`.  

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
python3 aggregator.py
```

**Push notifications and remote control (self-hosted ntfy)**
```bash
sudo apt install -y ntfy
```
Set `listen-http` in `/etc/ntfy/server.yml` to an unprivileged port (e.g. `:2586`), then:
```bash
sudo systemctl enable ntfy --now
```
Subscribe from the ntfy app, pointing "server" at your Pi's Tailscale address, to all three topics used by this system:
- `osmas-alerts` — motion notifications
- `osmas-control` — send "arm" or "disarm" here to remotely enable/disable Node 2
- `osmas-status` — confirmations ("System armed" / "System disarmed") in response to control commands

## Usage/Examples

Run the aggregator:
```bash
python3 aggregator.py
```
```
[2026-08-02T14:06:48-07:00] Connected to Broker, subscribing to OSMAS/+/PIR
[2026-08-02T14:07:03-07:00] OSMAS/Node2/PIR: Motion detected at Node 2
[2026-08-02T14:07:03-07:00] Sent alert for Node2 (Low urgency)
```

A motion event at the garage node, while armed, triggers, in order: an MQTT publish from the ESP32, a logged row in SQLite with a local time zone timestamp, and a push notification reading "Motion detected: Garage (Low urgency)" delivered to any subscribed device over Tailscale.

**Arming/disarming remotely**

Send a message to the `osmas-control` ntfy topic:
```bash
curl http://<pi-tailscale-ip>:2586/osmas-control -d "arm"
```
Node 2 subscribes to this in real time and gates its own PIR check accordingly, motion is silently ignored while disarmed. A confirmation ("System armed") arrives on `osmas-status`. Node 2 always boots disarmed regardless of its state before a reboot, and announces its boot-time state over serial, so a disarmed-after-power-loss state is never silent.

**Motion alert** — a real trigger, delivered as a push notification
<img src="docs/images/OSMAS-Alerts.jpg" width="500" alt="Motion alert notification" />

**Remote control** — sending "arm" or "disarm" to the control topic
<img src="docs/images/OSMAS-Control.jpg" width="500" alt="Arm/disarm command sent" />

**Status confirmation** — the system confirming the command took effect
<img src="docs/images/OSMAS-Status.jpg" width="500" alt="Arm/disarm confirmation" />

Query logged events:
```bash
sqlite3 aggregator/osmas_events.db "SELECT * FROM events ORDER BY id DESC LIMIT 5;"
```

## Roadmap

- [x] Remote arm/disarm control system over self-hosted ntfy, replacing an earlier planned physical alarm panel (see `docs/DESIGN.md` for the tradeoff this involved)
- [x] Remix the ESP32 enclosure to fit Node 2's board and finish/test a custom HC-SR501 angle restrictor (see Acknowledgements); published under `/hardware`
- [x] Field testing and PIR sensitivity/debounce tuning
- [ ] Node 1 (driveway gate): battery-powered, deep-sleep node
- [ ] Low-quiescent LDO upgrade for battery nodes, pending real battery-life measurements
- [ ] PETG weatherproof enclosure redesign

## Questions?

Email: kinnet.okanofoell@gmail.com<br>
LinkedIn: [linkedin.com/kinnet-okano-foell](https://www.linkedin.com/in/kinnet-okano-foell)

## Acknowledgements

- ["Gehäuse/case für ESP32- und ESP8266-Boards, Raspberry Pi Zero, Raspberry Pi pico, ESP32-CAM, diverse Sensoren und Displays"](https://www.thingiverse.com/thing:4738646) by [MatziK](https://www.thingiverse.com/MatziK), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Node 2's enclosure is a remix of this design, modified to fit the specific ESP32 board used here, published under `/hardware` along with a generic ball-joint mounting system and custom angle restrictor, under the same CC BY-NC-SA 4.0 license as required by its ShareAlike terms.
- [PubSubClient](https://github.com/knolleary/pubsubclient) — MQTT client library for the ESP32 firmware
- [Eclipse Mosquitto](https://mosquitto.org/) — MQTT broker
- [paho-mqtt](https://github.com/eclipse-paho/paho.mqtt.python) — MQTT client library for the Python aggregator
- [ntfy](https://ntfy.sh) — self-hosted push notification and remote control channel
- [Tailscale](https://tailscale.com) — private networking for remote alerts and control
