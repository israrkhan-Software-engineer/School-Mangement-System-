"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";

const apiUrl =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function SuperAdminLoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [totpCode, setTotpCode] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");

    try {
      const response = await fetch(
        `${apiUrl}/api/v1/platform/auth/login`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            email,
            password,
            totp_code: totpCode || null,
          }),
        }
      );

      if (!response.ok) {
        const body = await response.json();
        throw new Error(body.detail || "Super Admin login failed");
      }

      const data = await response.json();
      sessionStorage.setItem("sms_platform_token", data.access_token);
      router.push("/superadmin/dashboard");
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "Super Admin login failed"
      );
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-slate-950 px-4 py-10 sm:px-6">
      <div aria-hidden="true" className="pointer-events-none absolute -left-36 -top-40 h-[32rem] w-[32rem] rounded-full bg-indigo-500/20 blur-3xl" />
      <div className="relative w-full max-w-5xl">
        <Link href="/" className="mb-6 inline-flex items-center gap-2 text-sm font-semibold text-slate-300 transition hover:text-white">
          <span aria-hidden="true">←</span> Back to home
        </Link>
        <div className="grid overflow-hidden rounded-3xl border border-white/10 bg-white shadow-[0_28px_90px_-32px_rgba(0,0,0,0.65)] md:grid-cols-[0.9fr_1.1fr]">
          <aside className="relative hidden flex-col justify-between overflow-hidden bg-indigo-950 p-10 text-white md:flex lg:p-12">
            <div aria-hidden="true" className="absolute -bottom-24 -right-24 h-80 w-80 rounded-full border-[42px] border-white/[0.05]" />
            <div className="relative">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white/10 text-sm font-bold text-white">SA</span>
              <p className="mt-10 text-xs font-bold uppercase tracking-[0.18em] text-indigo-300">Restricted area</p>
              <h2 className="mt-3 text-3xl font-bold leading-tight tracking-tight">Platform administration.</h2>
              <p className="mt-4 max-w-sm text-sm leading-6 text-indigo-100/75">Manage school applications, tenants, and platform settings from one secure workspace.</p>
            </div>
            <p className="relative text-xs text-indigo-200/60">Authorized administrators only.</p>
          </aside>
          <form onSubmit={submit} className="p-6 sm:p-10 lg:p-12">
            <div className="mb-8">
              <span className="text-xs font-bold uppercase tracking-[0.16em] text-indigo-600">Platform access</span>
              <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Super Admin sign in</h1>
              <p className="mt-2 text-sm leading-6 text-slate-500">Authenticate with your privileged account.</p>
            </div>
            <div className="space-y-5">
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-700">Email address</span>
                <input
                  type="email"
                  autoComplete="username"
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="admin@example.com"
                  required
                />
              </label>
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-700">Password</span>
                <input
                  type="password"
                  autoComplete="current-password"
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  required
                />
              </label>
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-700">
                  MFA code <span className="font-normal text-slate-500">(if enabled)</span>
                </span>
                <input
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm tracking-[0.2em] text-slate-900 outline-none transition placeholder:tracking-normal placeholder:text-slate-400 focus:border-indigo-400 focus:ring-4 focus:ring-indigo-50"
                  value={totpCode}
                  onChange={(event) => setTotpCode(event.target.value)}
                  placeholder="6-digit code"
                />
              </label>
            </div>
            {error ? <p role="alert" className="mt-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
            <button
              type="submit"
              className="mt-7 inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-indigo-700 px-4 text-sm font-semibold text-white shadow-lg shadow-indigo-700/15 transition hover:bg-indigo-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-600 focus-visible:ring-offset-2"
            >
              Secure sign in <span aria-hidden="true">→</span>
            </button>
            <p className="mt-6 text-center text-xs leading-5 text-slate-500">Sign-in attempts may be recorded for security.</p>
          </form>
        </div>
      </div>
    </main>
  );
}
