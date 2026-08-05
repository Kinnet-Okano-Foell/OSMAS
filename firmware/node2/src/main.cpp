#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include "config.h" // WIFI_SSID, WIFI_PASSWORD, MQTT_BROKER — see config.h.example, not committed to version control

// Function Prototypes
void connectWiFi();
void connectMQTT();
void onMqttMessage(char *topic, byte *payload, unsigned int length);

// Define Constants
const int PIR_SENSOR = 27; // GPIO pin wired to the HC-SR501's OUT pin

const char *MOTION_TOPIC = "OSMAS/Node2/PIR";       // Topic this node publishes motion events to
const char *COMMAND_TOPIC = "OSMAS/System/Command"; // Topic this node subscribes to for arm/disarm commands
const int MQTT_PORT = 1883;
const char *MQTT_CLIENT_ID = "esp32-Node2";
const char *NODE_DISPLAY_NAME = "Garage";

const unsigned long DEBOUNCE_MS = 10000; // Currently at 10 seconds

WiFiClient espClient;
PubSubClient mqttClient(espClient);

unsigned long lastPublish = 0;
bool systemArmed = false; // Defaults to disarmed on every boot;

// Initializes serial output, configures the PIR pin, connects to WiFi, and sets the MQTT broker/port and message callback.
void setup()
{
  Serial.begin(115200);

  pinMode(PIR_SENSOR, INPUT);

  connectWiFi();
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  mqttClient.setCallback(onMqttMessage);
}



// Maintains the MQTT connection, polls the PIR sensor (only while armed), and publishes a debounced motion alert on trigger.
void loop()
{
  if (!mqttClient.connected())
  {
    connectMQTT();
  }

  mqttClient.loop();

  if (systemArmed && digitalRead(PIR_SENSOR) == HIGH)
  {
    unsigned long now = millis();

    if (now - lastPublish > DEBOUNCE_MS)
    {
      mqttClient.publish(MOTION_TOPIC, "Motion detected at Node 2");
      Serial.print("Published: Motion detected at ");
      Serial.println(NODE_DISPLAY_NAME);
      lastPublish = now;
    }
  }
}



// Connects to WiFi, retrying every 500ms until successful. Blocks setup() until connected.
void connectWiFi()
{
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("\nConnecting to WiFi");

  while (WiFi.status() != WL_CONNECTED)
  {
    delay(500);
    Serial.print(".");
  }

  Serial.print("\nWiFi connected, IP: ");
  Serial.println(WiFi.localIP());
}



// Connects to the MQTT broker, subscribes to the command topic, and announces boot-time armed state. Retries every 500ms until successful.
void connectMQTT()
{
  Serial.print("\nConnecting to MQTT Broker");

  while (!mqttClient.connected())
  {
    if (mqttClient.connect(MQTT_CLIENT_ID))
    {
      Serial.println("\nMQTT connected");
      mqttClient.subscribe(COMMAND_TOPIC);
      Serial.println(systemArmed ? "Boot state: ARMED" : "Boot state: DISARMED — send an ARM command to begin monitoring");
    }
    else
    {
      Serial.print(".");
      delay(500);
    }
  }
}



// Fires whenever a message arrives on a subscribed topic; updates systemArmed based on "ARM"/"DISARM" commands.
void onMqttMessage(char *topic, byte *payload, unsigned int length)
{
  String message;

  for (unsigned int i = 0; i < length; i++)
  {
    message += (char)payload[i];
  }

  if (message == "ARM")
  {
    systemArmed = true;
    Serial.println("System armed - Motion detection active");
  }
  else if (message == "DISARM")
  {
    systemArmed = false;
    Serial.println("System disarmed - Motion detection inactive");
  }
  else
  {
    Serial.println("Unknown command received: " + message);
  }
}