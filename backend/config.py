# ============================================================
# Central config — change these when deploying with real hardware
# ============================================================

# MQTT broker (Mosquitto running on this PC)
# When using real ESP32s, set this to your PC's local IP
MQTT_BROKER_HOST = "localhost"
MQTT_BROKER_PORT = 1883

# Anomaly detection thresholds
PACKET_RATE_THRESHOLD = 15.0   # packets/sec  — normal DHT22 node: ~1-2
PAYLOAD_SIZE_THRESHOLD = 800   # bytes         — normal MQTT payload: ~50
TRUSTED_PORTS = {1883, 8883, 443, 80}

# How many seconds of silence before a device is marked inactive
DEVICE_TIMEOUT_SECONDS = 60
