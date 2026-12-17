import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Info,
  Wind,
  CloudRain,
  Snowflake,
} from "lucide-react";
import { tripsApi } from "../api/client";
import { ForecastSlider } from "../components/ForecastSlider";
import { RiskBadge } from "../components/RiskBadge";
import { RouteComparisonCard } from "../components/RouteComparisonCard";
import { getCheckpointDisplayState, RouteMap } from "../components/RouteMap";
import type { RouteCheckpoint, TripDetail } from "../types";

export function TripResultsPage() {
  const { tripId } = useParams<{ tripId: string }>();
  const [trip, setTrip] = useState<TripDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [selectedRouteId, setSelectedRouteId] = useState<string>("");
  const [selectedCheckpoint, setSelectedCheckpoint] = useState<RouteCheckpoint | null>(
    null
  );
  const [forecastMode, setForecastMode] = useState<"eta" | "slider">("eta");
  const [forecastOffsetHours, setForecastOffsetHours] = useState<number>(0);

  useEffect(() => {
    if (!tripId) return;
    setLoading(true);
    tripsApi
      .get(tripId)
      .then((data) => {
        setTrip(data);
        const initialRoute =
          data.routes.find((r) => r.is_recommended) || data.routes[0];
        if (initialRoute) {
          setSelectedRouteId(initialRoute.id);
          setSelectedCheckpoint(initialRoute.checkpoints[0] || null);
        }
      })
      .catch(() => setError("Unable to load trip report."))
      .finally(() => setLoading(false));
  }, [tripId]);

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-20 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
        <div className="h-[440px] animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
      </div>
    );
  }

  if (error || !trip) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
        {error || "Trip not found."}
      </div>
    );
  }

  const activeRoute =
    trip.routes.find((r) => r.id === selectedRouteId) || trip.routes[0];

  const cpState = selectedCheckpoint
    ? getCheckpointDisplayState(selectedCheckpoint, forecastMode, forecastOffsetHours)
    : null;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/trips/history"
            className="mb-2 inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-800 dark:text-slate-400 dark:hover:text-slate-200"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Trip History
          </Link>
          <h1 className="text-xl font-bold text-slate-900 dark:text-white sm:text-2xl">
            {trip.origin_text} &rarr; {trip.destination_text}
          </h1>
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Departure: {new Date(trip.departure_datetime).toLocaleString()} &middot; Load:{" "}
            {trip.load_weight_lb.toLocaleString()} lb &middot; Interval:{" "}
            {trip.checkpoint_interval_miles} mi &middot; Saved:{" "}
            {new Date(trip.created_at).toLocaleString()}
          </p>
        </div>
      </div>

      {/* Recommendation or No-Travel Banner */}
      <div
        className={`flex items-start gap-3 rounded-xl border p-4 text-sm ${
          trip.has_safe_route
            ? "border-emerald-200 bg-emerald-50 text-emerald-900 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-200"
            : "border-rose-300 bg-rose-50 text-rose-900 dark:border-rose-800 dark:bg-rose-950/50 dark:text-rose-200"
        }`}
      >
        {trip.has_safe_route ? (
          <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600 dark:text-emerald-400" />
        ) : (
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600 dark:text-rose-400" />
        )}
        <div>
          <div className="font-semibold">
            {trip.has_safe_route ? "Route Recommendation" : "No Safe Route Available"}
          </div>
          <div className="mt-0.5 text-xs leading-relaxed">
            {trip.recommendation_summary}
          </div>
        </div>
      </div>

      {/* Routing Note if fewer than 3 routes */}
      {trip.routing_note && (
        <div className="flex items-start gap-2.5 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900 dark:border-sky-900 dark:bg-sky-950/40 dark:text-sky-200">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{trip.routing_note}</span>
        </div>
      )}

      {/* Map + Route Comparison */}
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <RouteMap
            routes={trip.routes}
            selectedRouteId={activeRoute?.id || ""}
            selectedCheckpointId={selectedCheckpoint?.id || null}
            forecastMode={forecastMode}
            forecastOffsetHours={forecastOffsetHours}
            onSelectCheckpoint={(cp) => setSelectedCheckpoint(cp)}
          />

          <ForecastSlider
            mode={forecastMode}
            offsetHours={forecastOffsetHours}
            departureIso={trip.departure_datetime}
            onModeChange={setForecastMode}
            onOffsetChange={setForecastOffsetHours}
          />
        </div>

        <div className="space-y-3">
          <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
            Route Alternatives ({trip.routes.length})
          </h2>
          {trip.routes.map((route) => (
            <RouteComparisonCard
              key={route.id}
              route={route}
              isSelected={route.id === activeRoute?.id}
              onSelect={() => {
                setSelectedRouteId(route.id);
                setSelectedCheckpoint(route.checkpoints[0] || null);
              }}
            />
          ))}

          {/* Selected Checkpoint Detail */}
          {selectedCheckpoint && cpState && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-white">
                  Checkpoint #{selectedCheckpoint.checkpoint_number} (
                  {selectedCheckpoint.distance_miles} mi)
                </h3>
                <RiskBadge risk={cpState.final_risk} size="md" />
              </div>
              <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                {cpState.timestamp_label}
              </div>

              {cpState.forecast_available ? (
                <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
                  <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-950">
                    <div className="flex items-center gap-1 text-slate-400">
                      <Wind className="h-3.5 w-3.5" /> Wind
                    </div>
                    <div className="mt-1 font-semibold text-slate-800 dark:text-slate-200">
                      {cpState.wind_speed_mph ?? "—"} mph
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-950">
                    <div className="flex items-center gap-1 text-slate-400">
                      <CloudRain className="h-3.5 w-3.5" /> Rain
                    </div>
                    <div className="mt-1 font-semibold text-slate-800 dark:text-slate-200">
                      {cpState.rain_in_hr ?? "—"} in/hr
                    </div>
                  </div>
                  <div className="rounded-lg bg-slate-50 p-2 dark:bg-slate-950">
                    <div className="flex items-center gap-1 text-slate-400">
                      <Snowflake className="h-3.5 w-3.5" /> Snow
                    </div>
                    <div className="mt-1 font-semibold text-slate-800 dark:text-slate-200">
                      {cpState.snowfall_in_hr ?? "—"} in/hr
                    </div>
                  </div>
                </div>
              ) : (
                <p className="mt-2 text-xs text-amber-600 dark:text-amber-400">
                  {selectedCheckpoint.unavailable_reason ||
                    "Weather forecast unavailable for this timestamp."}
                </p>
              )}

              {forecastMode === "eta" &&
                selectedCheckpoint.load_adjustment_reason && (
                  <p className="mt-2 rounded-lg bg-amber-50 px-2.5 py-1.5 text-xs text-amber-800 dark:bg-amber-950/40 dark:text-amber-300">
                    Load rule applied: {selectedCheckpoint.load_adjustment_reason}
                  </p>
                )}
            </div>
          )}
        </div>
      </div>

      {/* Checkpoints Table */}
      {activeRoute && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="border-b border-slate-200 px-5 py-3.5 dark:border-slate-800">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Weather Checkpoints — {activeRoute.route_label}
            </h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 dark:bg-slate-950 dark:text-slate-400">
                <tr>
                  <th className="px-4 py-2.5">#</th>
                  <th className="px-4 py-2.5">Distance</th>
                  <th className="px-4 py-2.5">Time</th>
                  <th className="px-4 py-2.5">Condition</th>
                  <th className="px-4 py-2.5">Wind</th>
                  <th className="px-4 py-2.5">Rain</th>
                  <th className="px-4 py-2.5">Snow</th>
                  <th className="px-4 py-2.5">Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {activeRoute.checkpoints.map((cp) => {
                  const st = getCheckpointDisplayState(
                    cp,
                    forecastMode,
                    forecastOffsetHours
                  );
                  return (
                    <tr
                      key={cp.id}
                      onClick={() => setSelectedCheckpoint(cp)}
                      className={`cursor-pointer transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/40 ${
                        selectedCheckpoint?.id === cp.id
                          ? "bg-teal-50/50 dark:bg-teal-950/20"
                          : ""
                      }`}
                    >
                      <td className="px-4 py-2.5 font-medium">{cp.checkpoint_number}</td>
                      <td className="px-4 py-2.5">{cp.distance_miles} mi</td>
                      <td className="px-4 py-2.5 text-slate-500 dark:text-slate-400">
                        {st.timestamp_label}
                      </td>
                      <td className="px-4 py-2.5">{st.weather_condition}</td>
                      <td className="px-4 py-2.5">
                        {st.wind_speed_mph !== null ? `${st.wind_speed_mph} mph` : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        {st.rain_in_hr !== null ? `${st.rain_in_hr} in/hr` : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        {st.snowfall_in_hr !== null ? `${st.snowfall_in_hr} in/hr` : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        <RiskBadge risk={st.final_risk} />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
