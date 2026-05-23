import { useEffect, useState, useCallback } from "react";
import { getDevices, updateDevice, deleteDevice, quarantineDevice, releaseDevice, simulateDevices, simulateReset } from "../api";
import { useWS } from "../hooks/useWS";
import SimulateBar from "../components/SimulateBar";
import { Cpu, Camera, HelpCircle, ShieldCheck, ShieldOff, Trash2, Lock, LockOpen } from "lucide-react";

const fmt = (ts) => new Date(ts).toLocaleString();

const typeIcon = { sensor: Cpu, camera: Camera, unknown: HelpCircle };
const typeColor = { sensor: "text-emerald-400", camera: "text-blue-400", unknown: "text-slate-400" };

export default function Devices() {
  const [devices, setDevices] = useState([]);
  const [editing, setEditing] = useState(null);
  const [editName, setEditName] = useState("");

  const load = useCallback(() => {
    getDevices().then((r) => setDevices(r.data));
  }, []);

  useEffect(() => { load(); }, [load]);

  useWS(
    useCallback((msg) => {
      if (msg.type === "device_update") load();
    }, [load])
  );

  const toggleTrust = async (device) => {
    await updateDevice(device.device_id, { is_trusted: !device.is_trusted });
    load();
  };

  const saveName = async (device) => {
    if (editName.trim()) {
      await updateDevice(device.device_id, { name: editName.trim() });
    }
    setEditing(null);
    load();
  };

  const remove = async (device_id) => {
    if (!confirm("Remove this device from the registry?")) return;
    await deleteDevice(device_id);
    load();
  };

  const toggleQuarantine = async (device) => {
    if (device.is_quarantined) {
      await releaseDevice(device.device_id);
    } else {
      if (!confirm(`Quarantine ${device.name}? This will send a stop command to the device.`)) return;
      await quarantineDevice(device.device_id);
    }
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Device Registry</h1>
        <SimulateBar actions={[
          { label: "Add Mock Devices", fn: simulateDevices, refresh: load },
          { label: "Clear All", fn: simulateReset, refresh: load, danger: true },
        ]} />
      </div>

      {devices.length === 0 ? (
        <div className="bg-panel border border-border rounded-xl p-12 text-center">
          <Cpu className="mx-auto mb-3 text-slate-500" size={40} />
          <p className="text-slate-400">No devices registered yet.</p>
          <p className="text-slate-500 text-sm mt-1">Devices appear automatically when they send data.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {devices.map((d) => {
            const Icon = typeIcon[d.device_type] ?? HelpCircle;
            const iconColor = typeColor[d.device_type] ?? "text-slate-400";
            return (
              <div key={d.device_id} className={`bg-panel border rounded-xl p-5 flex items-center gap-5 ${d.is_quarantined ? "border-red-500/50 bg-red-950/20" : "border-border"}`}>
                <div className={`p-3 bg-surface rounded-xl ${iconColor}`}>
                  <Icon size={24} />
                </div>

                <div className="flex-1 min-w-0">
                  {editing === d.device_id ? (
                    <div className="flex gap-2 items-center">
                      <input
                        autoFocus
                        value={editName}
                        onChange={(e) => setEditName(e.target.value)}
                        onKeyDown={(e) => e.key === "Enter" && saveName(d)}
                        className="bg-surface border border-border rounded-lg px-3 py-1.5 text-sm text-white focus:outline-none focus:border-emerald-500 w-48"
                      />
                      <button onClick={() => saveName(d)} className="text-xs text-emerald-400 hover:text-emerald-300">Save</button>
                      <button onClick={() => setEditing(null)} className="text-xs text-slate-500 hover:text-slate-400">Cancel</button>
                    </div>
                  ) : (
                    <button
                      onClick={() => { setEditing(d.device_id); setEditName(d.name); }}
                      className="text-white font-semibold hover:text-emerald-400 transition-colors text-left"
                    >
                      {d.name}
                    </button>
                  )}
                  <div className="flex gap-4 mt-1 text-xs text-slate-500 flex-wrap">
                    <span className="font-mono">{d.device_id}</span>
                    {d.ip_address && <span>{d.ip_address}</span>}
                    {d.mac_address && <span className="font-mono">{d.mac_address}</span>}
                    <span>Last seen: {fmt(d.last_seen)}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  {d.is_quarantined && (
                    <span className="px-2 py-0.5 bg-red-500/20 text-red-400 text-xs font-bold rounded">
                      QUARANTINED
                    </span>
                  )}
                  <span className={`px-2.5 py-1 rounded-lg text-xs font-medium ${d.device_type === "unknown" ? "bg-slate-700 text-slate-400" : "bg-surface text-slate-300"}`}>
                    {d.device_type}
                  </span>
                  <button
                    onClick={() => toggleTrust(d)}
                    title={d.is_trusted ? "Trusted — click to untrust" : "Untrusted — click to trust"}
                    className={`p-2 rounded-lg transition-colors ${d.is_trusted ? "bg-emerald-500/15 text-emerald-400 hover:bg-emerald-500/25" : "bg-surface text-slate-500 hover:text-slate-300"}`}
                  >
                    {d.is_trusted ? <ShieldCheck size={18} /> : <ShieldOff size={18} />}
                  </button>
                  <button
                    onClick={() => toggleQuarantine(d)}
                    title={d.is_quarantined ? "Release from quarantine" : "Quarantine this device"}
                    className={`p-2 rounded-lg transition-colors ${d.is_quarantined ? "bg-red-500/20 text-red-400 hover:bg-red-500/30" : "bg-surface text-slate-500 hover:text-orange-400 hover:bg-orange-500/10"}`}
                  >
                    {d.is_quarantined ? <LockOpen size={18} /> : <Lock size={18} />}
                  </button>
                  <button
                    onClick={() => remove(d.device_id)}
                    className="p-2 rounded-lg bg-surface text-slate-500 hover:text-red-400 hover:bg-red-500/10 transition-colors"
                  >
                    <Trash2 size={18} />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
