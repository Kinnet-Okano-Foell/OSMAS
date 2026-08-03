# OSMAS
OSMAS (Outdoor Safety Monitoring and Alert System) is a distributed motion-sensing safety alert system built around ESP32 microcontrollers, PIR sensors, and MQTT messaging, aggregated on a Raspberry Pi, with a self-hosted push-notification channel over a private VPN.

Full architecture and design rationale: ADD DESIGN DOC REDIRECT HERE

# Motivation
Built to support an accessibility/eldercare need in my household

# Getting Started
## Prerequisites
  - An ESP32 dev board (ESP32-DevKitC / WROOM-32 or similar) and an HC-SR501 PIR sensor
  - A Raspberry Pi (or any always-on Linux machine) to run the broker and aggregator
  - Arduino IDE or PlatformIO, with ESP32 board support installed
  - Python 3.7 or newer, with pip (pip comes pre-installed on Python 2.7.9+ and Python 3.4+)
  - Tailscale (or another VPN) to keep push notifications on a private network rather than routing them through a third-party push service

## Installation
