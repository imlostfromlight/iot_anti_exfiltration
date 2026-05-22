export default function StatCard({ label, value, unit = "", color = "text-white", icon: Icon }) {
  return (
    <div className="bg-panel border border-border rounded-xl p-5">
      <div className="flex items-center justify-between mb-3">
        <span className="text-sm text-slate-400">{label}</span>
        {Icon && <Icon size={18} className="text-slate-500" />}
      </div>
      <div className={`text-3xl font-bold ${color}`}>
        {value}
        {unit && <span className="text-lg ml-1 text-slate-400">{unit}</span>}
      </div>
    </div>
  );
}
