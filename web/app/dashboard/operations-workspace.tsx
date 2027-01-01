"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const inputClass = "h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-50";
const labelClass = "grid gap-1.5 text-xs font-semibold text-slate-700";

type OperationsModule = "hr" | "transport" | "library" | "inventory";
type Row = Record<string, unknown>;
type OperationTab = "departments" | "contracts" | "leave" | "attendance" | "payroll" | "fleet" | "routes" | "catalog" | "loans" | "items" | "low-stock" | "purchases";
type OperationForm =
  | "department" | "contract" | "leave" | "attendance" | "payroll"
  | "vehicle" | "driver" | "route" | "stop" | "assignment"
  | "category" | "book" | "copy" | "loan" | "reservation"
  | "location" | "item" | "movement" | "asset" | "purchase"
  | null;
type Collections = {
  departments: Row[];
  contracts: Row[];
  leave: Row[];
  attendance: Row[];
  payslips: Row[];
  vehicles: Row[];
  routes: Row[];
  categories: Row[];
  books: Row[];
  loans: Row[];
  items: Row[];
  lowStock: Row[];
  years: Row[];
  staff: Row[];
  students: Row[];
};
const emptyCollections: Collections = {
  departments: [], contracts: [], leave: [], attendance: [], payslips: [],
  vehicles: [], routes: [], categories: [], books: [], loans: [], items: [],
  lowStock: [], years: [], staff: [], students: [],
};

function text(value: unknown): string {
  return value === null || value === undefined ? "" : String(value);
}

function bodyError(body: unknown): string {
  if (typeof body === "string") return body;
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return "The request could not be completed.";
}

function labelOf(row: Row): string {
  const name = text(row.name) || [row.first_name, row.last_name].map(text).filter(Boolean).join(" ") || text(row.full_name);
  return [name || "Record", text(row.code) || text(row.registration_number) || text(row.admission_number)].filter(Boolean).join(" · ");
}

function display(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value).replace(/_/g, " ");
}

