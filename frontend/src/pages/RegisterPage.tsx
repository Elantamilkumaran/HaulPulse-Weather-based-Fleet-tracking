import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { authApi } from "../api/client";
import { BrandLogo } from "../components/BrandLogo";
import { useAuth } from "../context/AuthContext";

export function RegisterPage() {
  const { setUser } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    email: "",
    password: "",
    first_name: "",
    last_name: "",
    company_name: "",
  });
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (!form.email.trim() || form.password.length < 8) {
      setError("Please provide a valid email and a password of at least 8 characters.");
      return;
    }
    setSubmitting(true);
    try {
      const user = await authApi.register({
        ...form,
        email: form.email.trim(),
      });
      setUser(user);
      navigate("/dashboard");
    } catch (err: any) {
      const data = err?.response?.data;
      const firstErr =
        data?.email?.[0] ||
        data?.password?.[0] ||
        data?.detail ||
        "Registration failed. Please check your inputs.";
      setError(firstErr);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-slate-50 p-4 dark:bg-[#070b14]">
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_top,_rgba(6,182,212,0.12),_transparent_55%)]" />
      <div className="relative w-full max-w-md rounded-2xl border border-slate-200/90 bg-white/95 p-8 shadow-xl shadow-slate-900/5 backdrop-blur dark:border-slate-800 dark:bg-[#0b1120]/95 dark:shadow-none">
        <div className="mb-6">
          <BrandLogo size="lg" />
          <h1 className="mt-5 text-xl font-bold tracking-tight text-slate-900 dark:text-white">
            Create your fleet account
          </h1>
        </div>

        {error && (
          <div
            role="alert"
            className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2.5 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300"
          >
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label htmlFor="reg-first" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                First name
              </label>
              <input
                id="reg-first"
                type="text"
                value={form.first_name}
                onChange={(e) => setForm({ ...form, first_name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
            <div>
              <label htmlFor="reg-last" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
                Last name
              </label>
              <input
                id="reg-last"
                type="text"
                value={form.last_name}
                onChange={(e) => setForm({ ...form, last_name: e.target.value })}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              />
            </div>
          </div>

          <div>
            <label htmlFor="reg-company" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Fleet / Company (optional)
            </label>
            <input
              id="reg-company"
              type="text"
              value={form.company_name}
              onChange={(e) => setForm({ ...form, company_name: e.target.value })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              placeholder="Spotter Logistics"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Email address
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
              placeholder="driver@fleet.com"
            />
          </div>

          <div>
            <label htmlFor="reg-password" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Password (min 8 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              minLength={8}
              value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-teal-700 disabled:opacity-60"
          >
            {submitting ? "Creating account..." : "Create account"}
          </button>
        </form>

        <p className="mt-6 text-center text-xs text-slate-500 dark:text-slate-400">
          Already registered?{" "}
          <Link
            to="/login"
            className="font-semibold text-teal-600 hover:underline dark:text-teal-400"
          >
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
