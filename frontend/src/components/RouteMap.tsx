import { useEffect, useMemo } from "react";
import {
  CircleMarker,
  MapContainer,
  Polyline,
  Popup,
  TileLayer,
  useMap,
} from "react-leaflet";
import L from "leaflet";
import type { RiskLevel, RouteCheckpoint, TripRoute } from "../types";
import { RISK_COLORS } from "../utils/risk";
import { RiskBadge } from "./RiskBadge";

const ROUTE_BASE_COLORS = ["#0d9488", "#2563eb", "#7c3aed"];

interface RouteMapProps {
  routes: TripRoute[];
  selectedRouteId: string;
  selectedCheckpointId: string | null;
  forecastMode: "eta" | "slider";
  forecastOffsetHours: number;
  onSelectCheckpoint: (cp: RouteCheckpoint) => void;
}

function FitBounds({ geometry }: { geometry: [number, number][] }) {
  const map = useMap();
  useEffect(() => {
    if (geometry.length >= 2) {
      const bounds = L.latLngBounds(geometry.map(([lat, lon]) => [lat, lon]));
      map.fitBounds(bounds, { padding: [36, 36] });
    }
  }, [geometry, map]);
  return null;
}

export function getCheckpointDisplayState(
  cp: RouteCheckpoint,
  mode: "eta" | "slider",
  offsetHours: number
): {
  wind_speed_mph: number | null;
  rain_in_hr: number | null;
  snowfall_in_hr: number | null;
  weather_condition: string;
  final_risk: RiskLevel;
  forecast_available: boolean;
  timestamp_label: string;
} {
  if (mode === "eta" || !cp.forecast_timeline || cp.forecast_timeline.length === 0) {
    return {
      wind_speed_mph: cp.wind_speed_mph,
      rain_in_hr: cp.rain_in_hr,
      snowfall_in_hr: cp.snowfall_in_hr,
      weather_condition: cp.weather_condition,
      final_risk: cp.final_risk,
      forecast_available: cp.forecast_available,
      timestamp_label: new Date(cp.estimated_arrival_time).toLocaleString(),
    };
  }
  const match =
    cp.forecast_timeline.find((s) => s.offset_hour === offsetHours) ||
    cp.forecast_timeline[0];
  return {
    wind_speed_mph: match.wind_speed_mph,
    rain_in_hr: match.rain_in_hr,
    snowfall_in_hr: match.snowfall_in_hr,
    weather_condition: match.weather_condition,
    final_risk: match.final_risk,
    forecast_available: match.forecast_available,
    timestamp_label: new Date(match.timestamp).toLocaleString(),
  };
}

