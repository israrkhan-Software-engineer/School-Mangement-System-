"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import ModuleWorkspace, {
  isManagedModule,
  moduleNavigation,
  type ManagedModule,
} from "./module-workspace";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Row = Record<string, unknown>;
type View =
  | "overview"
  | "students"
  | "staff"
  | "academics"
  | "notices"
  | "classes"
  | "assignments"
  | "timetable"
  | "attendance"
  | "results"
  | "fees"
  | "resources"
  | "children"
  | ManagedModule;
type CreateKind = "students" | "staff" | "notices";

type HomeContext = {
  full_name: string;
  email: string;
  school_name: string;
  role_code: string;
  role_name: string;
  permissions: string[];
};

const navByRole: Record<string, { key: View; label: string; icon: string }[]> = {
  school_admin: [
    { key: "overview", label: "Overview", icon: "overview" },
    { key: "students", label: "Students", icon: "students" },
    { key: "staff", label: "Staff", icon: "staff" },
    { key: "academics", label: "Academics", icon: "academics" },
    { key: "notices", label: "Notices", icon: "notices" },
  ],
  teacher: [
    { key: "overview", label: "Overview", icon: "overview" },
    { key: "classes", label: "My classes", icon: "academics" },
    { key: "assignments", label: "Assignments", icon: "assignments" },
    { key: "timetable", label: "Timetable", icon: "timetable" },
  ],
  student: [
    { key: "overview", label: "Overview", icon: "overview" },
    { key: "assignments", label: "Assignments", icon: "assignments" },
    { key: "timetable", label: "Timetable", icon: "timetable" },
    { key: "attendance", label: "Attendance", icon: "attendance" },
    { key: "results", label: "Results", icon: "results" },
    { key: "fees", label: "Fee status", icon: "fees" },
    { key: "resources", label: "Resources", icon: "resources" },
  ],
  parent: [
    { key: "overview", label: "Overview", icon: "overview" },
    { key: "children", label: "My children", icon: "students" },
  ],
  school_staff: [{ key: "overview", label: "Overview", icon: "overview" }],
};

const adminEndpoints = [
  ["students", "/school/students"],
  ["staff", "/school/staff"],
  ["classes", "/school/classes"],
  ["academicYears", "/school/academic-years"],
  ["notices", "/school/notices"],
] as const;

const panelCopy: Partial<Record<View, { title: string; description: string }>> = {
  students: {
    title: "Students",
    description: "Browse the students registered at your school.",
  },
  staff: {
    title: "Staff directory",
    description: "View staff members and their school roles.",
  },
  academics: {
    title: "Academic overview",
    description: "Review classes and the configured academic years.",
  },
  notices: {
    title: "School notices",
    description: "Keep track of announcements shared with your community.",
  },
  classes: {
    title: "My classes",
    description: "Your assigned classes and teaching groups.",
  },
  assignments: {
    title: "Assignments",
    description: "Assignments and learning work for your account.",
  },
  timetable: {
    title: "Timetable",
    description: "Your current school schedule.",
  },
  attendance: {
    title: "Attendance",
    description: "Your attendance record for the school year.",
  },
  results: {
    title: "Results",
    description: "Published examination results and progress.",
  },
  fees: {
    title: "Fee status",
    description: "Review current fee balances and due dates.",
  },
  resources: {
    title: "Learning resources",
    description: "Resources shared by your teachers.",
  },
  children: {
    title: "My children",
    description: "Your linked students and their school information.",
  },
};

function asObject(value: unknown): Row {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Row)
    : {};
}

function asRows(value: unknown): Row[] {
  return Array.isArray(value) ? value.map(asObject) : [];
}

function errorText(value: unknown): string {
  if (typeof value === "string") return value;
  if (value && typeof value === "object" && "detail" in value) {
    const detail = (value as { detail?: unknown }).detail;
    return typeof detail === "string" ? detail : "The request could not be completed.";
  }
  return "The request could not be completed.";
}

function formatValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "string" && value.includes("T")) {
    const parsed = new Date(value);
    if (!Number.isNaN(parsed.getTime())) {
      return parsed.toLocaleDateString(undefined, {
        month: "short",
        day: "numeric",
        year: "numeric",
      });
    }
  }
  return String(value);
}

