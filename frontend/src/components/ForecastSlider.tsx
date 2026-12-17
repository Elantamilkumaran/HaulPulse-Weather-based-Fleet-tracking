import { Clock } from "lucide-react";

interface ForecastSliderProps {
  mode: "eta" | "slider";
  offsetHours: number;
  departureIso: string;
  onModeChange: (mode: "eta" | "slider") => void;
  onOffsetChange: (hours: number) => void;
}

export function ForecastSlider({
  mode,
  offsetHours,
  departureIso,
  onModeChange,
  onOffsetChange,
}: ForecastSliderProps) {
  const depDate = new Date(departureIso);
  const selectedTime = new Date(depDate.getTime() + offsetHours * 3600 * 1000);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Clock className="h-4 w-4 text-teal-600 dark:text-teal-400" />
          <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
            Corridor Weather Heatmap & 0–48h Forecast Slider
          </h3>
        </div>

        <div className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5 dark:border-slate-700 dark:bg-slate-800">
          <button
            type="button"
            onClick={() => onModeChange("eta")}
            className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
              mode === "eta"
                ? "bg-white text-slate-900 shadow-xs dark:bg-slate-700 dark:text-white"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
            }`}
          >
            Truck ETA Mode
          </button>
          <button
            type="button"
            onClick={() => onModeChange("slider")}
            className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
              mode === "slider"
                ? "bg-white text-slate-900 shadow-xs dark:bg-slate-700 dark:text-white"
                : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
            }`}
          >
            0–48h Forecast Slider
          </button>
        </div>
      </div>

      <div className="mt-3 space-y-2">
        <div className="flex items-center justify-between text-xs text-slate-600 dark:text-slate-300">
          <span>
            {mode === "eta" ? (
              <>Showing forecast at each checkpoint&apos;s estimated truck arrival time</>
            ) : (
              <>
                Forecast offset: <strong>+{offsetHours}h</strong> from departure (
                {selectedTime.toLocaleString()})
              </>
            )}
          </span>
          <span className="text-[11px] text-slate-400">0h – 48h (2h steps)</span>
        </div>

        <input
          type="range"
          min={0}
          max={48}
          step={2}
          value={offsetHours}
          aria-label="Forecast hours from departure"
          onChange={(e) => {
            if (mode !== "slider") onModeChange("slider");
            onOffsetChange(Number(e.target.value));
          }}
          className="h-2 w-full cursor-pointer accent-teal-600"
        />

        <div className="flex justify-between text-[11px] text-slate-400">
          <span>+0h</span>
          <span>+12h</span>
          <span>+24h</span>
          <span>+36h</span>
          <span>+48h</span>
        </div>
      </div>
    </div>
  );
}
