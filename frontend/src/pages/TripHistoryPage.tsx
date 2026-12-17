import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Calendar, Search, Trash2, ArrowRight, History } from "lucide-react";
import { tripsApi } from "../api/client";
import type { TripSummary } from "../types";
import { formatDuration } from "../utils/risk";

export function TripHistoryPage() {
  const [trips, setTrips] = useState<TripSummary[]>([]);
  const [search, setSearch] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [loading, setLoading] = useState(true);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const loadTrips = () => {
    setLoading(true);
    tripsApi
      .list({
        search: search.trim() || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
      })
      .then(setTrips)
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadTrips();
  }, [search, dateFrom, dateTo]);

  const handleDelete = async (id: string) => {
    await tripsApi.remove(id);
    setConfirmDeleteId(null);
    setTrips((prev) => prev.filter((t) => t.id !== id));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            Trip History
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Revisit saved weather-aware routing reports with their original forecast snapshots.
          </p>
        </div>
        <Link
          to="/trips/new"
          className="rounded-xl bg-teal-600 px-4 py-2 text-sm font-semibold text-white hover:bg-teal-700"
        >
          New Trip
        </Link>
      </div>

      {/* Filters */}
      <div className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 sm:grid-cols-3 dark:border-slate-800 dark:bg-slate-900">
        <div className="relative">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search origin or destination..."
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </div>
        <div className="relative">
          <Calendar className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="date"
            aria-label="Filter from date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </div>
        <div className="relative">
          <Calendar className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <input
            type="date"
            aria-label="Filter to date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
          />
        </div>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((n) => (
            <div key={n} className="h-20 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      ) : trips.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900">
          <History className="mx-auto h-10 w-10 text-slate-400" />
          <h2 className="mt-3 text-base font-semibold text-slate-900 dark:text-white">
            No matching trips found
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Adjust your filters or generate a new trip analysis.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {trips.map((trip) => (
            <div
              key={trip.id}
              className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900"
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2 text-sm font-semibold text-slate-900 dark:text-white">
                  <span className="truncate">{trip.origin_text}</span>
                  <ArrowRight className="h-4 w-4 shrink-0 text-slate-400" />
                  <span className="truncate">{trip.destination_text}</span>
                </div>
                <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                  Departs {new Date(trip.departure_datetime).toLocaleString()} &middot;{" "}
                  {trip.load_weight_lb.toLocaleString()} lb &middot;{" "}
                  {trip.route_count} route{trip.route_count === 1 ? "" : "s"}
                  {trip.recommended_distance_miles
                    ? ` · ${trip.recommended_distance_miles.toFixed(1)} mi`
                    : ""}
                  {trip.recommended_duration_seconds
                    ? ` · ${formatDuration(trip.recommended_duration_seconds)}`
                    : ""}
                </div>
              </div>

              <div className="flex items-center gap-2">
                <Link
                  to={`/trips/${trip.id}`}
                  className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  Open Report
                </Link>
                {confirmDeleteId === trip.id ? (
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleDelete(trip.id)}
                      className="rounded-lg bg-rose-600 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-rose-700"
                    >
                      Confirm
                    </button>
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteId(null)}
                      className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs text-slate-600 dark:border-slate-700 dark:text-slate-300"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button
                    type="button"
                    aria-label={`Delete trip ${trip.origin_text} to ${trip.destination_text}`}
                    onClick={() => setConfirmDeleteId(trip.id)}
                    className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
