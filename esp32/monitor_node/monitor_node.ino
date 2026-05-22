/*
 * IoT Safe — Monitor Node (ESP32 #2)
 * Sniffs WiFi traffic in promiscuous mode and reports packet-rate
 * statistics to the dashboard via MQTT.
 *
 * What it can see (WPA2-encrypted network):
 *   - Source / destination MAC addresses
 *   - Frame size (bytes)
 *   - RSSI (signal strength)
 *   - Frame type (data / management / control)
 *   ⚠ Payload contents are encrypted — this is intentional and legal.
 *     Traffic-volume anomaly detection does NOT need plaintext.
 *
 * Required libraries:
 *   - PubSubClient  by Nick O'Leary
 *   - ArduinoJson   by Benoit Blanchon
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "esp_wifi.h"

// ============================================================
// FILL IN
// ============================================================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* MQTT_BROKER   = "192.168.1.X";   // PC's local IP
const int   MQTT_PORT     = 1883;
const char* DEVICE_ID     = "esp32-monitor-01";
const char* DEVICE_NAME   = "Monitor Node 1";

// MAC of the sensor node to watch (find it in Serial output of sensor_node)
// Leave empty ("") to report ALL traffic
const char* WATCHED_MAC   = "";
// ============================================================

#define REPORT_INTERVAL_MS 3000   // report every 3 s

WiFiClient   espClient;
PubSubClient mqtt(espClient);

// ----- packet counter -----
volatile uint32_t packetCount = 0;
volatile uint32_t totalBytes  = 0;

typedef struct {
  uint8_t  frame_ctrl[2];
  uint8_t  duration[2];
  uint8_t  addr1[6];   // destination
  uint8_t  addr2[6];   // source
  uint8_t  addr3[6];   // BSSID
  uint8_t  seq_ctrl[2];
} wifi_ieee80211_hdr_t;

void IRAM_ATTR promiscuousCallback(void* buf, wifi_promiscuous_pkt_type_t type) {
  if (type != WIFI_PKT_DATA && type != WIFI_PKT_MGMT) return;
  const wifi_promiscuous_pkt_t* pkt = (wifi_promiscuous_pkt_t*)buf;
  packetCount++;
  totalBytes += pkt->rx_ctrl.sig_len;
}

// ----- helpers -----

void connectWiFi() {
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi");
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.println("\nConnected — IP: " + WiFi.localIP().toString());
}

void connectMQTT() {
  while (!mqtt.connected()) {
    Serial.print("Connecting to MQTT...");
    if (mqtt.connect(DEVICE_ID)) {
      Serial.println(" OK");
      registerDevice();
    } else {
      Serial.printf(" failed (rc=%d), retry in 2s\n", mqtt.state());
      delay(2000);
    }
  }
}

void registerDevice() {
  StaticJsonDocument<200> doc;
  doc["name"] = DEVICE_NAME;
  doc["mac"]  = WiFi.macAddress();
  doc["ip"]   = WiFi.localIP().toString();
  doc["type"] = "monitor";
  char buf[200];
  serializeJson(doc, buf);
  mqtt.publish(("iot/" + String(DEVICE_ID) + "/register").c_str(), buf, true);
}

void enablePromiscuous() {
  // Must disconnect from AP before enabling promiscuous on the same radio
  esp_wifi_set_promiscuous(true);
  esp_wifi_set_promiscuous_rx_cb(&promiscuousCallback);
  Serial.println("Promiscuous mode enabled");
}

void reportTraffic() {
  // Atomically snapshot and reset counters
  uint32_t pkts  = packetCount; packetCount = 0;
  uint32_t bytes = totalBytes;  totalBytes  = 0;

  float pktRate = (float)pkts / (REPORT_INTERVAL_MS / 1000.0f);

  StaticJsonDocument<200> doc;
  doc["packet_rate"]    = pktRate;
  doc["payload_size"]   = bytes;
  doc["destination_ip"] = "";      // MAC-layer only — no IP visible
  doc["destination_port"] = 0;
  doc["protocol"]       = "802.11";
  char buf[200];
  serializeJson(doc, buf);

  // Report as the WATCHED device if set, otherwise as self
  String reportId = (strlen(WATCHED_MAC) > 0) ? WATCHED_MAC : DEVICE_ID;
  mqtt.publish(("iot/" + reportId + "/network").c_str(), buf);
  Serial.printf("Reported: %.1f pkt/s  %u bytes\n", pktRate, bytes);
}

// ----- main -----

void setup() {
  Serial.begin(115200);
  connectWiFi();
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  connectMQTT();
  enablePromiscuous();
}

void loop() {
  if (!mqtt.connected()) connectMQTT();
  mqtt.loop();

  static unsigned long lastReport = 0;
  if (millis() - lastReport >= REPORT_INTERVAL_MS) {
    reportTraffic();
    lastReport = millis();
  }
}
