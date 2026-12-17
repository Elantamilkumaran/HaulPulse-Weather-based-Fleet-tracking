import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { ThemeProvider, useTheme } from "../context/ThemeContext";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";
import { NewTripPage } from "../pages/NewTripPage";
import { DashboardPage } from "../pages/DashboardPage";
import { ForecastSlider } from "../components/ForecastSlider";
import { RiskBadge } from "../components/RiskBadge";
import { authApi, tripsApi } from "../api/client";

vi.mock("../api/client", () => ({
  authApi: {
    me: vi.fn().mockRejectedValue(new Error("unauth")),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    updateProfile: vi.fn(),
  },
  routingApi: {
    geocode: vi.fn().mockResolvedValue([]),
  },
  tripsApi: {
    dashboard: vi.fn(),
    list: vi.fn(),
    create: vi.fn(),
    get: vi.fn(),
    remove: vi.fn(),
  },
}));

function ThemeHarness() {
  const { theme, toggleTheme } = useTheme();
  return (
    <div>
      <span data-testid="theme-val">{theme}</span>
      <button onClick={toggleTheme}>Toggle</button>
    </div>
  );
}

describe("Spotter AI Frontend", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    document.documentElement.classList.remove("dark");
  });

  it("toggles light and dark theme and persists preference", () => {
    render(
      <ThemeProvider>
        <ThemeHarness />
      </ThemeProvider>
    );
    expect(screen.getByTestId("theme-val").textContent).toBe("light");
    fireEvent.click(screen.getByText("Toggle"));
    expect(screen.getByTestId("theme-val").textContent).toBe("dark");
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    expect(localStorage.getItem("spotter-theme")).toBe("dark");
  });

  it("renders login and registration forms and handles submission", async () => {
    (authApi.login as any).mockResolvedValueOnce({ id: 1, email: "a@b.com" });
    render(
      <AuthProvider>
        <MemoryRouter initialEntries={["/login"]}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/dashboard" element={<div>Dashboard</div>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );
    fireEvent.change(screen.getByLabelText(/Email address/i), {
      target: { value: "a@b.com" },
    });
    fireEvent.change(screen.getByLabelText(/Password/i), {
      target: { value: "Password123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Sign in/i }));
    await waitFor(() => expect(authApi.login).toHaveBeenCalledWith("a@b.com", "Password123!"));

    render(
      <AuthProvider>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(screen.getByRole("button", { name: /Create account/i })).toBeInTheDocument();
  });

  it("validates trip planning form and shows API errors", async () => {
    render(
      <AuthProvider>
        <MemoryRouter>
          <NewTripPage />
        </MemoryRouter>
      </AuthProvider>
    );
    fireEvent.click(screen.getByRole("button", { name: /Generate Routes/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Origin is required/i);

    fireEvent.change(screen.getByLabelText(/Origin/i), { target: { value: "Chicago, IL" } });
    fireEvent.change(screen.getByLabelText(/Destination/i), { target: { value: "Detroit, MI" } });
    fireEvent.change(screen.getByLabelText(/load weight/i), { target: { value: "-5" } });
    fireEvent.click(screen.getByRole("button", { name: /Generate Routes/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/positive number/i);

    (tripsApi.create as any).mockRejectedValueOnce({
      response: { data: { detail: "ORS_API_KEY is not configured." } },
    });
    fireEvent.change(screen.getByLabelText(/load weight/i), { target: { value: "42000" } });
    fireEvent.click(screen.getByRole("button", { name: /Generate Routes/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/ORS_API_KEY/i);
  });

  it("renders dashboard empty state when no trips exist", async () => {
    (tripsApi.dashboard as any).mockResolvedValueOnce({
      total_trips: 0,
      recent_trips: [],
      latest_trip: null,
      risk_summary: {
        low_miles: 0,
        moderate_miles: 0,
        high_miles: 0,
        severe_miles: 0,
        no_travel_miles: 0,
      },
    });
    render(
      <AuthProvider>
        <MemoryRouter>
          <DashboardPage />
        </MemoryRouter>
      </AuthProvider>
    );
    expect(await screen.findByText(/No trips analyzed yet/i)).toBeInTheDocument();
  });

  it("renders risk badge and updates forecast slider", () => {
    render(<RiskBadge risk="No Travel" />);
    expect(screen.getByText("No Travel")).toBeInTheDocument();

    const onModeChange = vi.fn();
    const onOffsetChange = vi.fn();
    render(
      <ForecastSlider
        mode="eta"
        offsetHours={0}
        departureIso="2026-12-16T10:00:00Z"
        onModeChange={onModeChange}
        onOffsetChange={onOffsetChange}
      />
    );
    const slider = screen.getByLabelText(/Forecast hours from departure/i);
    fireEvent.change(slider, { target: { value: "12" } });
    expect(onModeChange).toHaveBeenCalledWith("slider");
    expect(onOffsetChange).toHaveBeenCalledWith(12);
  });
});
