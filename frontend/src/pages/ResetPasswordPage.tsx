import React, { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { authApi } from "../api/client";

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const uid = params.get("uid") || "";
  const token = params.get("token") || "";
  const [password, setPassword] = useState("");
  const [status, setStatus] = useState<{ ok: boolean; msg: string } | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setStatus(null);
    try {
      const res = await authApi.confirmPasswordReset(uid, token, password);
      setStatus({ ok: true, msg: res.detail });
    } catch (err: any) {
      setStatus({
        ok: false,
        msg:
          err?.response?.data?.new_password?.[0] ||
          err?.response?.data?.detail ||
          "Password reset failed.",
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-4 dark:bg-slate-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h1 className="text-xl font-bold text-slate-900 dark:text-white">
          Set a new password
        </h1>
        {status && (
          <div
            className={`mt-4 rounded-lg border px-3 py-2.5 text-sm ${
              status.ok
                ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300"
                : "border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
            }`}
          >
            {status.msg}
          </div>
        )}
        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="new-pw" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              New password (min 8 characters)
            </label>
            <input
              id="new-pw"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-teal-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-teal-700 disabled:opacity-60"
          >
            {submitting ? "Updating..." : "Update password"}
          </button>
        </form>
        <div className="mt-5 text-center text-xs">
          <Link to="/login" className="text-teal-600 hover:underline dark:text-teal-400">
            Back to sign in
          </Link>
        </div>
      </div>
    </div>
  );
}
