import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertCircle, Loader2, LocateFixed, MapPin, Navigation, Truck } from "lucide-react";
import { routingApi, tripsApi } from "../api/client";
import { useAuth } from "../context/AuthContext";
import type { GeocodeSuggestion } from "../types";

interface LocationFieldProps {
  id: string;
  label: string;
  value: string;
  placeholder: string;
  biasCoords?: { lat: number; lon: number } | null;
  rightAction?: React.ReactNode;
  onChangeText: (text: string) => void;
  onSelectSuggestion: (item: GeocodeSuggestion) => void;
}

function LocationAutocomplete({
  id,
  label,
  value,
  placeholder,
  biasCoords,
  rightAction,
  onChangeText,
  onSelectSuggestion,
}: LocationFieldProps) {
  const [suggestions, setSuggestions] = useState<GeocodeSuggestion[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const skipNextFetch = useRef(false);

  useEffect(() => {
    if (skipNextFetch.current) {
      skipNextFetch.current = false;
      return;
    }
    const q = value.trim();
    if (q.length < 3) {
      setSuggestions([]);
      setOpen(false);
      return;
    }
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await routingApi.geocode(
          q,
          biasCoords?.lat ?? null,
          biasCoords?.lon ?? null
        );
        setSuggestions(res);
        setOpen(res.length > 0);
      } catch {
        setSuggestions([]);
      } finally {
        setLoading(false);
      }
    }, 350);
    return () => clearTimeout(timer);
  }, [value, biasCoords?.lat, biasCoords?.lon]);

  return (
    <div className="relative">
      <div className="mb-1 flex items-center justify-between gap-2">
        <label
          htmlFor={id}
          className="block text-xs font-medium text-slate-700 dark:text-slate-300"
        >
          {label}
        </label>
        {rightAction}
      </div>
      <div className="relative">
        <MapPin className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
        <input
          id={id}
          type="text"
          value={value}
          onChange={(e) => onChangeText(e.target.value)}
          onFocus={() => {
            if (suggestions.length > 0) setOpen(true);
          }}
          onBlur={() => {
            setTimeout(() => setOpen(false), 180);
          }}
          placeholder={placeholder}
          autoComplete="off"
          className="w-full rounded-lg border border-slate-300 bg-white py-2 pr-8 pl-9 text-sm text-slate-900 focus:border-teal-600 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-white"
        />
        {loading && (
          <Loader2 className="absolute top-2.5 right-3 h-4 w-4 animate-spin text-slate-400" />
        )}
      </div>
      {open && suggestions.length > 0 && (
        <ul className="absolute z-30 mt-1 max-h-56 w-full overflow-auto rounded-lg border border-slate-200 bg-white py-1 shadow-lg dark:border-slate-700 dark:bg-slate-900">
          {suggestions.map((item, idx) => (
            <li key={`${item.lat}-${item.lon}-${idx}`}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => {
                  skipNextFetch.current = true;
                  onSelectSuggestion(item);
                  setOpen(false);
                }}
                className="w-full px-3 py-2 text-left text-xs text-slate-700 hover:bg-teal-50 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                {item.label}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function NewTripPage() {
  const { user } = useAuth();
  const navigate = useNavigate();

  const now = new Date();
  const defaultDate = now.toISOString().slice(0, 10);
  const defaultTime = `${String(now.getHours()).padStart(2, "0")}:00`;

  const [originText, setOriginText] = useState("");
  const [originCoords, setOriginCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [destText, setDestText] = useState("");
  const [destCoords, setDestCoords] = useState<{ lat: number; lon: number } | null>(null);
  const [depDate, setDepDate] = useState(defaultDate);
  const [depTime, setDepTime] = useState(defaultTime);
  const [loadWeight, setLoadWeight] = useState<string>(
    String(user?.default_load_weight_lb ?? 40000)
  );
  const [interval, setInterval] = useState<10 | 25 | 50>(
    user?.default_checkpoint_interval ?? 25
  );

  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [locating, setLocating] = useState(false);

  const handleUseCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser.");
      return;
    }
    setError("");
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const { latitude, longitude } = pos.coords;
        try {
          const res = await routingApi.reverseGeocode(latitude, longitude);
          setOriginText(res.label);
          setOriginCoords({ lat: res.lat, lon: res.lon });
        } catch {
          try {
            const bdcRes = await fetch(
              `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${latitude}&longitude=${longitude}&localityLanguage=en`
            );
            if (bdcRes.ok) {
              const data = await bdcRes.json();
              const parts = [
                data.locality,
                data.city,
                data.principalSubdivision,
                data.countryName,
              ].filter((v, idx, arr) => Boolean(v) && arr.indexOf(v) === idx);
              if (parts.length > 0) {
                setOriginText(parts.join(", "));
                setOriginCoords({ lat: latitude, lon: longitude });
                return;
              }
            }
          } catch {
            // ignore and fall back to coordinates
          }
          setOriginText(`${latitude.toFixed(5)}, ${longitude.toFixed(5)}`);
          setOriginCoords({ lat: latitude, lon: longitude });
        } finally {
          setLocating(false);
        }
      },
      (geoErr) => {
        setLocating(false);
        setError(
          geoErr.code === geoErr.PERMISSION_DENIED
            ? "Location permission denied. Please allow location access in your browser or enter your origin manually."
            : "Unable to determine your current location. Please enter your origin manually."
        );
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setError("");

    if (!originText.trim()) {
      setError("Origin is required.");
      return;
    }
    if (!destText.trim()) {
      setError("Destination is required.");
      return;
    }
    const weightNum = Number(loadWeight);
    if (!Number.isFinite(weightNum) || weightNum <= 0 || weightNum > 200000) {
      setError("Load weight must be a positive number (1 – 200,000 lb).");
      return;
    }
    const localDt = new Date(`${depDate}T${depTime}:00`);
    if (Number.isNaN(localDt.getTime())) {
      setError("Please provide a valid departure date and time.");
      return;
    }

    setSubmitting(true);
    try {
      const trip = await tripsApi.create({
        origin_text: originText.trim(),
        origin_lat: originCoords?.lat ?? null,
        origin_lon: originCoords?.lon ?? null,
        destination_text: destText.trim(),
        destination_lat: destCoords?.lat ?? null,
        destination_lon: destCoords?.lon ?? null,
        departure_datetime: localDt.toISOString(),
        load_weight_lb: Math.round(weightNum),
        checkpoint_interval_miles: interval,
      });
      navigate(`/trips/${trip.id}`);
    } catch (err: any) {
      const data = err?.response?.data;
      const msg =
        data?.detail ||
        data?.origin_text?.[0] ||
        data?.destination_text?.[0] ||
        data?.load_weight_lb?.[0] ||
        "Unable to generate routes. Please verify your inputs and try again.";
      setError(msg);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
          Plan Weather-Aware Route
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Generate up to three driving alternatives, sample Open-Meteo forecasts at your truck&apos;s ETA, and evaluate load-adjusted risks.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        noValidate
        className="space-y-6 rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm dark:border-slate-800/90 dark:bg-[#0b1120]"
      >
        {error && (
          <div
            role="alert"
            className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          <LocationAutocomplete
            id="origin-input"
            label="Origin"
            value={originText}
            placeholder="e.g. Current location or Chicago, IL"
            rightAction={
              <button
                type="button"
                onClick={handleUseCurrentLocation}
                disabled={locating}
                className="inline-flex items-center gap-1 text-[11px] font-semibold text-teal-600 hover:underline disabled:opacity-60 dark:text-teal-400"
              >
                {locating ? (
                  <Loader2 className="h-3 w-3 animate-spin" />
                ) : (
                  <LocateFixed className="h-3 w-3" />
                )}
                {locating ? "Locating..." : "Use Current Location"}
              </button>
            }
            onChangeText={(t) => {
              setOriginText(t);
              setOriginCoords(null);
            }}
            onSelectSuggestion={(item) => {
              setOriginText(item.label);
              setOriginCoords({ lat: item.lat, lon: item.lon });
            }}
          />

          <LocationAutocomplete
            id="destination-input"
            label="Delivery Destination"
            value={destText}
            placeholder="e.g. Bajaj Showroom, Ramanathapuram, Coimbatore"
            biasCoords={originCoords}
            onChangeText={(t) => {
              setDestText(t);
              setDestCoords(null);
            }}
            onSelectSuggestion={(item) => {
              setDestText(item.label);
              setDestCoords({ lat: item.lat, lon: item.lon });
            }}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label
              htmlFor="departure-date"
              className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300"
            >
              Departure date
            </label>
            <input
              id="departure-date"
              type="date"
              required
              value={depDate}
              onChange={(e) => setDepDate(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>

          <div>
            <label
              htmlFor="departure-time"
              className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300"
            >
              Departure time
            </label>
            <input
              id="departure-time"
              type="time"
              required
              value={depTime}
              onChange={(e) => setDepTime(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>

          <div>
            <label
              htmlFor="load-weight"
              className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300"
            >
              Truck / load weight (lb)
            </label>
            <div className="relative">
              <Truck className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
              <input
                id="load-weight"
                type="number"
                min={1}
                max={200000}
                required
                value={loadWeight}
                onChange={(e) => setLoadWeight(e.target.value)}
                className="w-full rounded-lg border border-slate-300 bg-white py-2 pr-3 pl-9 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>
        </div>

        <div>
          <span className="mb-2 block text-xs font-medium text-slate-700 dark:text-slate-300">
            Weather checkpoint interval
          </span>
          <div className="grid grid-cols-3 gap-3">
            {([10, 25, 50] as const).map((val) => (
              <button
                key={val}
                type="button"
                onClick={() => setInterval(val)}
                className={`rounded-lg border px-3 py-2.5 text-sm font-medium transition-colors ${
                  interval === val
                    ? "border-teal-600 bg-teal-50 text-teal-700 dark:border-teal-500 dark:bg-teal-950/50 dark:text-teal-300"
                    : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300"
                }`}
              >
                Every {val} miles
              </button>
            ))}
          </div>
        </div>

        <button
          type="submit"
          disabled={submitting}
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 px-5 py-3 text-sm font-semibold text-white shadow-sm shadow-emerald-600/20 transition-all hover:from-emerald-500 hover:to-teal-500 disabled:opacity-60"
        >
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Generating Routes & Analyzing Weather...
            </>
          ) : (
            <>
              <Navigation className="h-4 w-4" />
              Generate Routes
            </>
          )}
        </button>
      </form>
    </div>
  );
}
