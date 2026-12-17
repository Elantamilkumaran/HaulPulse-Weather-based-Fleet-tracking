import { AlertTriangle, CheckCircle2, Clock, Navigation } from "lucide-react";
import type { TripRoute } from "../types";
import { formatDuration } from "../utils/risk";

interface RouteComparisonCardProps {
  route: TripRoute;
  isSelected: boolean;
  onSelect: () => void;
}

export function RouteComparisonCard({
  route,
  isSelected,
  onSelect,
}: RouteComparisonCardProps) {
  const total = Math.max(route.distance_miles, 0.01);
  const pct = (val: number) => `${Math.min(100, (val / total) * 100).toFixed(1)}%`;

  return (
    <button
      type="button"
      onClick={onSelect}
      className={`w-full rounded-xl border p-4 text-left transition-all ${
        isSelected
          ? "border-teal-600 bg-teal-50/40 ring-2 ring-teal-600/20 dark:border-teal-500 dark:bg-teal-950/20"
          : "border-slate-200 bg-white hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-base font-bold text-slate-900 dark:text-white">
              {route.route_label}
            </span>
            <span className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              Rank #{route.recommendation_rank}
            </span>
          </div>
          <div className="mt-1 flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1">
              <Navigation className="h-3.5 w-3.5" />
              {route.distance_miles.toFixed(1)} mi
            </span>
            <span className="inline-flex items-center gap-1">
              <Clock className="h-3.5 w-3.5" />
              {formatDuration(route.duration_seconds)}
            </span>
          </div>
        </div>

        {route.is_recommended ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Recommended
          </span>
        ) : route.no_travel_miles > 0 ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-rose-100 px-2.5 py-1 text-xs font-semibold text-rose-800 dark:bg-rose-950 dark:text-rose-300">
            <AlertTriangle className="h-3.5 w-3.5" />
            Unsafe
          </span>
        ) : null}
      </div>

      {/* Risk Distribution Bar */}
      <div className="mt-3 flex h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
        <div style={{ width: pct(route.low_risk_miles) }} className="bg-emerald-500" />
        <div style={{ width: pct(route.moderate_risk_miles) }} className="bg-amber-500" />
        <div style={{ width: pct(route.high_risk_miles) }} className="bg-orange-500" />
        <div style={{ width: pct(route.severe_risk_miles) }} className="bg-red-600" />
        <div style={{ width: pct(route.no_travel_miles) }} className="bg-rose-900" />
        <div style={{ width: pct(route.unavailable_miles) }} className="bg-slate-400" />
      </div>

      <div className="mt-2.5 grid grid-cols-3 gap-1.5 text-[11px] text-slate-600 dark:text-slate-300">
        <div>Low: {route.low_risk_miles.toFixed(1)} mi</div>
        <div>Mod: {route.moderate_risk_miles.toFixed(1)} mi</div>
        <div>High: {route.high_risk_miles.toFixed(1)} mi</div>
        <div>Severe: {route.severe_risk_miles.toFixed(1)} mi</div>
        <div>No Travel: {route.no_travel_miles.toFixed(1)} mi</div>
        <div>Avg Risk: {route.average_risk !== null ? route.average_risk.toFixed(2) : "N/A"}</div>
      </div>

      <p className="mt-2.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
        {route.rank_explanation}
      </p>
    </button>
  );
}
