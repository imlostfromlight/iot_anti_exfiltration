import { useEffect, useState, useCallback } from "react";
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from "recharts";
import { Thermometer, Droplets, AlertTriangle, Wifi } from "lucide-react";
import StatCard from "../components/StatCard";
import { getSensorLatest, getSensorHistory, simulateNormal, simulateAttack, getUnresolvedCount, getNetworkStats } from "../api";
import { useWS } from "../hooks/useWS";

const fmt = (ts) => new Date(ts).toLocaleTimeString();

export default function Dashboard() {
  const [latest, setLatest] = useState([]);
  const [history, setHistory] = useState([]);
  const [alertCount, setAlertCount] = useState(0);
  const [netStats, setNetStats] = useState({ total_events: 0, anomaly_count: 0 });
  const [selectedDevice, setSelectedDevice] = useState(null);

  const load = useCallback(async () => {
    const [latestRes, alertRes, netRes] = await Promise.all([
      getSensorLatest(),
      getUnresolvedCount(),
      getNetworkStats(),
    ]);
    setLatest(latestRes.data);
    setAlertCount(alertRes.data.count);
    setNetStats(netRes.data);
    if (latestRes.data.length > 0 && !selectedDevice) {
      setSelectedDevice(latestRes.data[0].device_id);
    }
  }, [selectedDevice]);

  useEffect(() => { load(); }, []);

  useEffect(() => {
    if (!selectedDevice) return;
    getSensorHistory(selectedDevice, 40).then((r) => {
      setHistory([...r.data].reverse());
    });
  }, [selectedDevice]);

  useWS(
    useCallback((msg) => {
      if (msg.type === "sensor") {
        setHistory((prev) => {
          const next = [...prev, { ...msg, timestamp: msg.timestamp }];
          return next.slice(-40);
        });
        load();
      }
    }, [load])
  );

  const primary = latest[0];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Dashboard</h1>
        <div className="flex gap-2">
          <button
            onClick={() => simulateNormal().then(load)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-sm rounded-lg transition-colors"
          >
            Simulate Normal
          </button>
          <button
            onClick={() => simulateAttack().then(load)}
            className="px-4 py-2 bg-red-600 hover:bg-red-500 text-white text-sm rounded-lg transition-colors"
          >
            Simulate Attack
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          label="Temperature"
          value={primary ? primary.temperature : "—"}
          unit="°C"
          color="text-orange-400"
          icon={Thermometer}
        />
        <StatCard
          label="Humidity"
          value={primary ? primary.humidity : "—"}
          unit="%"
          color="text-blue-400"
          icon={Droplets}
        />
        <StatCard
          label="Active Alerts"
          value={alertCount}
          color={alertCount > 0 ? "text-red-400" : "text-emerald-400"}
          icon={AlertTriangle}
        />
        <StatCard
          label="Network Anomalies"
          value={netStats.anomaly_count}
          color={netStats.anomaly_count > 0 ? "text-yellow-400" : "text-emerald-400"}
          icon={Wifi}
        />
      </div>

      <div className="bg-panel border border-border rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-white">Sensor History</h2>
          {latest.length > 1 && (
            <select
              value={selectedDevice || ""}
              onChange={(e) => setSelectedDevice(e.target.value)}
              className="bg-surface border border-border rounded-lg px-3 py-1.5 text-sm text-slate-300"
            >
              {latest.map((r) => (
                <option key={r.device_id} value={r.device_id}>{r.device_id}</option>
              ))}
            </select>
          )}
        </div>

        {history.length === 0 ? (
          <p className="text-slate-500 text-sm text-center py-12">
            No data yet — click "Simulate Normal" to inject readings
          </p>
        ) : (
          <ResponsiveContainer width="100%" height={260}>
            <LineChart data={history} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="timestamp" tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
                labelFormatter={fmt}
              />
              <Line type="monotone" dataKey="temperature" stroke="#fb923c" dot={false} strokeWidth={2} name="Temp °C" />
              <Line type="monotone" dataKey="humidity" stroke="#60a5fa" dot={false} strokeWidth={2} name="Humidity %" />
            </LineChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="bg-panel border border-border rounded-xl p-5">
        <h2 className="font-semibold text-white mb-3">Connected Devices</h2>
        {latest.length === 0 ? (
          <p className="text-slate-500 text-sm">No devices seen yet.</p>
        ) : (
          <div className="space-y-2">
            {latest.map((r) => (
              <div key={r.device_id} className="flex items-center justify-between py-2 border-b border-border last:border-0">
                <span className="text-sm text-slate-300 font-mono">{r.device_id}</span>
                <span className="text-xs text-slate-500">{fmt(r.timestamp)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
