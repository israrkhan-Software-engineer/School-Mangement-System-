import Link from "next/link";

const schoolPortals = [
  {
    initials: "SA",
    badge: "Admin panel",
    title: "School Admin",
    description: "Manage your school, people, academics, and daily operations.",
  },
  {
    initials: "TC",
    badge: "Classroom",
    title: "Teacher",
    description: "Access classes, attendance, assignments, and student progress.",
  },
  {
    initials: "ST",
    badge: "Student portal",
    title: "Student",
    description: "View your timetable, assignments, results, and school updates.",
  },
  {
    initials: "PA",
    badge: "Parent portal",
    title: "Parent",
    description: "Keep up with your child's attendance, progress, and notices.",
  },
  {
    initials: "SF",
    badge: "Operations",
    title: "School staff",
    description: "For office, finance, library, HR, and other school teams.",
  },
];

const highlights = [
  { value: "5", title: "School portals", detail: "For every school role", tone: "blue" },
  { value: "7", title: "Admin modules", detail: "Connected school operations", tone: "violet" },
  { value: "1", title: "Shared workspace", detail: "One connected platform", tone: "cyan" },
  { value: "24/7", title: "Access anywhere", detail: "Use your web browser", tone: "teal" },
];

const featureCards = [
  {
    number: "01",
    title: "Learning",
    detail: "Assignments & results",
    tone: "bg-blue-100 text-blue-700",
    chart: "M1 22 12 16l9 3 14-13",
    chartTone: "text-blue-500",
  },
  {
    number: "02",
    title: "Teaching",
    detail: "Classes & attendance",
    tone: "bg-violet-100 text-violet-700",
    chart: "M1 16h9V8h9V4h12",
    chartTone: "text-violet-500",
  },
  {
    number: "03",
    title: "Community",
    detail: "Notices & updates",
    tone: "bg-teal-100 text-teal-700",
    chart: "M1 18h8v-6h8v-5h14",
    chartTone: "text-teal-500",
  },
  {
    number: "04",
    title: "Operations",
    detail: "People & academics",
    tone: "bg-amber-100 text-amber-700",
    chart: "M1 21a12 12 0 0 1 24 0",
    chartTone: "text-emerald-500",
  },
];

