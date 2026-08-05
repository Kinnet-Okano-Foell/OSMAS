import paho.mqtt.client as mqtt
import sqlite3
from datetime import datetime
import pytz
import requests
import threading
import json

MQTT_BROKER = "localhost"
MQTT_PORT = 1883

DB_PATH = "osmas_events.db"

COMMAND_TOPIC = "OSMAS/System/Command"

# Identify URLs for the ntfy alert and arm/disarm system
NTFY_ALERT_URL = "http://localhost:2586/osmas-alerts"
NTFY_CONTROL_URL = "http://localhost:2586/osmas-control"
NTFY_CONTROL_STREAM_URL = "http://localhost:2586/osmas-control/json"
NTFY_STATUS_URL = "http://localhost:2586/osmas-status"

# Subscribe with a wildcard so adding Node 1 later requires no code change
SUBSCRIBE_TOPIC = "OSMAS/+/PIR"
ALERT_TOPIC = "OSMAS/AlertPanel/Trigger"

# Explicitly set to Pacific Time
pacific_tz = pytz.timezone("US/Pacific")

# Initialize database or edit if preexistent
def init_db():
	conn = sqlite3.connect(DB_PATH)
	conn.execute("""
		CREATE TABLE IF NOT EXISTS events (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		node TEXT NOT NULL,
		topic TEXT NOT NULL,
		payload TEXT NOT NULL,
		timestamp TEXT NOT NULL
		)
		""")
	conn.commit()
	conn.close()



# Log event-specific information for debugging and potential future analysis
def log_event(node, topic, payload):
	conn = sqlite3.connect(DB_PATH, timeout=5)
	conn.execute(
		"INSERT INTO events (node, topic, payload, timestamp) VALUES (?, ?, ?, ?)",
		(node, topic, payload, datetime.now(pacific_tz).isoformat())
		)
	conn.commit()
	conn.close()



# Set urgency levels depending on node. When more nodes are installed, will allow for more easily implementable and differentiable alerts
def get_alert_urgency(node):
	urgency_map = {
		"Node2": "Low",
		"Node1": "High",
	}
	return urgency_map.get(node, "Unknown")



# Establishes connection between Broker and Client
def on_connect(client, userdata, flags, reason_code, properties):
	if reason_code == 0:
		print(f"[{datetime.now(pacific_tz).isoformat()}] Connected to Broker, subscribing to {SUBSCRIBE_TOPIC}")
		client.subscribe(SUBSCRIBE_TOPIC)
	else:
		print(f"[{datetime.now(pacific_tz).isoformat()}] Connection failed, reason code: {reason_code}")



# Converts incoming message from Client and re-pushes new alert.
def on_message(client, userdata, msg):
	payload = msg.payload.decode("utf-8", errors = "replace")
	topic_parts = msg.topic.split("/")
	node = topic_parts[1] if len(topic_parts) > 1 else "Unknown"

	timestamp = datetime.now(pacific_tz).isoformat()
	print(f"[{timestamp}] {msg.topic}: {payload}")

	log_event(node, msg.topic, payload)

	urgency = get_alert_urgency(node)
	alert_payload = f"{node}: {urgency}"
	client.publish(ALERT_TOPIC, alert_payload)
	send_push_notification(node, urgency)
	print(f"[{timestamp}] Published alert: {alert_payload}")



# Retrieves the name of a given node for output in push notifications
def get_node_name(node):
	node_names = {
		"Node2": "Garage",
		"Node1": "Driveway Gate", # Not yet implemented, planned for V2
	}
	return node_names.get(node, node)



# Send push notification via Tailscale
def send_push_notification(node, urgency):
	display_name = get_node_name(node)
	try:
		requests.post(
			NTFY_ALERT_URL,
			data = f"Motion detected: {display_name} ({urgency} urgency)".encode("utf-8"),
			headers = {"Title": "OSMAS Alert", "Priority": "High" if urgency == "High" else "default"},
			timeout=5
		)
	except requests.RequestException as e:
		print(f"Failed to send push notification: {e}")



# Sends confirmation for arm/disarm (or failure to do so)
def send_confirmation(text):
	timestamp = datetime.now(pacific_tz).isoformat()

	try:
		response = requests.post(NTFY_STATUS_URL, data=text.encode("utf-8"),
			headers={"Title": "OSMAS System"}, timeout=5)
		print(f"[{timestamp}] Confirmation sent, ntfy response: {response.status_code}")
	except requests.RequestException as e:
		print(f"[{timestamp}] Failed to send confirmation: {e}")



# Runs in a background thread. Holds an open connection to ntfy's streaming JSON endpoint for
# the control topic and publishes an MQTT command whenever "arm" or "disarm" is received
def listen_for_commands(client):
	while True:
		try:
			with requests.get(NTFY_CONTROL_STREAM_URL, stream=True, timeout=None) as response:
				for line in response.iter_lines():
					if not line:
						continue
					try:
						event = json.loads(line)
					except json.JSONDecodeError:
						continue

					if event.get("event") != "message":
						continue

					text = event.get("message", "").strip().lower()
					timestamp = datetime.now(pacific_tz).isoformat()

					if text == "arm":
						client.publish(COMMAND_TOPIC, "ARM")
						send_confirmation("System armed")
						print(f"[{timestamp}] Command received: ARM")
					elif text == "disarm":
						client.publish(COMMAND_TOPIC, "DISARM")
						send_confirmation("System disarmed")
						print(f"[{timestamp}] Command received: DISARM")
					else:
						print(f"[{timestamp}] Ignored unrecognized control message: {text}")

		except requests.RequestException as e:
			print(f"ntfy control stream error, retrying in 5s: {e}")
			threading.Event().wait(5)



# Creates MQTT Client object and assigns callback functions
def main():
	init_db()
	client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="osmas-aggregator")
	client.on_connect = on_connect
	client.on_message = on_message

	client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

	# Start the ntfy control listener in the background so it runs
	# alongside the MQTT loop rather than blocking it
	control_thread = threading.Thread(target=listen_for_commands, args=(client,), daemon=True)
	control_thread.start()

	client.loop_forever()



if __name__ == "__main__":
	main()