function Badge({ value }: { value: unknown }) {
  const status = text(value).toLowerCase();
  const tone = ["approved", "returned", "present", "active", "paid"].includes(status)
    ? "bg-emerald-50 text-emerald-700"
    : ["rejected", "cancelled", "absent", "inactive"].includes(status)
      ? "bg-red-50 text-red-700"
      : ["pending", "draft", "issued", "late"].includes(status)
        ? "bg-amber-50 text-amber-700"
        : "bg-slate-100 text-slate-600";
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold ${tone}`}>{status.replace(/_/g, " ") || "—"}</span>;
}

const moduleTitle: Record<OperationsModule, string> = {
  hr: "Human resources",
  transport: "Transport",
  library: "Library",
  inventory: "Inventory",
};

export default function OperationsWorkspace({
  module,
  permissions,
  refreshKey,
  onRefresh,
}: {
  module: OperationsModule;
  permissions: string[];
  refreshKey: number;
  onRefresh: () => void;
}) {
  const router = useRouter();
  const has = (permission: string) => permissions.includes(permission);
  const canAcademic = has("school.academic.manage");
  const canStaffLookup = has("school.staff.manage");
  const canStudentLookup = has("school.students.manage");
  const canLeaveReview = has("hr.leave.approve");
  const canPayrollReview = has("hr.payroll.approve");
  const canPurchaseReview = has("inventory.purchase_requests.approve");
  const [data, setData] = useState<Collections>(emptyCollections);
  const [localPayroll, setLocalPayroll] = useState<Row[]>([]);
  const [localPurchases, setLocalPurchases] = useState<Row[]>([]);
  const [errors, setErrors] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [search, setSearch] = useState("");
  const [tab, setTab] = useState<OperationTab>(defaultTab(module, permissions));
  const [activeForm, setActiveForm] = useState<OperationForm>(null);
  const [formError, setFormError] = useState("");

  const request = useCallback(async (path: string, init?: RequestInit): Promise<unknown> => {
    const token = sessionStorage.getItem("sms_token");
    if (!token) {
      router.replace("/login");
      throw new Error("Please sign in again.");
    }
    const headers = new Headers(init?.headers);
    headers.set("Authorization", `Bearer ${token}`);
    if (init?.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
    const response = await fetch(`${apiUrl}${path}`, { ...init, headers });
    if (response.status === 401) {
      sessionStorage.removeItem("sms_token");
      router.replace("/login");
      throw new Error("Your session has expired. Please sign in again.");
    }
    if (response.status === 204) return null;
    const body: unknown = await response.json().catch(() => null);
    if (!response.ok) throw new Error(bodyError(body));
    return body;
  }, [router]);

  useEffect(() => {
    let cancelled = false;
    const endpoints: { key: keyof Collections; path: string; permission: string }[] = [];
    if (module === "hr") {
      endpoints.push(
        { key: "departments", path: "/api/v1/hr/departments", permission: "hr.departments.manage" },
        { key: "contracts", path: "/api/v1/hr/contracts", permission: "hr.contracts.manage" },
        { key: "leave", path: "/api/v1/hr/leave-applications", permission: "hr.leave.manage" },
        { key: "attendance", path: "/api/v1/hr/staff-attendance", permission: "hr.attendance.manage" },
        { key: "payslips", path: "/api/v1/hr/payslips", permission: "hr.payroll.manage" },
      );
    } else if (module === "transport") {
      endpoints.push(
        { key: "vehicles", path: "/api/v1/support/transport/vehicles", permission: "transport.manage" },
        { key: "routes", path: "/api/v1/support/transport/routes", permission: "transport.manage" },
      );
    } else if (module === "library") {
      endpoints.push(
        { key: "categories", path: "/api/v1/support/library/categories", permission: "library.manage" },
        { key: "books", path: "/api/v1/support/library/books", permission: "library.manage" },
        { key: "loans", path: "/api/v1/support/library/loans", permission: "library.manage" },
      );
    } else {
      endpoints.push(
        { key: "items", path: "/api/v1/support/inventory/items", permission: "inventory.manage" },
        { key: "lowStock", path: "/api/v1/support/inventory/low-stock", permission: "inventory.manage" },
      );
    }
    if (module === "hr" && canAcademic) endpoints.push({ key: "years", path: "/api/v1/school/academic-years", permission: "school.academic.manage" });
    if ((module === "hr" || module === "transport") && canStaffLookup) endpoints.push({ key: "staff", path: "/api/v1/school/staff", permission: "school.staff.manage" });
    if ((module === "transport" || module === "library") && canStudentLookup) endpoints.push({ key: "students", path: "/api/v1/school/students", permission: "school.students.manage" });

    async function load() {
      setLoading(true);
      setErrors([]);
      await Promise.all(endpoints.filter((endpoint) => permissions.includes(endpoint.permission)).map(async ({ key, path }) => {
        try {
          const result = await request(path);
          if (!Array.isArray(result)) throw new Error("The server returned an unexpected records format.");
          if (!cancelled) setData((current) => ({ ...current, [key]: result as Row[] }));
        } catch (caught) {
          if (!cancelled) setErrors((current) => [...current, `${key}: ${caught instanceof Error ? caught.message : "Could not load."}`]);
        }
      }));
      if (module === "inventory" && permissions.some((permission) =>
        permission === "inventory.purchase_requests.manage" ||
        permission === "inventory.purchase_requests.approve"
      )) {
        try {
          const purchases = await request("/api/v1/support/inventory/purchase-requests");
          if (!cancelled && Array.isArray(purchases)) setLocalPurchases(purchases as Row[]);
        } catch (caught) {
          if (!cancelled) setErrors((current) => [
            ...current,
            `purchases: ${caught instanceof Error ? caught.message : "Could not load."}`,
          ]);
        }
      }
      if (!cancelled) setLoading(false);
    }
    void load();
    return () => { cancelled = true; };
  }, [module, refreshKey, request, canAcademic, canStaffLookup, canStudentLookup, permissions]);

  const tabs: { key: OperationTab; label: string; permission: string }[] =
    module === "hr" ? [
      { key: "departments", label: "Departments", permission: "hr.departments.manage" },
      { key: "contracts", label: "Contracts", permission: "hr.contracts.manage" },
      { key: "leave", label: "Leave", permission: "hr.leave.manage" },
      { key: "attendance", label: "Attendance", permission: "hr.attendance.manage" },
      { key: "payroll", label: "Payroll", permission: "hr.payroll.manage" },
    ] : module === "transport" ? [
      { key: "fleet", label: "Fleet", permission: "transport.manage" },
      { key: "routes", label: "Routes & assignments", permission: "transport.manage" },
    ] : module === "library" ? [
      { key: "catalog", label: "Catalogue", permission: "library.manage" },
      { key: "loans", label: "Loans & reservations", permission: "library.manage" },
    ] : [
      { key: "items", label: "Stock", permission: "inventory.manage" },
      { key: "low-stock", label: "Low stock", permission: "inventory.manage" },
      { key: "purchases", label: "Purchase requests", permission: "inventory.purchase_requests.manage" },
    ];

  const listRows = useMemo(() => rowsForTab(module, tab, data, localPayroll, localPurchases), [module, tab, data, localPayroll, localPurchases]);
  const filteredRows = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return listRows;
    return listRows.filter((row) => Object.values(row).some((value) => text(value).toLowerCase().includes(query)));
  }, [listRows, search]);

  function showForm(form: OperationForm) {
    setFormError("");
    setActiveForm(form);
  }

  async function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeForm) return;
    const values = new FormData(event.currentTarget);
    const field = (name: string) => text(values.get(name)).trim();
    const number = (name: string) => Number(field(name));
    let path = "";
    let payload: Row = {};
    switch (activeForm) {
      case "department":
        path = "/api/v1/hr/departments";
        payload = { code: field("code"), name: field("name") };
        break;
      case "contract":
        path = "/api/v1/hr/contracts";
        payload = { staff_id: field("staff_id"), department_id: field("department_id") || null, designation_id: field("designation_id") || null, contract_type: field("contract_type"), start_date: field("start_date"), end_date: field("end_date") || null, base_salary: number("base_salary") };
        break;
      case "leave":
        path = "/api/v1/hr/leave-applications";
        payload = { staff_id: field("staff_id"), leave_type_id: field("leave_type_id"), start_date: field("start_date"), end_date: field("end_date"), reason: field("reason") };
        break;
      case "attendance":
        path = "/api/v1/hr/staff-attendance";
        payload = { staff_id: field("staff_id"), attendance_date: field("attendance_date"), status: field("status"), adjustment_reason: field("adjustment_reason") || null };
        break;
      case "payroll":
        path = "/api/v1/hr/payroll";
        payload = { academic_year_id: field("academic_year_id"), payroll_month: field("payroll_month") };
        break;
      case "vehicle":
        path = "/api/v1/support/transport/vehicles";
        payload = { registration_number: field("registration_number"), name: field("name"), capacity: number("capacity") };
        break;
      case "driver":
        path = "/api/v1/support/transport/drivers";
        payload = { full_name: field("full_name"), phone: field("phone"), license_number: field("license_number") };
        break;
      case "route":
        path = "/api/v1/support/transport/routes";
        payload = { code: field("code"), name: field("name"), vehicle_id: field("vehicle_id") || null, driver_id: field("driver_id") || null, capacity: number("capacity") };
        break;
      case "stop":
        path = `/api/v1/support/transport/routes/${field("route_id")}/stops`;
        payload = { name: field("name"), sequence: number("sequence"), pickup_time: field("pickup_time") || null, dropoff_time: field("dropoff_time") || null };
        break;
      case "assignment":
        path = "/api/v1/support/transport/assignments";
        payload = { student_id: field("student_id"), route_id: field("route_id"), stop_id: field("stop_id") };
        break;
      case "category":
        path = "/api/v1/support/library/categories";
        payload = { code: field("code"), name: field("name") };
        break;
      case "book":
        path = "/api/v1/support/library/books";
        payload = { category_id: field("category_id") || null, title: field("title"), identifier: field("identifier"), author_name: field("author_name") };
        break;
      case "copy":
        path = `/api/v1/support/library/books/${field("book_id")}/copies`;
        payload = { copy_identifier: field("copy_identifier") };
        break;
      case "loan":
        path = "/api/v1/support/library/loans";
        payload = { copy_id: field("copy_id"), borrower_type: field("borrower_type"), borrower_id: field("borrower_id"), due_days: number("due_days") || 14 };
        break;
      case "reservation":
        path = "/api/v1/support/library/reservations";
        payload = { book_id: field("book_id"), borrower_type: field("borrower_type"), borrower_id: field("borrower_id") };
        break;
      case "location":
        path = "/api/v1/support/inventory/locations";
        payload = { code: field("code"), name: field("name") };
        break;
      case "item":
        path = "/api/v1/support/inventory/items";
        payload = { code: field("code"), name: field("name"), category: field("category"), unit: field("unit"), minimum_stock: number("minimum_stock") || 0 };
        break;
      case "movement":
        path = "/api/v1/support/inventory/movements";
        payload = { item_id: field("item_id"), location_id: field("location_id") || null, movement_type: field("movement_type"), quantity: number("quantity"), reference: field("reference") || null, reason: field("reason") || null };
        break;
      case "asset":
        path = "/api/v1/support/inventory/assets";
        payload = { item_id: field("item_id"), asset_tag: field("asset_tag"), location_id: field("location_id") || null, condition: field("condition"), assigned_to: field("assigned_to") || null };
        break;
      case "purchase":
        path = "/api/v1/support/inventory/purchase-requests";
        payload = { item_id: field("item_id"), quantity: number("quantity"), reason: field("reason") };
        break;
    }
    setSaving(true);
    setFormError("");
    try {
      const created = await request(path, { method: "POST", body: JSON.stringify(payload) });
      if (activeForm === "payroll" && created && typeof created === "object") setLocalPayroll((current) => [created as Row, ...current]);
      if (activeForm === "purchase" && created && typeof created === "object") setLocalPurchases((current) => [created as Row, ...current]);
      setActiveForm(null);
      onRefresh();
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "The record could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  async function action(path: string, payload: Row = {}) {
    setSaving(true);
    setErrors([]);
    try {
      await request(path, { method: "POST", body: JSON.stringify(payload) });
      onRefresh();
    } catch (caught) {
      setErrors([caught instanceof Error ? caught.message : "The action could not be completed."]);
    } finally {
      setSaving(false);
    }
  }

  const formTitle: Record<Exclude<OperationForm, null>, string> = {
    department: "Add department", contract: "Add employment contract", leave: "Apply for leave",
    attendance: "Record staff attendance", payroll: "Prepare monthly payroll",
    vehicle: "Add vehicle", driver: "Register driver", route: "Create route", stop: "Add route stop", assignment: "Assign student to route",
    category: "Add library category", book: "Add book", copy: "Register book copy", loan: "Issue book", reservation: "Reserve book",
    location: "Add stock location", item: "Add inventory item", movement: "Record stock movement", asset: "Register asset", purchase: "Request purchase",
  };

  const availableTabs = tabs.filter((item) => has(item.permission));
  const visibleActions = actionsFor(module, tab, permissions);
  const title = moduleTitle[module];

  return (
    <section>
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div><div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700"><span>School portal</span><span className="text-slate-300">/</span><span>{title}</span></div><h1 className="text-2xl font-bold tracking-tight text-slate-950">{title}</h1><p className="mt-1.5 text-sm text-slate-500">Manage day-to-day operations with server-validated records and approvals.</p></div>
        <button onClick={onRefresh} disabled={loading} className="h-10 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50">Refresh</button>
      </div>
      {errors.length ? <div role="alert" className="mb-4 space-y-1 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">{errors.map((error) => <p key={error}>{error}</p>)}</div> : null}
      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center"><div className="flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">{availableTabs.map((item) => <button key={item.key} onClick={() => setTab(item.key)} className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === item.key ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"}`}>{item.label}</button>)}</div><input aria-label={`Search ${title}`} value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search records" className={`${inputClass} sm:w-56`} /></div>
        {visibleActions.length ? <div className="flex flex-wrap gap-2 border-b border-slate-100 px-4 py-3">{visibleActions.map(({ form, label }) => <button key={form} onClick={() => showForm(form)} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-[10px] font-semibold text-slate-700 hover:bg-slate-50">{label}</button>)}</div> : null}
        {loading ? <div className="space-y-3 p-5">{[1, 2, 3].map((item) => <div key={item} className="h-12 animate-pulse rounded-xl bg-slate-50" />)}</div> : filteredRows.length ? (
          <div className="overflow-x-auto"><table className="w-full min-w-[640px] text-left"><thead><tr className="bg-slate-50/80">{columnsFor(module, tab).map((column) => <th key={column} className="px-5 py-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">{column.replace(/_/g, " ")}</th>)}<th className="px-5 py-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">Status</th><th className="px-5 py-3" /></tr></thead><tbody className="divide-y divide-slate-100">{filteredRows.map((row) => <tr key={text(row.id)} className="hover:bg-slate-50">{columnsFor(module, tab).map((column) => <td key={column} className="max-w-[280px] truncate px-5 py-3.5 text-xs text-slate-700">{display(row[column])}</td>)}<td className="px-5 py-3.5"><Badge value={row.status || row.condition} /></td><td className="px-5 py-3.5"><div className="flex gap-2">{module === "hr" && tab === "leave" && canLeaveReview && row.status === "pending" ? <><button disabled={saving} onClick={() => void action(`/api/v1/hr/leave-applications/${text(row.id)}/approve`, { status: "approved" })} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void action(`/api/v1/hr/leave-applications/${text(row.id)}/approve`, { status: "rejected" })} className="text-[10px] font-semibold text-red-600">Reject</button></> : null}{module === "hr" && tab === "payroll" && canPayrollReview && row.status === "draft" ? <><button disabled={saving} onClick={() => void action(`/api/v1/hr/payroll/${text(row.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void action(`/api/v1/hr/payroll/${text(row.id)}/cancel`)} className="text-[10px] font-semibold text-red-600">Cancel</button></> : null}{module === "library" && tab === "loans" && row.status === "issued" ? <button disabled={saving} onClick={() => { const fine = window.prompt("Fine amount, if any:", "0"); if (fine !== null && Number.isFinite(Number(fine)) && Number(fine) >= 0) void action(`/api/v1/support/library/loans/${text(row.id)}/return`, { fine_amount: Number(fine) }); }} className="text-[10px] font-semibold text-blue-700">Return book</button> : null}{module === "inventory" && tab === "purchases" && canPurchaseReview && row.status === "pending" ? <><button disabled={saving} onClick={() => void action(`/api/v1/support/inventory/purchase-requests/${text(row.id)}/review`, { status: "approved" })} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void action(`/api/v1/support/inventory/purchase-requests/${text(row.id)}/review`, { status: "rejected" })} className="text-[10px] font-semibold text-red-600">Reject</button></> : null}</div></td></tr>)}</tbody></table></div>
        ) : <div className="px-6 py-14 text-center"><h2 className="text-sm font-bold text-slate-800">No records yet</h2><p className="mt-1 text-xs text-slate-500">{emptyText(module, tab)}</p></div>}
      </div>

      {activeForm ? <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm"><form onSubmit={submitForm} className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-7"><div className="mb-5 flex items-start justify-between"><div><h2 className="text-lg font-bold text-slate-900">{formTitle[activeForm]}</h2><p className="mt-1 text-xs text-slate-500">The server checks record ownership and workflow rules.</p></div><button type="button" onClick={() => setActiveForm(null)} aria-label="Close form" className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100">×</button></div><div className="grid gap-4 sm:grid-cols-2">{renderFields(activeForm, data, canAcademic, canStaffLookup, canStudentLookup)}{activeForm === "contract" || activeForm === "leave" || activeForm === "attendance" ? !canStaffLookup ? <p className="text-[10px] text-amber-700 sm:col-span-2">Staff lookup permission is unavailable; enter a staff ID provided by your administrator.</p> : null : null}{["assignment", "loan", "reservation"].includes(activeForm) && !canStudentLookup ? <p className="text-[10px] text-amber-700 sm:col-span-2">Student lookup permission is unavailable; enter a student ID provided by your administrator.</p> : null}</div>{formError ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{formError}</p> : null}<div className="mt-6 flex justify-end gap-2"><button type="button" onClick={() => setActiveForm(null)} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button><button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">{saving ? "Saving…" : "Save"}</button></div></form></div> : null}
    </section>
  );
}

function defaultTab(module: OperationsModule, permissions: string[]): OperationTab {
  if (module === "hr") {
    const choices: [string, OperationTab][] = [
      ["hr.departments.manage", "departments"],
      ["hr.contracts.manage", "contracts"],
      ["hr.leave.manage", "leave"],
      ["hr.attendance.manage", "attendance"],
      ["hr.payroll.manage", "payroll"],
    ];
    return choices.find(([permission]) => permissions.includes(permission))?.[1] || "departments";
  }
  if (module === "transport") return "fleet";
  if (module === "library") return "catalog";
  return permissions.includes("inventory.manage") ? "items" : "purchases";
}

function rowsForTab(module: OperationsModule, tab: OperationTab, data: Collections, payroll: Row[], purchases: Row[]): Row[] {
  if (module === "hr") {
    if (tab === "departments") return data.departments;
    if (tab === "contracts") return data.contracts;
    if (tab === "leave") return data.leave;
    if (tab === "attendance") return data.attendance;
    if (tab === "payroll") return [...payroll, ...data.payslips];
  }
  if (module === "transport") return tab === "fleet" ? data.vehicles : data.routes;
  if (module === "library") return tab === "catalog" ? [...data.categories, ...data.books] : data.loans;
  if (module === "inventory") return tab === "items" ? data.items : tab === "low-stock" ? data.lowStock : purchases;
  return [];
}

function columnsFor(module: OperationsModule, tab: OperationTab): string[] {
  if (module === "hr") {
    if (tab === "departments") return ["code", "name"];
    if (tab === "contracts") return ["staff_id", "contract_type", "start_date", "end_date", "base_salary"];
    if (tab === "leave") return ["staff_id", "leave_type_id", "start_date", "end_date", "reason"];
    if (tab === "attendance") return ["staff_id", "attendance_date", "status"];
    return ["payroll_month", "academic_year_id", "staff_id", "gross_amount", "net_amount"];
  }
  if (module === "transport") return tab === "fleet" ? ["registration_number", "name", "capacity"] : ["code", "name", "capacity", "vehicle_id", "driver_id"];
  if (module === "library") return tab === "catalog" ? ["title", "identifier", "author_name", "name", "code"] : ["copy_id", "borrower_type", "borrower_id", "issued_at", "due_at", "returned_at"];
  if (tab === "low-stock") return ["code", "name", "quantity", "minimum_stock", "unit"];
  if (tab === "purchases") return ["item_id", "quantity", "reason"];
  return ["code", "name", "category", "unit", "minimum_stock", "quantity"];
}

function actionsFor(module: OperationsModule, tab: OperationTab, permissions: string[]): { form: Exclude<OperationForm, null>; label: string }[] {
  const has = (permission: string) => permissions.includes(permission);
  if (module === "hr") {
    if (tab === "departments") return [{ form: "department", label: "Add department" }];
    if (tab === "contracts") return [{ form: "contract", label: "Add contract" }];
    if (tab === "leave") return [{ form: "leave", label: "Apply for leave" }];
    if (tab === "attendance") return [{ form: "attendance", label: "Record attendance" }];
    if (tab === "payroll") return has("hr.payroll.manage") ? [{ form: "payroll", label: "Prepare payroll" }] : [];
  }
  if (module === "transport") {
    if (tab === "fleet") return [{ form: "vehicle", label: "Add vehicle" }, { form: "driver", label: "Register driver" }];
    return [{ form: "route", label: "Create route" }, { form: "stop", label: "Add stop" }, { form: "assignment", label: "Assign student" }];
  }
  if (module === "library") return tab === "catalog"
    ? [{ form: "category", label: "Add category" }, { form: "book", label: "Add book" }, { form: "copy", label: "Register copy" }]
    : [{ form: "loan", label: "Issue book" }, { form: "reservation", label: "Reserve book" }];
  if (tab === "items") return [{ form: "item", label: "Add item" }, { form: "location", label: "Add location" }, { form: "movement", label: "Record movement" }, { form: "asset", label: "Register asset" }];
  if (tab === "purchases" && has("inventory.purchase_requests.manage")) return [{ form: "purchase", label: "Request purchase" }];
  return [];
}

function emptyText(module: OperationsModule, tab: OperationTab): string {
  if (module === "hr" && tab === "leave") return "No leave applications found. Staff with permission can submit an application.";
  if (module === "library" && tab === "loans") return "No active or historical loans found.";
  if (module === "inventory" && tab === "low-stock") return "No items are currently below their configured minimum stock.";
  return "Create the first record to begin this workflow.";
}

function renderFields(form: Exclude<OperationForm, null>, data: Collections, canAcademic: boolean, canStaff: boolean, canStudents: boolean) {
  const lookup = (name: string, label: string, rows: Row[], allowed: boolean, optional = false) => (
    <label key={name} className={labelClass}>{label}{allowed && rows.length ? <select name={name} required={!optional} className={inputClass}><option value="">{optional ? "None selected" : `Choose ${label.toLowerCase()}`}</option>{rows.map((row) => <option key={text(row.id)} value={text(row.id)}>{labelOf(row)}</option>)}</select> : <input name={name} required={!optional} placeholder={`${label} ID`} className={inputClass} />}</label>
  );
  const field = (name: string, label: string, type = "text", required = true, extra: Record<string, string> = {}) => (
    <label key={name} className={labelClass}>{label}<input name={name} type={type} required={required} {...extra} className={inputClass} /></label>
  );
  const textarea = (name: string, label: string) => <label key={name} className={`${labelClass} sm:col-span-2`}>{label}<textarea name={name} required minLength={3} className={`${inputClass} min-h-20 py-2`} /></label>;
  const staffField = () => lookup("staff_id", "Staff", data.staff, canStaff);
  const studentField = () => lookup("student_id", "Student", data.students, canStudents);
  const itemField = () => lookup("item_id", "Inventory item", data.items, true);
  const bookField = () => lookup("book_id", "Book", data.books, true);
  switch (form) {
    case "department": return <>{field("code", "Department code")}{field("name", "Department name")}</>;
    case "contract": return <>{staffField()}{lookup("department_id", "Department", data.departments, true, true)}{field("designation_id", "Designation ID", "text", false)}{field("contract_type", "Contract type")}{field("start_date", "Start date", "date")}{field("end_date", "End date", "date", false)}{field("base_salary", "Base salary", "number", true, { min: "0", step: "0.01" })}</>;
    case "leave": return <>{staffField()}{field("leave_type_id", "Leave type ID")}{field("start_date", "Start date", "date")}{field("end_date", "End date", "date")}{textarea("reason", "Reason")}</>;
    case "attendance": return <>{staffField()}{field("attendance_date", "Attendance date", "date")}<label className={labelClass}>Status<select name="status" required className={inputClass}><option value="present">Present</option><option value="absent">Absent</option><option value="late">Late</option><option value="leave">Leave</option><option value="half_day">Half day</option></select></label>{field("adjustment_reason", "Adjustment reason", "text", false)}</>;
    case "payroll": return <>{lookup("academic_year_id", "Academic year", data.years, canAcademic)}<label className={labelClass}>Payroll month<input name="payroll_month" type="month" required className={inputClass} /></label>{!canAcademic ? <p className="text-[10px] text-amber-700 sm:col-span-2">Enter the academic-year ID supplied by your administrator.</p> : null}</>;
    case "vehicle": return <>{field("registration_number", "Registration number")}{field("name", "Vehicle name")}{field("capacity", "Capacity", "number", true, { min: "1", step: "1" })}</>;
    case "driver": return <>{field("full_name", "Driver name")}{field("phone", "Phone")}{field("license_number", "License number")}</>;
    case "route": return <>{field("code", "Route code")}{field("name", "Route name")}{lookup("vehicle_id", "Vehicle", data.vehicles, true, true)}{field("driver_id", "Driver ID", "text", false)}{field("capacity", "Capacity", "number", true, { min: "1", step: "1" })}</>;
    case "stop": return <>{lookup("route_id", "Route", data.routes, true)}{field("name", "Stop name")}{field("sequence", "Sequence", "number", true, { min: "1", step: "1" })}{field("pickup_time", "Pickup time", "time", false)}{field("dropoff_time", "Drop-off time", "time", false)}</>;
    case "assignment": return <>{studentField()}{lookup("route_id", "Route", data.routes, true)}{field("stop_id", "Stop ID")}</>;
    case "category": return <>{field("code", "Category code")}{field("name", "Category name")}</>;
    case "book": return <>{lookup("category_id", "Category", data.categories, true, true)}{field("title", "Title")}{field("identifier", "ISBN / identifier")}{field("author_name", "Author")}</>;
    case "copy": return <>{bookField()}{field("copy_identifier", "Copy identifier")}</>;
    case "loan": return <>{field("copy_id", "Copy ID")}<label className={labelClass}>Borrower type<select name="borrower_type" required className={inputClass}><option value="student">Student</option><option value="staff">Staff</option></select></label>{field("borrower_id", "Borrower ID")}{field("due_days", "Loan period (days)", "number", true, { min: "1", max: "365", defaultValue: "14" })}</>;
    case "reservation": return <>{bookField()}<label className={labelClass}>Borrower type<select name="borrower_type" required className={inputClass}><option value="student">Student</option><option value="staff">Staff</option></select></label>{field("borrower_id", "Borrower ID")}</>;
    case "location": return <>{field("code", "Location code")}{field("name", "Location name")}</>;
    case "item": return <>{field("code", "Item code")}{field("name", "Item name")}{field("category", "Category")}{field("unit", "Unit")}{field("minimum_stock", "Minimum stock", "number", true, { min: "0", step: "0.01", defaultValue: "0" })}</>;
    case "movement": return <>{itemField()}{field("location_id", "Location ID", "text", false)}<label className={labelClass}>Movement type<select name="movement_type" required className={inputClass}><option value="receipt">Receipt</option><option value="issue">Issue</option><option value="return">Return</option><option value="adjustment">Adjustment</option><option value="transfer">Transfer</option></select></label>{field("quantity", "Quantity", "number", true, { min: "0.01", step: "0.01" })}{field("reference", "Reference", "text", false)}{field("reason", "Reason", "text", false)}</>;
    case "asset": return <>{itemField()}{field("asset_tag", "Asset tag")}{field("location_id", "Location ID", "text", false)}{field("condition", "Condition")}{field("assigned_to", "Assigned to", "text", false)}</>;
    case "purchase": return <>{itemField()}{field("quantity", "Quantity", "number", true, { min: "0.01", step: "0.01" })}{textarea("reason", "Reason")}</>;
  }
}
