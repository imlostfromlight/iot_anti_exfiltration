/*
 * IoT Safe — Camera Node (ESP32-CAM)
 * Streams MJPEG video and registers itself with the dashboard via MQTT.
 *
 * Board: AI-Thinker ESP32-CAM (select in Arduino IDE:
 *   Tools → Board → ESP32 Arduino → AI Thinker ESP32-CAM)
 *
 * Flash: use an FTDI adapter (no USB on the board).
 *   IO0 → GND during flash, disconnect to run.
 *
 * After flashing, open Serial at 115200 to get the stream URL.
 * Dashboard auto-discovers the camera via MQTT register topic.
 *
 * Required libraries:
 *   - PubSubClient  by Nick O'Leary
 *   - ArduinoJson   by Benoit Blanchon
 *   - esp32-camera  (bundled with the ESP32 Arduino core)
 */

#include "esp_camera.h"
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "esp_http_server.h"

// ============================================================
// FILL IN
// ============================================================
const char* WIFI_SSID     = "YOUR_WIFI_SSID";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";
const char* MQTT_BROKER   = "192.168.1.X";   // PC's local IP
const int   MQTT_PORT     = 1883;
const char* DEVICE_ID     = "esp32-cam-01";
const char* DEVICE_NAME   = "Camera Node 1";
// ============================================================

// AI-Thinker ESP32-CAM pin map
#define PWDN_GPIO_NUM  32
#define RESET_GPIO_NUM -1
#define XCLK_GPIO_NUM   0
#define SIOD_GPIO_NUM  26
#define SIOC_GPIO_NUM  27
#define Y9_GPIO_NUM    35
#define Y8_GPIO_NUM    34
#define Y7_GPIO_NUM    39
#define Y6_GPIO_NUM    36
#define Y5_GPIO_NUM    21
#define Y4_GPIO_NUM    19
#define Y3_GPIO_NUM    18
#define Y2_GPIO_NUM     5
#define VSYNC_GPIO_NUM 25
#define HREF_GPIO_NUM  23
#define PCLK_GPIO_NUM  22

WiFiClient   espClient;
PubSubClient mqtt(espClient);

// ----- camera init -----

void initCamera() {
  camera_config_t config;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer   = LEDC_TIMER_0;
  config.pin_d0       = Y2_GPIO_NUM;
  config.pin_d1       = Y3_GPIO_NUM;
  config.pin_d2       = Y4_GPIO_NUM;
  config.pin_d3       = Y5_GPIO_NUM;
  config.pin_d4       = Y6_GPIO_NUM;
  config.pin_d5       = Y7_GPIO_NUM;
  config.pin_d6       = Y8_GPIO_NUM;
  config.pin_d7       = Y9_GPIO_NUM;
  config.pin_xclk     = XCLK_GPIO_NUM;
  config.pin_pclk     = PCLK_GPIO_NUM;
  config.pin_vsync    = VSYNC_GPIO_NUM;
  config.pin_href     = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn     = PWDN_GPIO_NUM;
  config.pin_reset    = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size   = FRAMESIZE_VGA;    // 640x480
  config.jpeg_quality = 12;
  config.fb_count     = 2;

  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed: 0x%x\n", err);
    return;
  }
  Serial.println("Camera ready");
}

// ----- MJPEG stream handler -----

#define PART_BOUNDARY "123456789000000000000987654321"
static const char* STREAM_CT = "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;
static const char* PART_HDR  = "--" PART_BOUNDARY "\r\nContent-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

httpd_handle_t streamServer = NULL;

esp_err_t streamHandler(httpd_req_t* req) {
  httpd_resp_set_type(req, STREAM_CT);
  char partBuf[64];
  while (true) {
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) continue;
    httpd_resp_send_chunk(req, (const char*)fb->buf, fb->len);
    esp_camera_fb_return(fb);
    snprintf(partBuf, sizeof(partBuf), PART_HDR, fb->len);
    httpd_resp_send_chunk(req, partBuf, strlen(partBuf));
    if (req->ignore_sess_ctrl_flags) break;
  }
  return ESP_OK;
}

void startStreamServer() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.server_port = 80;
  if (httpd_start(&streamServer, &cfg) == ESP_OK) {
    httpd_uri_t uri = { .uri = "/stream", .method = HTTP_GET, .handler = streamHandler };
    httpd_register_uri_handler(streamServer, &uri);
    Serial.printf("Stream: http://%s/stream\n", WiFi.localIP().toString().c_str());
  }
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
    if (mqtt.connect(DEVICE_ID)) {
      registerDevice();
    } else {
      delay(2000);
    }
  }
}

void registerDevice() {
  StaticJsonDocument<256> doc;
  doc["name"]       = DEVICE_NAME;
  doc["mac"]        = WiFi.macAddress();
  doc["ip"]         = WiFi.localIP().toString();
  doc["type"]       = "camera";
  doc["stream_url"] = "http://" + WiFi.localIP().toString() + "/stream";
  char buf[256];
  serializeJson(doc, buf);
  mqtt.publish(("iot/" + String(DEVICE_ID) + "/register").c_str(), buf, true);
}

// ----- main -----

void setup() {
  Serial.begin(115200);
  initCamera();
  connectWiFi();
  startStreamServer();
  mqtt.setServer(MQTT_BROKER, MQTT_PORT);
  connectMQTT();
}

void loop() {
  if (!mqtt.connected()) connectMQTT();
  mqtt.loop();
  delay(10);
}
