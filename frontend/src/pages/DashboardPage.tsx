import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  PlusCircle,
  Route,
  ShieldAlert,
} from "lucide-react";
import { tripsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { DashboardSummary } from "../types";
import { formatDuration } from "../utils/risk";

export function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    tripsApi
      .dashboard()
      .then(setData)
      .catch(() => setError("Unable to load dashboard summary."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-24 animate-pulse rounded-2xl bg-slate-200 dark:bg-slate-800" />
        <div className="grid gap-4 sm:grid-cols-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-28 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Welcome Command Banner */}
      <div className="relative overflow-hidden rounded-2xl border border-slate-200/90 bg-white p-6 shadow-xs dark:border-slate-800/90 dark:bg-[#0b1120]">
        <div className="pointer-events-none absolute -top-24 -right-24 h-56 w-56 rounded-full bg-emerald-500/10 blur-3xl" />
        <div className="relative flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/25 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 dark:text-emerald-300">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Live Corridor Intelligence
            </div>
            <h1 className="mt-2.5 text-2xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Welcome back{user?.first_name ? `, ${user.first_name}` : ""}
            </h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Compare multi-corridor truck routes against checkpoint forecasts and load-weight thresholds.
            </p>
          </div>
          <Link
            to="/trips/new"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-5 py-2.5 text-sm font-semibold text-white shadow-sm shadow-emerald-600/20 transition-all hover:from-emerald-500 hover:to-teal-500"
          >
            <PlusCircle className="h-4 w-4" />
            New Trip Analysis
          </Link>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Metrics */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xs dark:border-slate-800/90 dark:bg-[#0b1120]">
          <div className="flex items-center justify-between text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            <span>Total Trips Analyzed</span>
            <span className="rounded-lg bg-teal-500/10 p-1.5 text-teal-600 dark:text-teal-400">
              <Route className="h-4 w-4" />
            </span>
          </div>
          <div className="tabular-nums mt-3 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            {data?.total_trips ?? 0}
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xs dark:border-slate-800/90 dark:bg-[#0b1120]">
          <div className="flex items-center justify-between text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            <span>Low-Risk Miles</span>
            <span className="rounded-lg bg-emerald-500/10 p-1.5 text-emerald-600 dark:text-emerald-400">
              <CheckCircle2 className="h-4 w-4" />
            </span>
          </div>
          <div className="tabular-nums mt-3 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            {data?.risk_summary.low_miles.toFixed(1) ?? "0.0"} <span className="text-base font-semibold text-slate-400">mi</span>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200/90 bg-white p-5 shadow-xs dark:border-slate-800/90 dark:bg-[#0b1120]">
          <div className="flex items-center justify-between text-xs font-semibold tracking-wide text-slate-500 uppercase dark:text-slate-400">
            <span>Elevated Risk Miles</span>
            <span className="rounded-lg bg-orange-500/10 p-1.5 text-orange-600 dark:text-orange-400">
              <ShieldAlert className="h-4 w-4" />
            </span>
          </div>
          <div className="tabular-nums mt-3 text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            {(
              (data?.risk_summary.high_miles ?? 0) +
              (data?.risk_summary.severe_miles ?? 0) +
              (data?.risk_summary.no_travel_miles ?? 0)
            ).toFixed(1)}{" "}
            <span className="text-base font-semibold text-slate-400">mi</span>
          </div>
        </div>
      </div>

      {/* Latest Recommendation */}
      {data?.latest_trip ? (
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Latest Recommendation
            </h2>
            <Link
              to={`/trips/${data.latest_trip.id}`}
              className="inline-flex items-center gap-1 text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400"
            >
              Open full report <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="mt-3 flex flex-wrap items-center gap-2 text-sm font-medium text-slate-800 dark:text-slate-200">
            <span>{data.latest_trip.origin_text}</span>
            <ArrowRight className="h-4 w-4 text-slate-400" />
            <span>{data.latest_trip.destination_text}</span>
          </div>
          <p
            className={`mt-2 flex items-center gap-2 text-xs ${
              data.latest_trip.has_safe_route
                ? "text-emerald-700 dark:text-emerald-300"
                : "text-rose-700 dark:text-rose-300"
            }`}
          >
            {data.latest_trip.has_safe_route ? (
              <CheckCircle2 className="h-4 w-4 shrink-0" />
            ) : (
              <AlertTriangle className="h-4 w-4 shrink-0" />
            )}
            {data.latest_trip.recommendation_summary}
          </p>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900">
          <Route className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
            No trips analyzed yet
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Create your first weather-aware truck route to compare alternatives, checkpoints, and load risks.
          </p>
          <Link
            to="/trips/new"
            className="mt-4 inline-flex items-center gap-2 rounded-lg bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-700"
          >
            <PlusCircle className="h-4 w-4" />
            Plan First Trip
          </Link>
        </div>
      )}

      {/* Recent Trips */}
      {data && data.recent_trips.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4 dark:border-slate-800">
            <h2 className="text-sm font-semibold text-slate-900 dark:text-white">
              Recent Trips
            </h2>
            <Link
              to="/trips/history"
              className="text-xs font-semibold text-teal-600 hover:underline dark:text-teal-400"
            >
              View all
            </Link>
          </div>
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {data.recent_trips.map((trip) => (
              <Link
                key={trip.id}
                to={`/trips/${trip.id}`}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-3.5 transition-colors hover:bg-slate-50 dark:hover:bg-slate-800/40"
              >
                <div className="min-w-0">
                  <div className="truncate text-sm font-medium text-slate-900 dark:text-white">
                    {trip.origin_text} &rarr; {trip.destination_text}
                  </div>
                  <div className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                    Departs {new Date(trip.departure_datetime).toLocaleString()} &middot;{" "}
                    {trip.load_weight_lb.toLocaleString()} lb &middot; {trip.checkpoint_interval_miles} mi interval
                  </div>
                </div>
                <div className="text-right text-xs">
                  <div className="font-semibold text-slate-800 dark:text-slate-200">
                    {trip.recommended_route_label || "Unsafe"}
                  </div>
                  {trip.recommended_duration_seconds ? (
                    <div className="text-slate-500 dark:text-slate-400">
                      {trip.recommended_distance_miles?.toFixed(1)} mi &middot;{" "}
                      {formatDuration(trip.recommended_duration_seconds)}
                    </div>
                  ) : null}
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
