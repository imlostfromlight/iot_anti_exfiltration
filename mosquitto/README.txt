Mosquitto Setup
===============

1. Install Mosquitto: https://mosquitto.org/download/

2. Create credentials (run in the mosquitto install directory):
   mosquitto_passwd -c mosquitto.passwd backend
   mosquitto_passwd mosquitto.passwd esp32-sensor-01
   mosquitto_passwd mosquitto.passwd esp32-monitor-01
   mosquitto_passwd mosquitto.passwd esp32-cam-01

   Set passwords to match what you put in the Arduino sketches.
   Also set MQTT_USER and MQTT_PASSWORD in each .ino file.

3. Copy mosquitto.conf and mosquitto.acl to:
   C:\Program Files\mosquitto\

4. Restart the service:
   net stop mosquitto
   net start mosquitto

Without this setup the broker accepts any client on any topic.
With it, only registered devices can publish, and only to their own topics.
