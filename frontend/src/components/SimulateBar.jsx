import { useState } from "react";
import { simulateReset } from "../api";

export default function SimulateBar({ actions }) {
  const [loading, setLoading] = useState(null);

  const run = async (label, fn, refresh) => {
    setLoading(label);
    try {
      await fn();
      if (refresh) await refresh();
    } finally {
      setLoading(null);
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-2">
      {actions.map(({ label, fn, refresh, danger }) => (
        <button
          key={label}
          disabled={!!loading}
          onClick={() => run(label, fn, refresh)}
          className={`px-3 py-1.5 text-sm rounded-lg font-medium transition-colors disabled:opacity-50 ${
            danger
              ? "bg-red-600 hover:bg-red-500 text-white"
              : "bg-slate-700 hover:bg-slate-600 text-slate-200"
          }`}
        >
          {loading === label ? "..." : label}
        </button>
      ))}
    </div>
  );
}
