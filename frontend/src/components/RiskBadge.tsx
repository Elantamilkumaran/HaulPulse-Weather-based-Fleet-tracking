import type { RiskLevel } from "../types";
import { RISK_COLORS } from "../utils/risk";

export function RiskBadge({
  risk,
  size = "sm",
}: {
  risk: RiskLevel;
  size?: "sm" | "md";
}) {
  const style = RISK_COLORS[risk] || RISK_COLORS.Unavailable;
  const sizeClass =
    size === "md" ? "px-2.5 py-1 text-xs" : "px-2 py-0.5 text-[11px]";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border font-semibold ${sizeClass} ${style.badgeClass}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${style.dotClass}`} />
      {risk}
    </span>
  );
}
