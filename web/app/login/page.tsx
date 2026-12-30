"use client";

import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import Link from "next/link";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function submit(event: FormEvent) {
    event.preventDefault();
    setError("");
    try {
      const response = await fetch(`${apiUrl}/api/v1/school/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email,
          password,
        }),
      });
      if (!response.ok) {
        throw new Error((await response.json()).detail || "Login failed");
      }
      const data = await response.json();
      sessionStorage.setItem("sms_token", data.access_token);
      sessionStorage.setItem("sms_tenant_id", data.tenant_id);
      sessionStorage.setItem("sms_role_id", data.role_id);
      router.push("/dashboard");
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Login failed");
    }
  }

  return (
    <main className="relative flex min-h-screen items-center justify-center overflow-hidden bg-slate-50 px-4 py-10 sm:px-6">
      <div aria-hidden="true" className="pointer-events-none absolute -right-32 -top-40 h-[28rem] w-[28rem] rounded-full bg-blue-100/70 blur-3xl" />
      <div className="relative w-full max-w-5xl">
        <Link href="/" className="mb-6 inline-flex items-center gap-2 text-sm font-semibold text-slate-600 transition hover:text-brand-700">
          <span aria-hidden="true">←</span> Back to home
        </Link>
        <div className="grid overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-[0_24px_80px_-32px_rgba(15,23,42,0.28)] md:grid-cols-[0.9fr_1.1fr]">
          <aside className="relative hidden flex-col justify-between overflow-hidden bg-slate-950 p-10 text-white md:flex lg:p-12">
            <div aria-hidden="true" className="absolute -bottom-28 -right-20 h-80 w-80 rounded-full border-[40px] border-white/[0.04]" />
            <div className="relative">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-white text-xs font-extrabold tracking-tight text-slate-950">SMS</span>
              <p className="mt-10 text-xs font-bold uppercase tracking-[0.18em] text-blue-300">School community</p>
              <h2 className="mt-3 text-3xl font-bold leading-tight tracking-tight">Everything your school day needs.</h2>
              <p className="mt-4 max-w-sm text-sm leading-6 text-slate-300">Sign in once to reach the tools and information connected to your school role.</p>
            </div>
            <p className="relative text-xs text-slate-400">A better day at school starts here.</p>
          </aside>
          <form onSubmit={submit} className="p-6 sm:p-10 lg:p-12">
            <div className="mb-8">
              <span className="text-xs font-bold uppercase tracking-[0.16em] text-brand-600">Welcome back</span>
              <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">School portal sign in</h1>
              <p className="mt-2 text-sm leading-6 text-slate-500">Use your school account to continue.</p>
            </div>
            <div className="space-y-5">
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-700">Email address</span>
                <input
                  type="email"
                  autoComplete="username"
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-brand-400 focus:ring-4 focus:ring-brand-50"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  placeholder="you@school.edu"
                  required
                />
              </label>
              <label className="block">
                <span className="mb-2 block text-sm font-semibold text-slate-700">Password</span>
                <input
                  type="password"
                  autoComplete="current-password"
                  className="h-12 w-full rounded-xl border border-slate-200 bg-white px-3.5 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-brand-400 focus:ring-4 focus:ring-brand-50"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  placeholder="Enter your password"
                  required
                />
              </label>
            </div>
            {error ? <p role="alert" className="mt-4 rounded-xl border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p> : null}
            <button
              type="submit"
              className="mt-7 inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-brand-600 px-4 text-sm font-semibold text-white shadow-lg shadow-brand-600/15 transition hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2"
            >
              Sign in to your school <span aria-hidden="true">→</span>
            </button>
            <p className="mt-6 text-center text-xs leading-5 text-slate-500">Your account determines the school tools you can access.</p>
          </form>
        </div>
      </div>
    </main>
  );
}