function Icon({ name }: { name: string }) {
  const paths: Record<string, string> = {
    overview: "M3 3h7v7H3z M14 3h7v5h-7z M14 12h7v9h-7z M3 14h7v7H3z",
    students: "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M20 8v6 M23 11h-6",
    staff: "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M20 8v6 M23 11h-6",
    academics: "M4 19.5A2.5 2.5 0 0 1 6.5 17H20 M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z",
    notices: "M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4",
    assignments: "M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01",
    timetable: "M8 2v4 M16 2v4 M3 10h18 M5 4h14a2 2 0 0 1 2 2v14H3V6a2 2 0 0 1 2-2z",
    attendance: "M9 11l3 3L22 4 M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11",
    results: "M3 3v18h18 M7 14l4-4 4 4 6-7",
    fees: "M12 2v20 M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
    resources: "M4 19.5A2.5 2.5 0 0 1 6.5 17H20 M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z",
    transport: "M3 7h13v11H3z M16 11h3l2 3v4h-5 M7 18a2 2 0 1 0 0 4 2 2 0 0 0 0-4 M18 18a2 2 0 1 0 0 4 2 2 0 0 0 0-4",
    library: "M4 4h6v16H4z M14 4h6v16h-6z M6 7h2 M16 7h2 M6 10h2 M16 10h2",
    inventory: "M3 7l9-4 9 4-9 4-9-4z M3 7v10l9 4 9-4V7 M12 11v10",
    refresh: "M20 7v5h-5 M4 17v-5h5 M5.6 9A7 7 0 0 1 18 6l2 2 M4 16l2 2a7 7 0 0 0 12.4-3",
    logout: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4 M16 17l5-5-5-5 M21 12H9",
    plus: "M12 5v14 M5 12h14",
    search: "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z M21 21l-4.35-4.35",
  };
  return (
    <svg
      aria-hidden="true"
      className="h-[18px] w-[18px] shrink-0"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={paths[name] || paths.overview} />
    </svg>
  );
}

