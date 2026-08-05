# Design Decisions and Tradeoffs

This document expands on the choices made in OSMAS and why, for anyone who wants the full reasoning beyond what's in the [README](../README.md).

## General Decisions

- **Staged rollout, single node first.** The project was originally scoped for two across two hardware tiers (mains-powered, battery + deep sleep). ESP32 deep sleep is well-documented as having non-trivial firmware complexity, and on some board revisions, non-negligible quiescent current draw even while asleep, something worth testing and confirming myself before committing to it for a battery node. Given this was my first microcontroller project, I decided to keep it off the path for the initial build rather than risk it. Battery-powered, deep-sleep nodes remain planned future work, but they're not a prerequisite for a working system.

## Hardware

- **Why use ESP32?** While I do have some Raspberry Pi 4 units on hand, I have plans to use them for a future WiFi signal-mapping project, so those were off the table. Additionally, I didn't quite need as much power, so using an SBC seemed like a bit of a waste. This ultimately led to me landing on the ESP32 for its better fit for a distributed sensor node; lower power draw, faster boot, and appropriately minimal for a single-purpose "read a pin, publish a message" task.

- **PIR over other motion-sensing approaches.** PIR sensors are inexpensive, low-power, require no line-of-sight calibration against a background image (unlike a camera-based approach), and are a well-supported, well-documented sensor for this exact microcontroller/use case combination. While there are a lot of options for PIR sensors, I decided to go for the most entry-level option, the HC-SR501 sensor; cheap and readily available. A good future upgrade or consideration for the battery-powered nodes is the Panasonic EKMB (WL) or EKMC (VZ) series sensors, as they offer higher quality, more reliability, and most importantly, much lower current consumption.

## Firmware

- **Timestamps are generated on the Raspberry Pi, not the ESP32.** The ESP32's `millis()` function measures milliseconds since boot, not wall-clock time, and resets on every reboot. Rather than implement NTP sync on the microcontroller for a value the aggregator doesn't strictly need, the timestamping responsibility was moved entirely to the aggregator, which has access to the wall-clock time for the local time zone and is where the event logging record system actually resides.

- **Internal identifiers vs. UI display names kept deliberately separate.** MQTT topics, the alert payload, and the SQLite `node` column all use internal identifiers (e.g., `Node2`). User interfaces, such as the push notifications and console output, are as the name suggests, meant for humans to read, thus translations to easier-to-identify names were added (e.g., "Garage") via a simple lookup. This keeps stored data consistent for future querying regardless of any future renaming, while keeping the surfaces people actually read legible.

- **Self-hosted ntfy over a third-party push service.** Rather than use Pushover or a hosted push-notification provider, this project self-hosts [ntfy](https://ntfy.sh) directly on a Raspberry Pi 5 I had which was already running a Tailscale network with Pi-hole. This avoids any third-party account, avoids message-volume limits, and retains privacy by requiring a connection to the Tailscale VPN.

- **Debounce logic in software, not hardware.** While the HC-SR501 does have its own management system for debounce via trigger modes and a potentiometer-controlled delay, I opted to implement it via software instead. The HC-SR501 is left on the repeatable trigger mode with the delay set to its lowest setting (theoretically around 0.5 seconds). Actual debounce timing is handled via a `millis()`-based comparison in the firmware. By using a software-side version, the debounce can be set much more precisely and with easily-tunable control over alert cadence. This is significantly better than relying on an analog potentiometer setting that would likely be less consistent and imprecise.
