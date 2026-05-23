import { useEffect, useState, useCallback } from "react";
import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, ReferenceLine,
} from "recharts";
import { getNetworkEvents, getNetworkStats, simulateNormal, simulateAttack, simulateNetwork } from "../api";
import { useWS } from "../hooks/useWS";
import StatCard from "../components/StatCard";
import SimulateBar from "../components/SimulateBar";
import { Activity, AlertTriangle, Gauge } from "lucide-react";

const fmt = (ts) => new Date(ts).toLocaleTimeString();
const THRESHOLD = 15;

const severityColor = { HIGH: "text-red-400", MEDIUM: "text-yellow-400", LOW: "text-blue-400", CRITICAL: "text-red-600" };

export default function NetworkMonitor() {
  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState({ total_events: 0, anomaly_count: 0, avg_packet_rate: 0 });
  const [anomalyOnly, setAnomalyOnly] = useState(false);

  const load = useCallback(async () => {
    const [evRes, stRes] = await Promise.all([
      getNetworkEvents({ limit: 60, anomaly_only: anomalyOnly }),
      getNetworkStats(),
    ]);
    setEvents([...evRes.data].reverse());
    setStats(stRes.data);
  }, [anomalyOnly]);

  useEffect(() => { load(); }, [load]);

  useWS(
    useCallback((msg) => {
      if (msg.type === "network") {
        setEvents((prev) => {
          const next = [...prev, msg];
          return next.slice(-60);
        });
      }
    }, [])
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Network Monitor</h1>
        <SimulateBar actions={[
          { label: "Normal Traffic", fn: simulateNormal, refresh: load },
          { label: "Traffic History", fn: simulateNetwork, refresh: load },
          { label: "Simulate Attack", fn: simulateAttack, refresh: load, danger: true },
        ]} />
      </div>

      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Total Events" value={stats.total_events} icon={Activity} />
        <StatCard
          label="Anomalies Detected"
          value={stats.anomaly_count}
          color={stats.anomaly_count > 0 ? "text-red-400" : "text-emerald-400"}
          icon={AlertTriangle}
        />
        <StatCard label="Avg Packet Rate" value={stats.avg_packet_rate} unit="pkt/s" icon={Gauge} />
      </div>

      <div className="bg-panel border border-border rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-white">Packet Rate Timeline</h2>
          <label className="flex items-center gap-2 text-sm text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={anomalyOnly}
              onChange={(e) => setAnomalyOnly(e.target.checked)}
              className="rounded"
            />
            Anomalies only
          </label>
        </div>
        <ResponsiveContainer width="100%" height={240}>
          <AreaChart data={events} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
            <defs>
              <linearGradient id="rate" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
            <XAxis dataKey="timestamp" tickFormatter={fmt} tick={{ fontSize: 11, fill: "#94a3b8" }} />
            <YAxis tick={{ fontSize: 11, fill: "#94a3b8" }} />
            <Tooltip
              contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8 }}
              labelFormatter={fmt}
            />
            <ReferenceLine y={THRESHOLD} stroke="#ef4444" strokeDasharray="4 4" label={{ value: "Threshold", fill: "#ef4444", fontSize: 11 }} />
            <Area type="monotone" dataKey="packet_rate" stroke="#10b981" fill="url(#rate)" strokeWidth={2} name="Pkt/s" dot={(p) => p.payload.is_anomaly ? <circle key={p.key} cx={p.cx} cy={p.cy} r={4} fill="#ef4444" /> : null} />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      <div className="bg-panel border border-border rounded-xl p-5">
        <h2 className="font-semibold text-white mb-4">Event Log</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-slate-500 border-b border-border">
                <th className="pb-2 pr-4">Time</th>
                <th className="pb-2 pr-4">Device</th>
                <th className="pb-2 pr-4">Pkt/s</th>
                <th className="pb-2 pr-4">Payload</th>
                <th className="pb-2 pr-4">Destination</th>
                <th className="pb-2 pr-4">Protocol</th>
                <th className="pb-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {[...events].reverse().slice(0, 30).map((ev) => (
                <tr key={ev.id ?? ev.timestamp} className="border-b border-border/50 hover:bg-white/5">
                  <td className="py-2 pr-4 text-slate-400 whitespace-nowrap">{fmt(ev.timestamp)}</td>
                  <td className="py-2 pr-4 font-mono text-slate-300">{ev.device_id}</td>
                  <td className="py-2 pr-4">{ev.packet_rate}</td>
                  <td className="py-2 pr-4">{ev.payload_size} B</td>
                  <td className="py-2 pr-4 font-mono text-slate-400">{ev.destination_ip}:{ev.destination_port}</td>
                  <td className="py-2 pr-4">{ev.protocol}</td>
                  <td className="py-2">
                    {ev.is_anomaly ? (
                      <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded text-xs font-medium">ANOMALY</span>
                    ) : (
                      <span className="px-2 py-0.5 bg-emerald-500/20 text-emerald-400 rounded text-xs font-medium">NORMAL</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {events.length === 0 && (
            <p className="text-slate-500 text-sm text-center py-8">No network events yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
