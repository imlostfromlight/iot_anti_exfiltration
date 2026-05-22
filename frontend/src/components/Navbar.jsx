import { NavLink } from "react-router-dom";
import { LayoutDashboard, Activity, Bell, Cpu, Shield, Camera } from "lucide-react";
import { useEffect, useState } from "react";
import { getUnresolvedCount } from "../api";

const links = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/network", label: "Network", icon: Activity },
  { to: "/alerts", label: "Alerts", icon: Bell },
  { to: "/devices", label: "Devices", icon: Cpu },
  { to: "/camera",  label: "Camera",  icon: Camera },
];

export default function Navbar() {
  const [alertCount, setAlertCount] = useState(0);

  useEffect(() => {
    const fetchCount = () =>
      getUnresolvedCount().then((r) => setAlertCount(r.data.count));
    fetchCount();
    const id = setInterval(fetchCount, 10000);
    return () => clearInterval(id);
  }, []);

  return (
    <aside className="fixed top-0 left-0 h-full w-56 bg-panel border-r border-border flex flex-col">
      <div className="flex items-center gap-2 px-5 py-5 border-b border-border">
        <Shield className="text-emerald-400" size={22} />
        <span className="font-bold text-lg text-white">IoT Safe</span>
      </div>

      <nav className="flex-1 py-4 px-3 space-y-1">
        {links.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? "bg-emerald-500/15 text-emerald-400"
                  : "text-slate-400 hover:text-white hover:bg-white/5"
              }`
            }
          >
            <Icon size={17} />
            {label}
            {label === "Alerts" && alertCount > 0 && (
              <span className="ml-auto bg-red-500 text-white text-xs px-1.5 py-0.5 rounded-full">
                {alertCount}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="px-5 py-4 border-t border-border text-xs text-slate-500">
        IoT Monitoring System
      </div>
    </aside>
  );
}
