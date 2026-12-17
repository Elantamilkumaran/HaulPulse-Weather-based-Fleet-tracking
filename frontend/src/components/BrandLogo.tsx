export function BrandLogo({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
  const box = size === "lg" ? "h-11 w-11" : size === "sm" ? "h-8 w-8" : "h-9 w-9";
  const title = size === "lg" ? "text-xl" : "text-base";

  return (
    <div className="flex items-center gap-2.5">
      <div
        className={`${box} flex shrink-0 items-center justify-center rounded-xl bg-slate-950 ring-1 ring-emerald-500/40 shadow-sm`}
      >
        <svg viewBox="0 0 64 64" className="h-7 w-7" fill="none" aria-hidden="true">
          <defs>
            <linearGradient id="hpMark" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#10b981" />
              <stop offset="100%" stopColor="#06b6d4" />
            </linearGradient>
          </defs>
          <path
            d="M12 35h9l5-14 8 23 6-14 4 5h8"
            stroke="url(#hpMark)"
            strokeWidth="4.6"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="13" cy="35" r="3" fill="#10b981" />
          <circle cx="51" cy="35" r="3" fill="#06b6d4" />
        </svg>
      </div>
      <div>
        <div className={`${title} font-extrabold tracking-tight text-slate-900 dark:text-white`}>
          Haul<span className="text-emerald-600 dark:text-emerald-400">Pulse</span>
        </div>
        <div className="text-[11px] font-medium tracking-wide text-slate-500 dark:text-slate-400">
          Weather-Smart Fleet Routing
        </div>
      </div>
    </div>
  );
}
