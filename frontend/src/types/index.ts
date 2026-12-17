export type RiskLevel =
  | "Low"
  | "Moderate"
  | "High"
  | "Severe"
  | "No Travel"
  | "Unavailable";

export interface User {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  company_name: string;
  default_load_weight_lb: number;
  default_checkpoint_interval: 10 | 25 | 50;
  date_joined: string;
}

export interface GeocodeSuggestion {
  label: string;
  lat: number;
  lon: number;
  provider: string;
}

export interface ForecastSlot {
  offset_hour: number;
  timestamp: string;
  wind_speed_mph: number | null;
  rain_in_hr: number | null;
  snowfall_in_hr: number | null;
  weather_condition: string;
  weather_risk: RiskLevel;
  final_risk: RiskLevel;
  forecast_available: boolean;
}

export interface RouteCheckpoint {
  id: string;
  checkpoint_number: number;
  latitude: number;
  longitude: number;
  distance_miles: number;
  estimated_arrival_time: string;
  forecast_timestamp: string | null;
  wind_speed_mph: number | null;
  rain_in_hr: number | null;
  snowfall_in_hr: number | null;
  weather_condition: string;
  weather_risk: RiskLevel;
  final_risk: RiskLevel;
  load_adjustment_reason: string | null;
  forecast_available: boolean;
  unavailable_reason: string | null;
  forecast_timeline: ForecastSlot[];
}

export interface TripRoute {
  id: string;
  route_label: string;
  distance_miles: number;
  duration_seconds: number;
  estimated_arrival_time: string;
  geometry: [number, number][];
  low_risk_miles: number;
  moderate_risk_miles: number;
  high_risk_miles: number;
  severe_risk_miles: number;
  no_travel_miles: number;
  unavailable_miles: number;
  average_risk: number | null;
  recommendation_rank: number;
  is_recommended: boolean;
  rank_explanation: string;
  checkpoints: RouteCheckpoint[];
}

export interface TripDetail {
  id: string;
  origin_text: string;
  origin_lat: number;
  origin_lon: number;
  destination_text: string;
  destination_lat: number;
  destination_lon: number;
  departure_datetime: string;
  load_weight_lb: number;
  checkpoint_interval_miles: 10 | 25 | 50;
  has_safe_route: boolean;
  recommended_route_id: string | null;
  recommendation_summary: string;
  routing_note: string;
  created_at: string;
  routes: TripRoute[];
}

export interface TripSummary {
  id: string;
  origin_text: string;
  destination_text: string;
  departure_datetime: string;
  load_weight_lb: number;
  checkpoint_interval_miles: 10 | 25 | 50;
  has_safe_route: boolean;
  recommended_route_id: string | null;
  recommendation_summary: string;
  route_count: number;
  recommended_route_label: string | null;
  recommended_distance_miles: number | null;
  recommended_duration_seconds: number | null;
  created_at: string;
}

export interface DashboardSummary {
  total_trips: number;
  recent_trips: TripSummary[];
  latest_trip: TripSummary | null;
  risk_summary: {
    low_miles: number;
    moderate_miles: number;
    high_miles: number;
    severe_miles: number;
    no_travel_miles: number;
  };
}

export interface CreateTripPayload {
  origin_text: string;
  origin_lat?: number | null;
  origin_lon?: number | null;
  destination_text: string;
  destination_lat?: number | null;
  destination_lon?: number | null;
  departure_datetime: string;
  load_weight_lb: number;
  checkpoint_interval_miles: 10 | 25 | 50;
}
