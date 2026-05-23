import { useEffect, useState, useCallback } from "react";
import { getAlerts, resolveAlert, simulateAlerts, simulateAttack } from "../api";
import { useWS } from "../hooks/useWS";
import SimulateBar from "../components/SimulateBar";
import { CheckCircle, AlertTriangle, AlertOctagon, Info } from "lucide-react";

const fmt = (ts) => new Date(ts).toLocaleString();

const severityMeta = {
  CRITICAL: { color: "text-red-400 bg-red-500/15", icon: AlertOctagon },
  HIGH:     { color: "text-red-400 bg-red-500/15", icon: AlertOctagon },
  MEDIUM:   { color: "text-yellow-400 bg-yellow-500/15", icon: AlertTriangle },
  LOW:      { color: "text-blue-400 bg-blue-500/15", icon: Info },
};

export default function AlertLog() {
  const [alerts, setAlerts] = useState([]);
  const [showResolved, setShowResolved] = useState(false);

  const load = useCallback(() => {
    getAlerts({ resolved: showResolved ? undefined : false, limit: 100 })
      .then((r) => setAlerts(r.data));
  }, [showResolved]);

  useEffect(() => { load(); }, [load]);

  useWS(
    useCallback((msg) => {
      if (msg.type === "network" && msg.alert) load();
    }, [load])
  );

  const resolve = async (id) => {
    await resolveAlert(id);
    load();
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-white">Alert Log</h1>
        <div className="flex items-center gap-4">
          <SimulateBar actions={[
            { label: "Add Sample Alerts", fn: simulateAlerts, refresh: load },
            { label: "Trigger Attack Alert", fn: simulateAttack, refresh: load, danger: true },
          ]} />
          <label className="flex items-center gap-2 text-sm text-slate-400 cursor-pointer">
            <input
              type="checkbox"
              checked={showResolved}
              onChange={(e) => setShowResolved(e.target.checked)}
            />
            Show resolved
          </label>
        </div>
      </div>

      {alerts.length === 0 ? (
        <div className="bg-panel border border-border rounded-xl p-12 text-center">
          <CheckCircle className="mx-auto mb-3 text-emerald-400" size={40} />
          <p className="text-slate-400">No active alerts</p>
        </div>
      ) : (
        <div className="space-y-3">
          {alerts.map((alert) => {
            const meta = severityMeta[alert.severity] ?? severityMeta.LOW;
            const Icon = meta.icon;
            return (
              <div
                key={alert.id}
                className={`bg-panel border border-border rounded-xl p-4 flex items-start gap-4 ${alert.is_resolved ? "opacity-50" : ""}`}
              >
                <div className={`p-2 rounded-lg ${meta.color.split(" ")[1]}`}>
                  <Icon size={20} className={meta.color.split(" ")[0]} />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className={`text-xs font-bold px-2 py-0.5 rounded ${meta.color}`}>
                      {alert.severity}
                    </span>
                    <span className="text-xs bg-surface px-2 py-0.5 rounded text-slate-400 font-mono">
                      {alert.alert_type}
                    </span>
                    <span className="text-xs text-slate-500 font-mono">{alert.device_id}</span>
                  </div>
                  <p className="mt-1.5 text-sm text-slate-300">{alert.description}</p>
                  <p className="mt-1 text-xs text-slate-500">{fmt(alert.timestamp)}</p>
                </div>
                {!alert.is_resolved && (
                  <button
                    onClick={() => resolve(alert.id)}
                    className="shrink-0 px-3 py-1.5 text-xs bg-surface hover:bg-slate-700 text-slate-400 rounded-lg transition-colors"
                  >
                    Resolve
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