export default function DashboardPage() {
  const router = useRouter();
  const [home, setHome] = useState<HomeContext | null>(null);
  const [resources, setResources] = useState<Record<string, unknown>>({});
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [activeView, setActiveView] = useState<View>("overview");
  const [loading, setLoading] = useState(true);
  const [refreshKey, setRefreshKey] = useState(0);
  const [search, setSearch] = useState("");
  const [createKind, setCreateKind] = useState<CreateKind | null>(null);
  const [createError, setCreateError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadDashboard() {
      const token = sessionStorage.getItem("sms_token");
      if (!token) {
        router.replace("/login");
        return;
      }

      setLoading(true);
      setErrors({});
      const request = async (path: string) => {
        const response = await fetch(`${apiUrl}/api/v1${path}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (response.status === 401) {
          sessionStorage.clear();
          router.replace("/login");
          throw new Error("Your session has expired. Please sign in again.");
        }
        const body: unknown = await response.json().catch(() => null);
        if (!response.ok) throw new Error(errorText(body));
        return body;
      };

      try {
        const context = (await request("/mobile/home")) as HomeContext;
        if (cancelled) return;
        setHome(context);
        const role = context.role_code;
        const endpoints: (readonly [string, string])[] =
          role === "school_admin"
            ? [...adminEndpoints]
            : role === "teacher"
              ? [["portal", "/teacher/dashboard"]]
              : role === "student"
                ? [["portal", "/student/dashboard"]]
                : role === "parent"
                  ? [["portal", "/parent/children"]]
                  : [];

        const results = await Promise.all(
          endpoints.map(async ([key, path]) => {
            try {
              return [key, await request(path)] as const;
            } catch (caught) {
              return [
                `${key}Error`,
                caught instanceof Error ? caught.message : "Could not load this section.",
              ] as const;
            }
          }),
        );
        if (cancelled) return;
        const nextResources: Record<string, unknown> = {};
        const nextErrors: Record<string, string> = {};
        for (const [key, value] of results) {
          if (key.endsWith("Error")) nextErrors[key.slice(0, -5)] = String(value);
          else nextResources[key] = value;
        }
        setResources(nextResources);
        setErrors(nextErrors);
      } catch (caught) {
        if (!cancelled) {
          const message = caught instanceof Error ? caught.message : "Could not load your account.";
          setErrors({ home: message });
          if (!sessionStorage.getItem("sms_token")) router.replace("/login");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadDashboard();
    return () => {
      cancelled = true;
    };
  }, [refreshKey, router]);

  const role = home?.role_code || "";
  const baseNavigation = navByRole[role] || navByRole.school_staff;
  const permissions = home?.permissions || [];
  const accessibleModules = moduleNavigation.filter((item) =>
    Array.isArray(item.permission)
      ? item.permission.some((permission) => permissions.includes(permission))
      : permissions.includes(item.permission),
  );
  const navigation = [...baseNavigation, ...accessibleModules];
  const displayName = home?.full_name || "School user";
  const firstName = displayName.trim().split(/\s+/)[0];
  const initials = displayName
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
  const portalData = asObject(resources.portal);

  const currentRows = useMemo(() => {
    const raw = (() => {
      if (role === "school_admin") {
        if (activeView === "students") return resources.students;
        if (activeView === "staff") return resources.staff;
        if (activeView === "academics") return resources.classes;
        if (activeView === "notices") return resources.notices;
      }
      if (role === "teacher") {
        if (activeView === "classes") return portalData.assignments;
        if (activeView === "assignments") return portalData.pending_work;
        if (activeView === "timetable") return portalData.timetable;
      }
      if (role === "student") {
        const key: Partial<Record<View, string>> = {
          assignments: "assignments",
          timetable: "timetable",
          attendance: "attendance",
          results: "results",
          fees: "fee_status",
          resources: "resources",
        };
        const dataKey = key[activeView];
        if (dataKey) return portalData[dataKey];
      }
      if (role === "parent" && activeView === "children") return resources.portal;
      return [];
    })();

    const rows = asRows(raw);
    const query = search.trim().toLowerCase();
    if (!query) return rows;
    return rows.filter((row) =>
      Object.values(row).some((value) => String(value ?? "").toLowerCase().includes(query)),
    );
  }, [activeView, portalData, resources, role, search]);

  const stats = (() => {
    if (role === "school_admin") {
      return [
        { label: "Students", value: asRows(resources.students).length, icon: "students", tone: "blue" },
        { label: "Staff members", value: asRows(resources.staff).length, icon: "staff", tone: "violet" },
        { label: "Classes", value: asRows(resources.classes).length, icon: "academics", tone: "amber" },
        { label: "Notices", value: asRows(resources.notices).length, icon: "notices", tone: "green" },
      ];
    }
    if (role === "teacher") {
      return [
        { label: "Teaching groups", value: asRows(portalData.assignments).length, icon: "academics", tone: "blue" },
        { label: "Assignments", value: asRows(portalData.pending_work).length, icon: "assignments", tone: "violet" },
        { label: "Schedule entries", value: asRows(portalData.timetable).length, icon: "timetable", tone: "amber" },
        { label: "Notices", value: asRows(portalData.notices).length, icon: "notices", tone: "green" },
      ];
    }
    if (role === "student") {
      return [
        { label: "Assignments", value: asRows(portalData.assignments).length, icon: "assignments", tone: "blue" },
        { label: "Classes this week", value: asRows(portalData.timetable).length, icon: "timetable", tone: "violet" },
        { label: "Attendance records", value: asRows(portalData.attendance).length, icon: "attendance", tone: "amber" },
        { label: "Published results", value: asRows(portalData.results).length, icon: "results", tone: "green" },
      ];
    }
    if (role === "parent") {
      return [
        { label: "Linked children", value: asRows(resources.portal).length, icon: "students", tone: "blue" },
        { label: "School", value: home?.school_name || "—", icon: "academics", tone: "violet" },
      ];
    }
    return [
      { label: "Account", value: "Active", icon: "staff", tone: "blue" },
      { label: "School", value: home?.school_name || "—", icon: "academics", tone: "violet" },
    ];
  })();

  const copy = panelCopy[activeView];
  const activeErrorKey =
    role === "teacher" || role === "student" || role === "parent"
      ? "portal"
      : activeView;
  const activeError = errors[activeErrorKey];
  const columns: Record<View, [string, string][]> = {
    overview: [],
    students: [["Admission no.", "admission_number"], ["Student", "first_name"], ["Last name", "last_name"], ["Gender", "gender"]],
    staff: [["Employee no.", "employee_number"], ["Name", "full_name"], ["Department", "department"], ["Designation", "designation"]],
    academics: [["Class", "name"], ["Code", "code"], ["Grade", "grade_level"], ["Status", "status"]],
    notices: [["Notice", "title"], ["Audience", "audience"], ["Published", "publish_at"], ["Status", "status"]],
    classes: [["Class / subject", "subject_name"], ["Class", "class_name"], ["Section", "section_name"], ["Status", "status"]],
    assignments: [["Assignment", "title"], ["Subject", "subject_name"], ["Due date", "due_at"], ["Status", "status"]],
    timetable: [["Day", "weekday"], ["Subject", "subject_name"], ["Starts", "start_time"], ["Ends", "end_time"]],
    attendance: [["Date", "attendance_date"], ["Status", "status"], ["Class", "class_name"]],
    results: [["Exam", "exam_name"], ["Term", "term_name"], ["Published", "published_at"], ["Status", "status"]],
    fees: [["Description", "description"], ["Amount due", "amount_due"], ["Due date", "due_at"], ["Status", "status"]],
    resources: [["Resource", "title"], ["Subject", "subject_name"], ["Type", "resource_type"], ["Added", "created_at"]],
    children: [["Student", "first_name"], ["Last name", "last_name"], ["Admission no.", "admission_number"], ["Class", "class_name"]],
    admissions: [],
    finance: [],
    examinations: [],
    hr: [],
    transport: [],
    library: [],
    inventory: [],
  };

  async function submitCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!createKind) return;
    const token = sessionStorage.getItem("sms_token");
    if (!token) {
      router.replace("/login");
      return;
    }
    const values = Object.fromEntries(new FormData(event.currentTarget).entries());
    const payload: Record<string, string> = {};
    for (const [key, value] of Object.entries(values)) {
      if (String(value).trim() !== "") payload[key] = String(value);
    }
    if (createKind === "notices") {
      payload.publish_at = new Date(payload.publish_at).toISOString();
    }

    setSaving(true);
    setCreateError("");
    try {
      const response = await fetch(`${apiUrl}/api/v1/school/${createKind}`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });
      const body: unknown = await response.json().catch(() => null);
      if (!response.ok) throw new Error(errorText(body));
      setCreateKind(null);
      setRefreshKey((current) => current + 1);
    } catch (caught) {
      setCreateError(caught instanceof Error ? caught.message : "Could not save this record.");
    } finally {
      setSaving(false);
    }
  }

  function signOut() {
    sessionStorage.clear();
    router.replace("/login");
  }

  function openView(view: View) {
    setActiveView(view);
    setSearch("");
  }

  const viewAction: Partial<Record<View, CreateKind>> = {
    students: "students",
    staff: "staff",
    notices: "notices",
  };
  const createLabel: Record<CreateKind, string> = {
    students: "Add student",
    staff: "Add staff member",
    notices: "Post notice",
  };

  return (
    <div className="min-h-screen bg-[#f5f7fb] text-slate-900">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[252px] flex-col bg-[#101c36] text-white lg:flex">
        <div className="flex h-[76px] items-center gap-3 border-b border-white/10 px-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500 text-xs font-extrabold tracking-wide">SMS</div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold">School Portal</p>
            <p className="truncate text-xs text-slate-400">{home?.school_name || "Management system"}</p>
          </div>
        </div>
        <div className="px-4 pt-7">
          <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">Workspace</p>
          <nav className="space-y-1">
            {navigation.map((item) => {
              const selected = activeView === item.key;
              return (
                <button
                  key={item.key}
                  onClick={() => openView(item.key)}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${
                    selected ? "bg-blue-500 text-white shadow-lg shadow-blue-950/20" : "text-slate-300 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon name={item.icon} />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>
        <div className="mt-auto border-t border-white/10 p-4">
          <div className="flex items-center gap-3 rounded-xl bg-white/[0.06] p-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-blue-400/20 text-xs font-bold text-blue-200">{initials || "U"}</div>
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-semibold">{displayName}</p>
              <p className="truncate text-[11px] text-slate-400">{home?.role_name || "School user"}</p>
            </div>
          </div>
        </div>
      </aside>

      <div className="lg:pl-[252px]">
        <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl">
          <div className="flex h-[76px] items-center justify-between gap-4 px-5 sm:px-8">
            <div className="min-w-0">
              <p className="truncate text-sm font-bold text-slate-900 lg:hidden">{home?.school_name || "School Portal"}</p>
              <p className="hidden text-sm font-semibold text-slate-700 lg:block">{copy?.title || "Overview"}</p>
              <p className="mt-0.5 hidden text-xs text-slate-400 sm:block">{home?.role_name || "School account"} workspace</p>
            </div>
            <div className="flex items-center gap-2 sm:gap-4">
              <span className="hidden text-xs font-medium text-slate-500 sm:block">
                {new Date().toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}
              </span>
              <button
                onClick={() => setRefreshKey((current) => current + 1)}
                disabled={loading}
                aria-label="Refresh dashboard"
                title="Refresh dashboard"
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 text-slate-600 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700 disabled:opacity-50"
              >
                <Icon name="refresh" />
              </button>
              <div className="hidden h-8 w-px bg-slate-200 sm:block" />
              <div className="hidden text-right sm:block">
                <p className="max-w-40 truncate text-xs font-semibold text-slate-800">{displayName}</p>
                <p className="text-[11px] text-slate-400">{home?.email || ""}</p>
              </div>
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-blue-100 text-xs font-bold text-blue-700">{initials || "U"}</div>
              <button onClick={signOut} className="hidden items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold text-slate-500 transition hover:bg-slate-100 hover:text-slate-900 sm:flex">
                <Icon name="logout" />
                Sign out
              </button>
            </div>
          </div>
          <nav className="portal-nav-scroll flex gap-1 overflow-x-auto border-t border-slate-100 px-4 py-2 lg:hidden">
            {navigation.map((item) => (
              <button
                key={item.key}
                onClick={() => openView(item.key)}
                className={`shrink-0 rounded-lg px-3 py-2 text-xs font-semibold ${activeView === item.key ? "bg-blue-600 text-white" : "text-slate-600 hover:bg-slate-100"}`}
              >
                {item.label}
              </button>
            ))}
            <button onClick={signOut} className="ml-auto shrink-0 rounded-lg px-3 py-2 text-xs font-semibold text-slate-500 sm:hidden">Sign out</button>
          </nav>
        </header>

        <main className="mx-auto max-w-[1440px] px-5 py-7 sm:px-8 sm:py-9">
          {errors.home ? (
            <div role="alert" className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{errors.home}</div>
          ) : null}
          {activeView === "overview" ? (
            <>
              <section className="relative overflow-hidden rounded-[26px] bg-gradient-to-br from-[#1e4fd8] via-[#245ee9] to-[#4a7cf0] p-6 text-white shadow-xl shadow-blue-900/10 sm:p-8">
                <div className="pointer-events-none absolute -right-10 -top-24 h-72 w-72 rounded-full border-[38px] border-white/[0.07]" />
                <div className="pointer-events-none absolute -bottom-28 right-40 h-56 w-56 rounded-full bg-white/[0.06]" />
                <div className="relative flex flex-col justify-between gap-7 sm:flex-row sm:items-end">
                  <div>
                    <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1.5 text-[11px] font-semibold tracking-wide text-blue-50">
                      <span className="h-1.5 w-1.5 rounded-full bg-emerald-300" />
                      {home?.role_name || "School account"} workspace
                    </span>
                    <h1 className="mt-5 text-2xl font-bold tracking-tight sm:text-3xl">
                      Good {new Date().getHours() < 12 ? "morning" : new Date().getHours() < 18 ? "afternoon" : "evening"}, {firstName}
                    </h1>
                    <p className="mt-2 max-w-xl text-sm leading-6 text-blue-100">
                      Here&apos;s what&apos;s happening at {home?.school_name || "your school"}. Your portal is ready for the day.
                    </p>
                  </div>
                  <button
                    onClick={() => setRefreshKey((current) => current + 1)}
                    disabled={loading}
                    className="inline-flex h-11 shrink-0 items-center justify-center gap-2 self-start rounded-xl bg-white px-4 text-sm font-bold text-blue-700 shadow-sm transition hover:bg-blue-50 disabled:opacity-60 sm:self-auto"
                  >
                    <Icon name="refresh" />
                    Refresh overview
                  </button>
                </div>
              </section>

              <section className={`mt-6 grid gap-4 ${stats.length === 2 ? "sm:grid-cols-2" : "sm:grid-cols-2 xl:grid-cols-4"}`}>
                {stats.map((stat) => (
                  <article key={stat.label} className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm shadow-slate-900/[0.02]">
                    <div className="flex items-start justify-between">
                      <span className={`flex h-10 w-10 items-center justify-center rounded-xl ${stat.tone === "blue" ? "bg-blue-50 text-blue-600" : stat.tone === "violet" ? "bg-violet-50 text-violet-600" : stat.tone === "amber" ? "bg-amber-50 text-amber-600" : "bg-emerald-50 text-emerald-600"}`}>
                        <Icon name={stat.icon} />
                      </span>
                      {loading ? <span className="h-6 w-10 animate-pulse rounded bg-slate-100" /> : null}
                    </div>
                    <p className="mt-5 text-2xl font-bold tracking-tight text-slate-900">{loading ? "—" : stat.value}</p>
                    <p className="mt-1 text-xs font-medium text-slate-500">{stat.label}</p>
                  </article>
                ))}
              </section>

              <section className="mt-7 grid gap-5 xl:grid-cols-[1.55fr_1fr]">
                <article className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm sm:p-6">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">Your workspace</h2>
                      <p className="mt-1 text-xs text-slate-500">Jump back into the areas you use most.</p>
                    </div>
                    <span className="rounded-full bg-emerald-50 px-2.5 py-1 text-[10px] font-bold uppercase tracking-wide text-emerald-700">Live data</span>
                  </div>
                  <div className="mt-5 grid gap-3 sm:grid-cols-2">
                    {navigation.filter((item) => item.key !== "overview").slice(0, 4).map((item) => (
                      <button
                        key={item.key}
                        onClick={() => openView(item.key)}
                        className="group flex items-center gap-3 rounded-xl border border-slate-100 p-3.5 text-left transition hover:border-blue-200 hover:bg-blue-50/60"
                      >
                        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-50 text-slate-600 transition group-hover:bg-white group-hover:text-blue-600"><Icon name={item.icon} /></span>
                        <span className="min-w-0 flex-1">
                          <span className="block text-sm font-semibold text-slate-800">{item.label}</span>
                          <span className="mt-0.5 block text-[11px] text-slate-400">Open {item.label.toLowerCase()}</span>
                        </span>
                        <span className="text-lg text-slate-300 transition group-hover:translate-x-0.5 group-hover:text-blue-600">›</span>
                      </button>
                    ))}
                    {navigation.length === 1 ? (
                      <div className="rounded-xl border border-dashed border-slate-200 p-4 text-sm text-slate-500 sm:col-span-2">
                        Your account is active. Ask a school administrator to assign the modules you need.
                      </div>
                    ) : null}
                  </div>
                </article>

                <article className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm sm:p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <h2 className="text-base font-bold text-slate-900">Account overview</h2>
                      <p className="mt-1 text-xs text-slate-500">Your signed-in school identity.</p>
                    </div>
                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-sm font-bold text-indigo-600">{initials || "U"}</span>
                  </div>
                  <dl className="mt-5 space-y-4">
                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <dt className="text-xs text-slate-500">Name</dt><dd className="truncate text-right text-xs font-semibold text-slate-800">{displayName}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <dt className="text-xs text-slate-500">Email</dt><dd className="max-w-[65%] truncate text-right text-xs font-semibold text-slate-800">{home?.email || "—"}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4 border-b border-slate-100 pb-3">
                      <dt className="text-xs text-slate-500">Role</dt><dd className="text-right text-xs font-semibold text-slate-800">{home?.role_name || "School user"}</dd>
                    </div>
                    <div className="flex items-center justify-between gap-4">
                      <dt className="text-xs text-slate-500">School</dt><dd className="max-w-[65%] truncate text-right text-xs font-semibold text-slate-800">{home?.school_name || "—"}</dd>
                    </div>
                  </dl>
                </article>
              </section>

              {role === "school_admin" ? (
                <section className="mt-5 rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm sm:p-6">
                  <div className="flex items-center justify-between gap-4">
                    <div><h2 className="text-base font-bold text-slate-900">Latest school notices</h2><p className="mt-1 text-xs text-slate-500">Recent announcements from your school.</p></div>
                    <button onClick={() => openView("notices")} className="text-xs font-bold text-blue-700 hover:text-blue-800">View all</button>
                  </div>
                  <div className="mt-4 divide-y divide-slate-100">
                    {asRows(resources.notices).slice(0, 3).map((notice, index) => (
                      <div key={String(notice.id || index)} className="flex items-center gap-3 py-3">
                        <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-amber-50 text-amber-600"><Icon name="notices" /></span>
                        <div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-slate-800">{formatValue(notice.title)}</p><p className="mt-0.5 text-xs text-slate-400">{formatValue(notice.audience)} · {formatValue(notice.publish_at)}</p></div>
                      </div>
                    ))}
                    {!loading && asRows(resources.notices).length === 0 ? <p className="py-5 text-center text-sm text-slate-400">No notices yet. Post an announcement to keep everyone informed.</p> : null}
                  </div>
                </section>
              ) : null}
            </>
          ) : isManagedModule(activeView) ? (
            <ModuleWorkspace
              module={activeView}
              refreshKey={refreshKey}
              onRefresh={() => setRefreshKey((current) => current + 1)}
              permissions={permissions}
            />
          ) : (
            <section>
              <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div>
                  <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700"><button onClick={() => openView("overview")} className="hover:underline">Overview</button><span className="text-slate-300">/</span><span>{copy?.title || "Workspace"}</span></div>
                  <h1 className="text-2xl font-bold tracking-tight text-slate-950">{copy?.title || "Workspace"}</h1>
                  <p className="mt-1.5 text-sm text-slate-500">{copy?.description}</p>
                </div>
                <div className="flex flex-col gap-2 sm:flex-row">
                  {viewAction[activeView] ? (
                    <button onClick={() => { setCreateError(""); setCreateKind(viewAction[activeView]!); }} className="inline-flex h-10 items-center justify-center gap-2 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-blue-700">
                      <Icon name="plus" />{createLabel[viewAction[activeView]!]}
                    </button>
                  ) : null}
                  <label>
                    <span className="sr-only">Search this section</span>
                    <span className="relative block">
                      <span className="pointer-events-none absolute inset-y-0 left-3 flex items-center text-slate-400"><Icon name="search" /></span>
                      <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search..." className="h-10 w-full rounded-xl border border-slate-200 bg-white pl-10 pr-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-100 sm:w-56" />
                    </span>
                  </label>
                </div>
              </div>

              {activeError ? (
                <div role="status" className="mb-4 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
                  {activeError}
                </div>
              ) : null}

              <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
                <div className="flex items-center justify-between border-b border-slate-100 px-5 py-4">
                  <div><p className="text-sm font-bold text-slate-900">{copy?.title}</p><p className="mt-0.5 text-xs text-slate-400">{loading ? "Loading records…" : `${currentRows.length} record${currentRows.length === 1 ? "" : "s"}`}</p></div>
                  <span className="rounded-lg bg-slate-50 px-2.5 py-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">{home?.role_name}</span>
                </div>
                {loading ? (
                  <div className="space-y-3 p-5">{[1, 2, 3].map((item) => <div key={item} className="h-12 animate-pulse rounded-lg bg-slate-50" />)}</div>
                ) : currentRows.length === 0 ? (
                  <div className="flex flex-col items-center px-6 py-16 text-center">
                    <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-50 text-slate-400"><Icon name={navigation.find((item) => item.key === activeView)?.icon || "overview"} /></span>
                    <h3 className="mt-4 text-sm font-bold text-slate-800">Nothing to show yet</h3>
                    <p className="mt-1 max-w-md text-xs leading-5 text-slate-500">
                      {activeError
                        ? "This account may need to be linked to a school record before this information is available."
                        : "There are no records in this section yet. New school records will appear here when they are added."}
                    </p>
                    {viewAction[activeView] ? <button onClick={() => { setCreateError(""); setCreateKind(viewAction[activeView]!); }} className="mt-4 rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700">{createLabel[viewAction[activeView]!]}</button> : null}
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full min-w-[560px] text-left">
                      <thead><tr className="bg-slate-50/80">{columns[activeView].map(([label]) => <th key={label} className="px-5 py-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</th>)}</tr></thead>
                      <tbody className="divide-y divide-slate-100">
                        {currentRows.map((row, index) => (
                          <tr key={String(row.id || index)} className="transition hover:bg-slate-50/70">
                            {columns[activeView].map(([label, key]) => (
                              <td key={label} className="px-5 py-3.5 text-xs text-slate-700">{formatValue(row[key])}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            </section>
          )}

          <footer className="mt-8 flex flex-col justify-between gap-2 border-t border-slate-200/80 py-5 text-[11px] text-slate-400 sm:flex-row">
            <span>© {new Date().getFullYear()} {home?.school_name || "School Portal"}</span>
            <span>Signed in as {home?.role_name || "School user"}</span>
          </footer>
        </main>
      </div>

      {createKind ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm" onMouseDown={(event) => { if (event.target === event.currentTarget) setCreateKind(null); }}>
          <form onSubmit={submitCreate} className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-lg font-bold text-slate-900">{createLabel[createKind]}</p><p className="mt-1 text-xs text-slate-500">This record will be saved to {home?.school_name}.</p></div>
              <button type="button" aria-label="Close dialog" onClick={() => setCreateKind(null)} className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100 hover:text-slate-700">×</button>
            </div>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              {createKind === "students" ? (
                <>
                  <FormField name="admission_number" label="Admission number" required />
                  <FormField name="first_name" label="First name" required />
                  <FormField name="last_name" label="Last name" required />
                  <FormField name="date_of_birth" label="Date of birth" type="date" />
                  <label className="grid gap-1.5 text-xs font-semibold text-slate-700"><span>Gender</span><select name="gender" className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm font-normal outline-none focus:border-blue-400"><option value="">Not specified</option><option>Female</option><option>Male</option><option>Other</option></select></label>
                </>
              ) : createKind === "staff" ? (
                <>
                  <FormField name="employee_number" label="Employee number" required />
                  <FormField name="full_name" label="Full name" required />
                  <FormField name="email" label="Email address" type="email" />
                  <FormField name="department" label="Department" />
                  <FormField name="designation" label="Designation" />
                </>
              ) : (
                <>
                  <FormField name="title" label="Notice title" required />
                  <label className="grid gap-1.5 text-xs font-semibold text-slate-700"><span>Audience</span><select name="audience" required className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm font-normal outline-none focus:border-blue-400"><option value="all">Everyone</option><option value="students">Students</option><option value="parents">Parents</option><option value="staff">Staff</option><option value="teachers">Teachers</option></select></label>
                  <label className="grid gap-1.5 text-xs font-semibold text-slate-700 sm:col-span-2"><span>Message</span><textarea name="body" required rows={4} className="rounded-lg border border-slate-200 px-3 py-2 text-sm font-normal outline-none focus:border-blue-400" /></label>
                  <FormField name="publish_at" label="Publish date and time" type="datetime-local" required />
                </>
              )}
            </div>
            {createError ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{createError}</p> : null}
            <div className="mt-6 flex justify-end gap-2">
              <button type="button" onClick={() => setCreateKind(null)} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button>
              <button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">{saving ? "Saving…" : "Save record"}</button>
            </div>
          </form>
        </div>
      ) : null}
    </div>
  );
}

function FormField({
  name,
  label,
  type = "text",
  required = false,
}: {
  name: string;
  label: string;
  type?: string;
  required?: boolean;
}) {
  return (
    <label className="grid gap-1.5 text-xs font-semibold text-slate-700">
      <span>{label}</span>
      <input
        name={name}
        type={type}
        required={required}
        className="h-10 rounded-lg border border-slate-200 px-3 text-sm font-normal outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-50"
      />
    </label>
  );
}