export function RouteMap({
  routes,
  selectedRouteId,
  selectedCheckpointId,
  forecastMode,
  forecastOffsetHours,
  onSelectCheckpoint,
}: RouteMapProps) {
  const activeRoute =
    routes.find((r) => r.id === selectedRouteId) || routes[0] || null;

  const allCoords = useMemo(() => {
    const pts: [number, number][] = [];
    routes.forEach((r) => r.geometry.forEach((p) => pts.push(p)));
    return pts;
  }, [routes]);

  // Build corridor heatmap segments between consecutive checkpoints of the active route
  const heatmapSegments = useMemo(() => {
    if (!activeRoute || activeRoute.checkpoints.length < 2) return [];
    const cps = activeRoute.checkpoints;
    const segments: {
      positions: [number, number][];
      risk: RiskLevel;
      key: string;
    }[] = [];

    for (let i = 0; i < cps.length - 1; i++) {
      const curr = cps[i];
      const next = cps[i + 1];
      const currState = getCheckpointDisplayState(
        curr,
        forecastMode,
        forecastOffsetHours
      );
      const nextState = getCheckpointDisplayState(
        next,
        forecastMode,
        forecastOffsetHours
      );

      let segRisk: RiskLevel = currState.final_risk;
      if (!currState.forecast_available || !nextState.forecast_available) {
        segRisk = "Unavailable";
      } else {
        const order: Record<RiskLevel, number> = {
          Low: 1,
          Moderate: 2,
          High: 3,
          Severe: 4,
          "No Travel": 5,
          Unavailable: 0,
        };
        segRisk =
          order[nextState.final_risk] > order[currState.final_risk]
            ? nextState.final_risk
            : currState.final_risk;
      }

      segments.push({
        key: `${curr.id}-${next.id}`,
        positions: [
          [curr.latitude, curr.longitude],
          [next.latitude, next.longitude],
        ],
        risk: segRisk,
      });
    }
    return segments;
  }, [activeRoute, forecastMode, forecastOffsetHours]);

  const center: [number, number] = allCoords[0] || [39.8283, -98.5795];

  return (
    <div className="space-y-2">
      <div className="relative h-[440px] w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800">
        <MapContainer
          center={center}
          zoom={6}
          className="h-full w-full"
          scrollWheelZoom={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors | Weather: <a href="https://open-meteo.com/">Open-Meteo</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <FitBounds geometry={allCoords} />

          {/* Background route alternatives */}
          {routes.map((route, idx) => {
            const isSelected = activeRoute?.id === route.id;
            return (
              <Polyline
                key={route.id}
                positions={route.geometry}
                pathOptions={{
                  color: ROUTE_BASE_COLORS[idx % ROUTE_BASE_COLORS.length],
                  weight: isSelected ? 6 : 3,
                  opacity: isSelected ? 0.35 : 0.45,
                  dashArray: isSelected ? undefined : "6 6",
                }}
              />
            );
          })}

          {/* Corridor weather-risk heatmap overlay on active route */}
          {heatmapSegments.map((seg) => (
            <Polyline
              key={seg.key}
              positions={seg.positions}
              pathOptions={{
                color: RISK_COLORS[seg.risk].hex,
                weight: 7,
                opacity: 0.9,
              }}
            />
          ))}

          {/* Checkpoint markers on active route */}
          {activeRoute?.checkpoints.map((cp) => {
            const state = getCheckpointDisplayState(
              cp,
              forecastMode,
              forecastOffsetHours
            );
            const isCpSelected = selectedCheckpointId === cp.id;
            return (
              <CircleMarker
                key={cp.id}
                center={[cp.latitude, cp.longitude]}
                radius={isCpSelected ? 9 : 6}
                pathOptions={{
                  color: "#ffffff",
                  weight: isCpSelected ? 3 : 2,
                  fillColor: RISK_COLORS[state.final_risk].hex,
                  fillOpacity: 1,
                }}
                eventHandlers={{
                  click: () => onSelectCheckpoint(cp),
                }}
              >
                <Popup>
                  <div className="min-w-[190px] space-y-1 text-xs text-slate-800">
                    <div className="flex items-center justify-between gap-2 font-semibold">
                      <span>
                        Checkpoint #{cp.checkpoint_number} ({cp.distance_miles} mi)
                      </span>
                      <RiskBadge risk={state.final_risk} />
                    </div>
                    <div className="text-slate-500">{state.timestamp_label}</div>
                    {state.forecast_available ? (
                      <div className="space-y-0.5 pt-1">
                        <div>Condition: {state.weather_condition}</div>
                        <div>Wind: {state.wind_speed_mph ?? "—"} mph</div>
                        <div>Rain: {state.rain_in_hr ?? "—"} in/hr</div>
                        <div>Snow: {state.snowfall_in_hr ?? "—"} in/hr</div>
                      </div>
                    ) : (
                      <div className="pt-1 text-amber-700">
                        Forecast unavailable for this timestamp.
                      </div>
                    )}
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>

      {/* Legend + Honest Heatmap Attribution */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center gap-3">
          {(["Low", "Moderate", "High", "Severe", "No Travel", "Unavailable"] as RiskLevel[]).map(
            (lvl) => (
              <span key={lvl} className="inline-flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: RISK_COLORS[lvl].hex }}
                />
                {lvl}
              </span>
            )
          )}
        </div>
        <span className="text-[11px] text-slate-400 dark:text-slate-500">
          Corridor heatmap reflects sampled checkpoint measurements (not live radar).
        </span>
      </div>
    </div>
  );
}
