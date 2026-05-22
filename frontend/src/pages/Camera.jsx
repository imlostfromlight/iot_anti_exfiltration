import { useEffect, useState } from "react";
import axios from "axios";
import { Camera, WifiOff } from "lucide-react";

export default function CameraPage() {
  const [cameras, setCameras] = useState([]);

  useEffect(() => {
    axios.get("/api/cameras").then((r) => setCameras(r.data));
    const id = setInterval(
      () => axios.get("/api/cameras").then((r) => setCameras(r.data)),
      15000
    );
    return () => clearInterval(id);
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-white">Camera Feeds</h1>

      {cameras.length === 0 ? (
        <div className="bg-panel border border-border rounded-xl p-16 text-center">
          <WifiOff className="mx-auto mb-4 text-slate-500" size={48} />
          <p className="text-slate-400 font-medium">No cameras online</p>
          <p className="text-slate-500 text-sm mt-2">
            Flash the ESP32-CAM with{" "}
            <span className="font-mono text-slate-400">camera_node.ino</span>,
            fill in your WiFi credentials and broker IP, then power it on.
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {cameras.map((cam) => (
            <div key={cam.device_id} className="bg-panel border border-border rounded-xl overflow-hidden">
              <div className="flex items-center justify-between px-4 py-3 border-b border-border">
                <div className="flex items-center gap-2">
                  <Camera size={16} className="text-blue-400" />
                  <span className="font-medium text-white text-sm">{cam.name}</span>
                </div>
                <span className="text-xs font-mono text-slate-500">{cam.ip_address}</span>
              </div>

              {cam.stream_url ? (
                <img
                  src={cam.stream_url}
                  alt={`${cam.name} stream`}
                  className="w-full bg-black"
                  style={{ minHeight: 240 }}
                  onError={(e) => {
                    e.target.style.display = "none";
                    e.target.nextSibling.style.display = "flex";
                  }}
                />
              ) : null}

              {/* shown when stream fails to load */}
              <div
                className="hidden items-center justify-center bg-black text-slate-500 text-sm"
                style={{ minHeight: 240 }}
              >
                Stream unavailable — is the camera powered on?
              </div>
            </div>
          ))}
        </div>
      )}

      <div className="bg-panel border border-border rounded-xl p-5 text-sm text-slate-400 space-y-1">
        <p className="font-semibold text-slate-300">Integration checklist</p>
        <p>1. Flash <span className="font-mono">esp32/camera_node/camera_node.ino</span> to the ESP32-CAM</p>
        <p>2. Set <span className="font-mono">WIFI_SSID</span>, <span className="font-mono">WIFI_PASSWORD</span>, and <span className="font-mono">MQTT_BROKER</span> (your PC's IP)</p>
        <p>3. Power on the camera — it registers itself automatically via MQTT</p>
        <p>4. This page refreshes every 15 s to pick up new cameras</p>
      </div>
    </div>
  );
}
