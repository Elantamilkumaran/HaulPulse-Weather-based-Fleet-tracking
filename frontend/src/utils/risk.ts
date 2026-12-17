import type { RiskLevel } from "../types";

export const RISK_COLORS: Record<
  RiskLevel,
  { hex: string; badgeClass: string; dotClass: string }
> = {
  Low: {
    hex: "#16a34a",
    badgeClass:
      "bg-emerald-100 text-emerald-800 border-emerald-300 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800",
    dotClass: "bg-emerald-500",
  },
  Moderate: {
    hex: "#d97706",
    badgeClass:
      "bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-800",
    dotClass: "bg-amber-500",
  },
  High: {
    hex: "#ea580c",
    badgeClass:
      "bg-orange-100 text-orange-800 border-orange-300 dark:bg-orange-950/60 dark:text-orange-300 dark:border-orange-800",
    dotClass: "bg-orange-500",
  },
  Severe: {
    hex: "#dc2626",
    badgeClass:
      "bg-red-100 text-red-800 border-red-300 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800",
    dotClass: "bg-red-600",
  },
  "No Travel": {
    hex: "#7f1d1d",
    badgeClass:
      "bg-rose-950 text-rose-100 border-rose-800 dark:bg-rose-900 dark:text-rose-50 dark:border-rose-700",
    dotClass: "bg-rose-900",
  },
  Unavailable: {
    hex: "#64748b",
    badgeClass:
      "bg-slate-200 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300 dark:border-slate-700",
    dotClass: "bg-slate-500",
  },
};

export function formatDuration(seconds: number): string {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.round((seconds % 3600) / 60);
  if (hrs === 0) return `${mins} min`;
  return `${hrs}h ${mins}m`;
}
