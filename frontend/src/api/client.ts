import axios from "axios";
import type {
  CreateTripPayload,
  DashboardSummary,
  GeocodeSuggestion,
  TripDetail,
  TripSummary,
  User,
} from "../types";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

let csrfTokenCache: string | null = null;

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(^| )${name}=([^;]+)`));
  return match ? decodeURIComponent(match[2]) : null;
}

export async function ensureCsrfToken(forceRefresh = false): Promise<string> {
  if (!forceRefresh) {
    const cookieToken = getCookie("csrftoken");
    if (cookieToken) {
      csrfTokenCache = cookieToken;
      return cookieToken;
    }
    if (csrfTokenCache) {
      return csrfTokenCache;
    }
  }
  const res = await api.get<{ csrfToken: string }>("/auth/csrf/");
  csrfTokenCache = res.data.csrfToken;
  return csrfTokenCache;
}

api.interceptors.request.use(async (config) => {
  const method = (config.method || "get").toLowerCase();
  if (["post", "put", "patch", "delete"].includes(method)) {
    if (!config.url?.includes("/auth/csrf/")) {
      const token = await ensureCsrfToken();
      config.headers["X-CSRFToken"] = token;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => {
    const nextToken = response.data?.csrfToken;
    if (typeof nextToken === "string" && nextToken.length > 0) {
      csrfTokenCache = nextToken;
    }
    return response;
  },
  async (error) => {
    const original = error?.config;
    const status = error?.response?.status;
    const detail = String(error?.response?.data?.detail || "");
    if (
      status === 403 &&
      detail.toLowerCase().includes("csrf") &&
      original &&
      !original._csrfRetried
    ) {
      original._csrfRetried = true;
      csrfTokenCache = null;
      const freshToken = await ensureCsrfToken(true);
      original.headers["X-CSRFToken"] = freshToken;
      return api.request(original);
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  me: () => api.get<{ user: User }>("/auth/me/").then((r) => r.data.user),
  login: (email: string, password: string) =>
    api.post<{ user: User }>("/auth/login/", { email, password }).then((r) => r.data.user),
  register: (payload: {
    email: string;
    password: string;
    first_name?: string;
    last_name?: string;
    company_name?: string;
  }) => api.post<{ user: User }>("/auth/register/", payload).then((r) => r.data.user),
  logout: () => api.post("/auth/logout/"),
  updateProfile: (payload: Partial<User>) =>
    api.patch<{ user: User }>("/auth/me/", payload).then((r) => r.data.user),
  requestPasswordReset: (email: string) =>
    api
      .post<{ email_sent: boolean; delivery_mode: string; detail: string }>(
        "/auth/password-reset/",
        { email }
      )
      .then((r) => r.data),
  confirmPasswordReset: (uid: string, token: string, new_password: string) =>
    api
      .post<{ detail: string }>("/auth/password-reset-confirm/", {
        uid,
        token,
        new_password,
      })
      .then((r) => r.data),
};

export const routingApi = {
  geocode: (q: string, biasLat?: number | null, biasLon?: number | null) =>
    api
      .get<{ results: GeocodeSuggestion[] }>("/routing/geocode/", {
        params: {
          q,
          ...(biasLat != null && biasLon != null
            ? { lat: biasLat, lon: biasLon }
            : {}),
        },
      })
      .then((r) => r.data.results),
  reverseGeocode: (lat: number, lon: number) =>
    api
      .get<{ result: GeocodeSuggestion }>("/routing/reverse-geocode/", {
        params: { lat, lon },
      })
      .then((r) => r.data.result),
};

export const tripsApi = {
  dashboard: () => api.get<DashboardSummary>("/trips/dashboard/").then((r) => r.data),
  list: (params?: { search?: string; date_from?: string; date_to?: string }) =>
    api.get<{ trips: TripSummary[] }>("/trips/", { params }).then((r) => r.data.trips),
  create: (payload: CreateTripPayload) =>
    api.post<{ trip: TripDetail }>("/trips/", payload).then((r) => r.data.trip),
  get: (tripId: string) =>
    api.get<{ trip: TripDetail }>(`/trips/${tripId}/`).then((r) => r.data.trip),
  remove: (tripId: string) => api.delete(`/trips/${tripId}/`),
};