export default function HomePage() {
  return (
    <main className="min-h-screen overflow-hidden bg-[#f7f9fc] text-slate-900">
      <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
        <div className="mx-auto flex h-[68px] max-w-7xl items-center justify-between gap-4 px-4 sm:px-7 lg:px-10">
          <Link
            href="/"
            className="flex shrink-0 items-center gap-2.5"
            aria-label="School Management System home"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-950 text-[10px] font-extrabold tracking-tight text-white shadow-sm">
              SMS
            </span>
            <span className="hidden text-[13px] font-bold tracking-tight text-slate-900 sm:inline">
              School Management System
            </span>
            <span className="text-[13px] font-bold tracking-tight text-slate-900 sm:hidden">
              School Portal
            </span>
            <span className="hidden rounded-full border border-teal-100 bg-teal-50 px-2 py-0.5 text-[9px] font-bold text-teal-700 lg:inline-flex">
              SCHOOL PLATFORM
            </span>
          </Link>

          <nav aria-label="Main navigation" className="hidden items-center gap-6 lg:flex">
            <a href="#features" className="text-xs font-medium text-slate-600 transition hover:text-brand-700">Features</a>
            <a href="#portals" className="text-xs font-medium text-slate-600 transition hover:text-brand-700">Portals</a>
            <a href="#pricing" className="text-xs font-medium text-slate-600 transition hover:text-brand-700">Plans</a>
            <a href="#about" className="text-xs font-medium text-slate-600 transition hover:text-brand-700">About</a>
            <a href="#contact" className="text-xs font-medium text-slate-600 transition hover:text-brand-700">Contact</a>
          </nav>

          <div className="flex shrink-0 items-center gap-2">
            <a
              href="#contact"
              className="hidden h-9 items-center rounded-lg border border-slate-200 bg-white px-3 text-[11px] font-semibold text-slate-700 shadow-sm transition hover:border-brand-200 hover:text-brand-700 sm:inline-flex"
            >
              Request a demo
            </a>
            <Link
              href="/login"
              className="inline-flex h-9 items-center rounded-lg bg-slate-950 px-3.5 text-[11px] font-semibold text-white shadow-sm transition hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2"
            >
              Sign in
            </Link>
          </div>
        </div>
      </header>

      <section id="about" className="relative isolate scroll-mt-20">
        <div aria-hidden="true" className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute inset-0 bg-[radial-gradient(#94a3b8_0.65px,transparent_0.65px)] [background-size:18px_18px] opacity-[0.12]" />
          <div className="absolute -right-36 -top-32 h-[34rem] w-[34rem] rounded-full bg-sky-100/70 blur-3xl" />
          <div className="absolute -left-44 top-44 h-96 w-96 rounded-full bg-indigo-100/50 blur-3xl" />
        </div>

        <div className="mx-auto grid max-w-7xl items-center gap-10 px-5 pb-12 pt-12 sm:px-8 sm:pb-14 sm:pt-16 lg:grid-cols-[1.05fr_0.95fr] lg:gap-14 lg:px-10 lg:pb-14 lg:pt-16">
          <div className="max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-sky-200/80 bg-white/75 px-3 py-1 text-[10px] font-bold tracking-wide text-sky-700 shadow-sm">
              <span className="h-1.5 w-1.5 rounded-full bg-teal-500" />
              YOUR SCHOOL, IN SYNC
            </span>
            <h1 className="mt-5 max-w-[650px] text-4xl font-bold leading-[1.07] tracking-[-0.045em] text-slate-950 sm:text-5xl lg:text-[54px]">
              A better day at school
              <span className="block text-brand-600">starts right here.</span>
            </h1>
            <p className="mt-4 max-w-xl text-sm leading-6 text-slate-600 sm:text-[15px]">
              One simple place for learning, teaching, and running your school.
              Choose your portal and get straight to what matters.
            </p>
            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Link
                href="/login"
                className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-brand-600 px-4 text-xs font-semibold text-white shadow-md shadow-brand-600/20 transition hover:-translate-y-0.5 hover:bg-brand-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2"
              >
                Open school portal <span aria-hidden="true">→</span>
              </Link>
              <span className="text-[10px] font-medium text-slate-500">Secure, role-based access</span>
            </div>
            <div className="mt-5 flex flex-wrap items-center gap-x-3 gap-y-1.5 text-[9px] font-medium text-slate-500">
              <span className="inline-flex items-center gap-1"><span className="text-teal-600">✓</span> One connected workspace</span>
              <span aria-hidden="true" className="text-slate-300">·</span>
              <span>Tools for your school role</span>
              <span aria-hidden="true" className="text-slate-300">·</span>
              <span>Learning and operations</span>
            </div>
          </div>

          <div id="features" className="relative mx-auto w-full max-w-[470px] scroll-mt-24">
            <div aria-hidden="true" className="absolute -inset-4 rounded-[2rem] bg-gradient-to-br from-blue-200/50 via-indigo-100/40 to-cyan-100/60 blur-xl" />
            <div className="relative overflow-hidden rounded-2xl border border-white/90 bg-white/90 p-4 shadow-[0_20px_65px_-28px_rgba(30,64,175,0.28)] sm:p-5">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3.5">
                <div>
                  <p className="text-[9px] font-semibold uppercase tracking-[0.13em] text-slate-400">Your school day</p>
                  <p className="mt-1 text-sm font-bold tracking-tight text-slate-900">Everything in one place</p>
                </div>
                <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-slate-200 bg-slate-50 text-brand-600" aria-hidden="true">
                  <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
                    <path d="m12 3 1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3Z" />
                    <path d="m19 16 .9 2.1L22 19l-2.1.9L19 22l-.9-2.1L16 19l2.1-.9L19 16Z" />
                  </svg>
                </span>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2.5">
                {featureCards.map((card) => (
                  <div key={card.number} className="relative min-h-[92px] rounded-xl border border-slate-200/80 bg-gradient-to-br from-white to-slate-50/80 p-3">
                    <span className={`inline-flex h-6 w-6 items-center justify-center rounded-md text-[9px] font-bold ${card.tone}`}>
                      {card.number}
                    </span>
                    <p className="mt-2 text-[11px] font-bold text-slate-800">{card.title}</p>
                    <p className="mt-0.5 text-[9px] text-slate-500">{card.detail}</p>
                    <svg aria-hidden="true" viewBox="0 0 36 26" className={`absolute bottom-2.5 right-2.5 h-5 w-7 ${card.chartTone}`} fill="none">
                      <path d={card.chart} stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                  </div>
                ))}
              </div>
              <div className="mt-3 flex items-center gap-2.5 rounded-lg bg-slate-950 px-3 py-2.5 text-white">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg border border-white/10 bg-white/10 text-xs text-teal-300" aria-hidden="true">✓</span>
                <div>
                  <p className="text-[10px] font-semibold">One account, the right access</p>
                  <p className="mt-0.5 text-[9px] text-slate-300">Your portal adapts to your role.</p>
                </div>
                <span className="ml-auto flex items-center gap-1" aria-hidden="true">
                  <i className="h-1 w-3 rounded-full bg-brand-500" />
                  <i className="h-1 w-3 rounded-full bg-teal-400" />
                  <i className="h-1 w-3 rounded-full bg-white/30" />
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section aria-label="Platform highlights" className="mx-auto max-w-7xl px-5 pb-11 sm:px-8 lg:px-10">
        <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {highlights.map((item) => (
            <div key={item.title} className="flex min-h-[68px] items-center gap-3 rounded-xl border border-slate-200/80 bg-white/85 px-3 py-3 shadow-sm sm:px-4">
              <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-[11px] font-extrabold ${
                item.tone === "blue" ? "bg-blue-100 text-blue-700" :
                item.tone === "violet" ? "bg-violet-100 text-violet-700" :
                item.tone === "cyan" ? "bg-cyan-100 text-cyan-700" :
                "bg-teal-100 text-teal-700"
              }`}>
                {item.value}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-xs font-bold text-slate-800">{item.title}</span>
                <span className="mt-0.5 block truncate text-[9px] text-slate-500">{item.detail}</span>
              </span>
            </div>
          ))}
        </div>
      </section>

      <section id="portals" className="scroll-mt-20 border-t border-slate-200/70 bg-white/60">
        <div className="mx-auto max-w-7xl px-5 py-10 sm:px-8 sm:py-12 lg:px-10">
          <div className="mb-5 flex flex-col justify-between gap-2 sm:flex-row sm:items-end">
            <div>
              <span className="inline-flex rounded-full border border-blue-100 bg-blue-50 px-2.5 py-1 text-[9px] font-bold uppercase tracking-wider text-blue-700">Choose your space</span>
              <h2 className="mt-2 text-xl font-bold tracking-tight text-slate-950">Made for your role</h2>
            </div>
            <p className="text-[10px] text-slate-500">Sign in with your school account. Your role sets your access.</p>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {schoolPortals.map((portal) => (
              <Link
                key={portal.title}
                href="/login"
                className="group rounded-xl border border-slate-200 bg-white p-3.5 shadow-sm transition duration-200 hover:-translate-y-0.5 hover:border-brand-200 hover:shadow-[0_12px_32px_-22px_rgba(37,99,235,0.45)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-600 focus-visible:ring-offset-2"
              >
                <div className="flex items-center gap-2">
                  <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-brand-500 to-indigo-600 text-[10px] font-bold text-white shadow-sm">
                    {portal.initials}
                  </span>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[9px] font-medium text-slate-600">{portal.badge}</span>
                  <span aria-hidden="true" className="ml-auto text-sm text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-brand-600">→</span>
                </div>
                <h3 className="mt-2.5 text-[11px] font-bold text-slate-900">{portal.title}</h3>
                <p className="mt-1 min-h-8 text-[10px] leading-4 text-slate-600">{portal.description}</p>
                <span className="mt-2 inline-flex items-center gap-1 rounded-full border border-blue-100 bg-blue-50/70 px-2 py-1 text-[9px] font-semibold text-brand-700">
                  Continue to portal <span aria-hidden="true">→</span>
                </span>
              </Link>
            ))}
          </div>

          <div id="pricing" className="mt-3 scroll-mt-24 rounded-xl border border-slate-700 bg-gradient-to-r from-slate-950 via-slate-900 to-indigo-950 p-4 text-white shadow-lg shadow-slate-900/10 sm:flex sm:items-center sm:justify-between sm:px-5">
            <div className="flex items-center gap-3">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/15 bg-white/10 text-sm text-cyan-200" aria-hidden="true">⌘</span>
              <div>
                <h2 className="text-xs font-bold">Super Admin</h2>
                <p className="mt-1 text-[10px] text-slate-300">Platform management, school plans, and administration.</p>
              </div>
            </div>
            <Link
              href="/superadmin/login"
              className="mt-3 inline-flex h-8 shrink-0 items-center justify-center rounded-lg border border-white/15 bg-white/10 px-3 text-[10px] font-semibold text-white transition hover:bg-white/15 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900 sm:mt-0"
            >
              Super Admin sign in <span aria-hidden="true" className="ml-1">→</span>
            </Link>
          </div>
        </div>
      </section>

      <footer id="contact" className="scroll-mt-20 border-t border-slate-200 bg-white">
        <div className="mx-auto max-w-7xl px-5 py-7 sm:px-8 lg:px-10">
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-[1.7fr_1fr_1fr_1fr]">
            <div>
              <Link href="/" className="inline-flex items-center gap-2" aria-label="School Management System home">
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-slate-950 text-[8px] font-extrabold text-white">SMS</span>
                <span className="text-[10px] font-bold text-slate-900">School Management System</span>
              </Link>
              <p className="mt-2 max-w-xs text-[9px] leading-4 text-slate-500">A shared platform for your school community, learning, and operations.</p>
              <p className="mt-2 text-[9px] leading-4 text-slate-500">For a platform walkthrough, contact your school administrator.</p>
            </div>
            <div>
              <h2 className="text-[10px] font-bold text-slate-900">Product</h2>
              <div className="mt-2 grid gap-1.5 text-[9px] text-slate-500">
                <a className="hover:text-brand-700" href="#features">Features</a>
                <a className="hover:text-brand-700" href="#pricing">Plans</a>
              </div>
            </div>
            <div>
              <h2 className="text-[10px] font-bold text-slate-900">Portals</h2>
              <div className="mt-2 grid gap-1.5 text-[9px] text-slate-500">
                <a className="hover:text-brand-700" href="#portals">School community</a>
                <Link className="hover:text-brand-700" href="/superadmin/login">Super Admin</Link>
              </div>
            </div>
            <div>
              <h2 className="text-[10px] font-bold text-slate-900">About</h2>
              <div className="mt-2 grid gap-1.5 text-[9px] text-slate-500">
                <a className="hover:text-brand-700" href="#about">Our platform</a>
                <a className="hover:text-brand-700" href="#contact">Contact your school</a>
              </div>
            </div>
          </div>
          <div className="mt-6 flex flex-col gap-2 border-t border-slate-100 pt-4 text-[8px] text-slate-500 sm:flex-row sm:items-center sm:justify-between">
            <span>© {new Date().getFullYear()} School Management System. All rights reserved.</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-1.5 w-1.5 rounded-full bg-emerald-500" /> School portal sign-in is available</span>
          </div>
        </div>
      </footer>
    </main>
  );
}
