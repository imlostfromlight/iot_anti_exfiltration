/*
 * IoT Safe — Sensor Node (ESP32 #1)
 * Hardware: ESP32-WROOM + DHT22
 *
 * Wiring:
 *   DHT22 VCC  → 3.3V
 *   DHT22 GND  → GND
 *   DHT22 DATA → GPIO 4  (+ 10kΩ pull-up resistor to 3.3V)
 *
 * Required libraries (Arduino IDE → Library Manager):
 *   - PubSubClient  by Nick O'Leary
 *   - DHT sensor library  by Adafruit
 *   - ArduinoJson   by Benoit Blanchon
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <ArduinoJson.h>

// ============================================================
// FILL IN — your network & broker settings
// ============================================================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* MQTT_BROKER   = "192.168.1.X";   // PC's local IP (ipconfig → IPv4)
const int   MQTT_PORT     = 1883;
const char* DEVICE_ID     = "esp32-sensor-01";
const char* DEVICE_NAME   = "Sensor Node 1";
// ============================================================

#define DHT_PIN          4
#define DHT_TYPE         DHT22
#define SEND_INTERVAL_MS 5000   // send sensor data every 5 s

DHT dht(DHT_PIN, DHT_TYPE);
WiFiClient   espClient;
PubSubClient mqtt(espClient);

bool quarantined = false;

// ----- helpers -----

void connectWiFi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nConnected — IP: " + WiFi.localIP().toString());
}

void onCommand(char* topic, byte* payload, unsigned int length) {
  String msg;
  for (unsigned int i = 0; i < length; i++) msg += (char)payload[i];
  Serial.println("Command received: " + msg);

  if (msg.indexOf("quarantine") >= 0) {
    quarantined = true;
    Serial.println("QUARANTINED — stopping all transmissions");
    // Acknowledge back to the dashboard
    mqtt.publish(("iot/" + String(DEVICE_ID) + "/status").c_str(),
                 "{\"status\":\"quarantined\"}");
  } else if (msg.indexOf("resume") >= 0) {
    quarantined = false;
    Serial.println("RELEASED — resuming normal operation");
    mqtt.publish(("iot/" + String(DEVICE_ID) + "/status").c_str(),
                 "{\"status\":\"active\"}");
  }
}

void connectMQTT() {
  while (!mqtt.connected()) {
    Serial.print("Connecting to MQTT broker...");
    if (mqtt.connect(DEVICE_ID)) {
      Serial.println(" OK");
      mqtt.setCallback(onCommand);
      mqtt.subscribe(("iot/" + String(DEVICE_ID) + "/command").c_str());
      registerDevice();
    } else {
      Serial.printf(" failed (rc=%d), retrying in 2s\n", mqtt.state());
      delay(2000);
    }
  }
}

void registerDevice() {
  StaticJsonDocument<200> doc;
  doc["name"] = DEVICE_NAME;
  doc["mac"]  = WiFi.macAddress();
  doc["ip"]   = WiFi.localIP().toString();
  doc["type"] = "sensor";
  char buf[200];
  serializeJson(doc, buf);
  mqtt.publish(("iot/" + String(DEVICE_ID) + "/register").c_str(), buf, /*retain=*/true);
}

void sendSensorData() {
  float temp = dht.readTemperature();   // Celsius
  float hum  = dht.readHumidity();
  if (isnan(temp) || isnan(hum)) {
    Serial.println("DHT22 read failed — check wiring");
    return;
  }
  StaticJsonDocument<100> doc;
  doc["temperature"] = temp;
  doc["humidity"]    = hum;
  char buf[100];
  serializeJson(doc, buf);
  mqtt.publish(("iot/" + String(DEVICE_ID) + "/sensor").c_str(), buf);
  Serial.printf("Published: %.1f°C  %.1f%%RH\n", temp, hum);
}

// ----- main -----

void setup() {
  Serial.begin(115200);
  dht.begin();
  connectWiFi();
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  connectMQTT();
}

void loop() {
  if (!mqtt.connected()) connectMQTT();
  mqtt.loop();

  static unsigned long lastSend = 0;
  if (!quarantined && millis() - lastSend >= SEND_INTERVAL_MS) {
    sendSensorData();
    lastSend = millis();
  }
}
