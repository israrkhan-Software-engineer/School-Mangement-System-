"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import AdmissionsWorkspace from "./admissions-workspace";
import ExaminationsWorkspace from "./examinations-workspace";
import FinanceWorkspace from "./finance-workspace";
import OperationsWorkspace from "./operations-workspace";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type ManagedModule =
  | "admissions"
  | "finance"
  | "examinations"
  | "hr"
  | "transport"
  | "library"
  | "inventory";

type Field = {
  name: string;
  label: string;
  type?: "text" | "email" | "date" | "number";
  required?: boolean;
  min?: number;
  step?: number;
  hint?: string;
};

type ModuleDefinition = {
  title: string;
  description: string;
  endpoint: string;
  create?: {
    label: string;
    endpoint: string;
    fields: Field[];
  };
};

export const moduleNavigation: {
  key: ManagedModule;
  label: string;
  icon: string;
  permission: string | string[];
}[] = [
  { key: "admissions", label: "Admissions", icon: "students", permission: ["admission.applications.manage", "admission.enquiries.manage"] },
  { key: "finance", label: "Finance", icon: "fees", permission: [
    "finance.fees.manage",
    "finance.invoices.manage",
    "finance.payments.manage",
    "finance.concessions.manage",
    "finance.refunds.manage",
    "finance.expenses.manage",
    "finance.reconciliation.manage",
    "finance.periods.manage",
    "finance.reports.view",
  ] },
  { key: "examinations", label: "Examinations", icon: "results", permission: [
    "examination.sessions.manage",
    "examination.subjects.manage",
    "examination.schedules.manage",
    "examination.marks.manage",
    "examination.results.manage",
    "examination.report_cards.manage",
  ] },
  { key: "hr", label: "Human resources", icon: "staff", permission: [
    "hr.departments.manage",
    "hr.contracts.manage",
    "hr.leave.manage",
    "hr.attendance.manage",
    "hr.payroll.manage",
  ] },
  { key: "transport", label: "Transport", icon: "transport", permission: "transport.manage" },
  { key: "library", label: "Library", icon: "library", permission: "library.manage" },
  { key: "inventory", label: "Inventory", icon: "inventory", permission: ["inventory.manage", "inventory.purchase_requests.manage"] },
];

const definitions: Record<ManagedModule, ModuleDefinition> = {
  admissions: {
    title: "Admissions",
    description: "Capture prospective students and review admission enquiries.",
    endpoint: "/api/v1/admission/enquiries",
    create: {
      label: "New enquiry",
      endpoint: "/api/v1/admission/enquiries",
      fields: [
        { name: "applicant_name", label: "Applicant name", required: true },
        { name: "guardian_name", label: "Parent / guardian name", required: true },
        { name: "guardian_email", label: "Guardian email", type: "email" },
        { name: "guardian_phone", label: "Guardian phone", required: true },
        { name: "notes", label: "Notes" },
      ],
    },
  },
  finance: {
    title: "Finance",
    description: "Set up fee heads used by fee plans and invoices.",
    endpoint: "/api/v1/finance/fee-heads",
    create: {
      label: "Add fee head",
      endpoint: "/api/v1/finance/fee-heads",
      fields: [
        { name: "code", label: "Fee code", required: true },
        { name: "name", label: "Fee name", required: true },
        { name: "category", label: "Category", required: true },
      ],
    },
  },
  examinations: {
    title: "Examinations",
    description: "Create examination sessions for an academic year.",
    endpoint: "/api/v1/examination/sessions",
    create: {
      label: "Create exam session",
      endpoint: "/api/v1/examination/sessions",
      fields: [
        { name: "academic_year_id", label: "Academic year ID", required: true, hint: "Select an academic year ID from Academics." },
        { name: "term_id", label: "Term ID" },
        { name: "name", label: "Session name", required: true },
        { name: "exam_type", label: "Exam type", required: true },
        { name: "start_date", label: "Start date", type: "date", required: true },
        { name: "end_date", label: "End date", type: "date", required: true },
      ],
    },
  },
  hr: {
    title: "Human resources",
    description: "Manage staff departments and reporting structure.",
    endpoint: "/api/v1/hr/departments",
    create: {
      label: "Add department",
      endpoint: "/api/v1/hr/departments",
      fields: [
        { name: "code", label: "Department code", required: true },
        { name: "name", label: "Department name", required: true },
      ],
    },
  },
  transport: {
    title: "Transport",
    description: "Create routes and assign vehicle capacity.",
    endpoint: "/api/v1/support/transport/routes",
    create: {
      label: "Add route",
      endpoint: "/api/v1/support/transport/routes",
      fields: [
        { name: "code", label: "Route code", required: true },
        { name: "name", label: "Route name", required: true },
        { name: "capacity", label: "Capacity", type: "number", min: 1, step: 1, required: true },
        { name: "vehicle_id", label: "Vehicle ID" },
        { name: "driver_id", label: "Driver ID" },
      ],
    },
  },
  library: {
    title: "Library",
    description: "Build the catalogue of books available to your school.",
    endpoint: "/api/v1/support/library/books",
    create: {
      label: "Add book",
      endpoint: "/api/v1/support/library/books",
      fields: [
        { name: "title", label: "Book title", required: true },
        { name: "identifier", label: "ISBN / catalogue ID", required: true },
        { name: "author_name", label: "Author", required: true },
        { name: "category_id", label: "Category ID", hint: "Optional. Add a category before assigning it." },
      ],
    },
  },
  inventory: {
    title: "Inventory",
    description: "Review stock and register items tracked by the school.",
    endpoint: "/api/v1/support/inventory/items",
    create: {
      label: "Add inventory item",
      endpoint: "/api/v1/support/inventory/items",
      fields: [
        { name: "code", label: "Item code", required: true },
        { name: "name", label: "Item name", required: true },
        { name: "category", label: "Category", required: true },
        { name: "unit", label: "Unit", required: true },
        { name: "minimum_stock", label: "Minimum stock", type: "number", min: 0, step: 0.01 },
      ],
    },
  },
};

export function isManagedModule(value: string): value is ManagedModule {
  return value in definitions;
}

function messageFromBody(body: unknown): string {
  if (typeof body === "string") return body;
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return "The request could not be completed.";
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export default function ModuleWorkspace({
  module,
  refreshKey,
  onRefresh,
  permissions,
}: {
  module: ManagedModule;
  refreshKey: number;
  onRefresh: () => void;
  permissions: string[];
}) {
  if (module === "admissions") {
    return <AdmissionsWorkspace permissions={permissions} onRefresh={onRefresh} />;
  }
  if (module === "examinations") {
    return <ExaminationsWorkspace permissions={permissions} refreshKey={refreshKey} onRefresh={onRefresh} />;
  }
  if (module === "finance") {
    return <FinanceWorkspace permissions={permissions} refreshKey={refreshKey} onRefresh={onRefresh} />;
  }
  if (module === "hr" || module === "transport" || module === "library" || module === "inventory") {
    return <OperationsWorkspace key={module} module={module} permissions={permissions} refreshKey={refreshKey} onRefresh={onRefresh} />;
  }
  return <GenericModuleWorkspace module={module} refreshKey={refreshKey} onRefresh={onRefresh} />;
}

function GenericModuleWorkspace({
  module,
  refreshKey,
  onRefresh,
}: {
  module: ManagedModule;
  refreshKey: number;
  onRefresh: () => void;
}) {
  const router = useRouter();
  const definition = definitions[module];
  const [records, setRecords] = useState<Record<string, unknown>[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [query, setQuery] = useState("");
  const [formOpen, setFormOpen] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    let cancelled = false;

    async function loadRecords() {
      const token = sessionStorage.getItem("sms_token");
      if (!token) {
        router.replace("/login");
        return;
      }

      setLoading(true);
      setError("");
      try {
        const response = await fetch(`${apiUrl}${definition.endpoint}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        if (response.status === 401) {
          sessionStorage.removeItem("sms_token");
          router.replace("/login");
          throw new Error("Your session has expired. Please sign in again.");
        }
        const body: unknown = await response.json().catch(() => null);
        if (!response.ok) throw new Error(messageFromBody(body));
        if (!Array.isArray(body)) throw new Error("The server returned an unexpected records format.");
        if (!cancelled) setRecords(body as Record<string, unknown>[]);
      } catch (caught) {
        if (!cancelled) {
          setRecords([]);
          setError(caught instanceof Error ? caught.message : "Could not load this section.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadRecords();
    return () => {
      cancelled = true;
    };
  }, [definition.endpoint, refreshKey, router]);

  const visibleRecords = useMemo(() => {
    const search = query.trim().toLowerCase();
    if (!search) return records;
    return records.filter((record) =>
      Object.values(record).some((value) => displayValue(value).toLowerCase().includes(search)),
    );
  }, [query, records]);

  const columns = useMemo(() => {
    const keys = Array.from(new Set(visibleRecords.flatMap((record) => Object.keys(record))));
    return keys.filter((key) => key !== "tenant_id").slice(0, 6);
  }, [visibleRecords]);

  async function submitCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!definition.create) return;
    const form = event.currentTarget;

    const token = sessionStorage.getItem("sms_token");
    if (!token) {
      router.replace("/login");
      return;
    }

    const formData = new FormData(form);
    const payload: Record<string, string | number> = {};
    for (const field of definition.create.fields) {
      const value = String(formData.get(field.name) || "").trim();
      if (!value) continue;
      payload[field.name] = field.type === "number" ? Number(value) : value;
    }

    setSaving(true);
    setError("");
    try {
      const response = await fetch(`${apiUrl}${definition.create.endpoint}`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`,
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });
      const body: unknown = await response.json().catch(() => null);
      if (response.status === 401) {
        sessionStorage.removeItem("sms_token");
        router.replace("/login");
      }
      if (!response.ok) throw new Error(messageFromBody(body));
      setFormOpen(false);
      form.reset();
      onRefresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not save this record.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <section>
        <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700">
              <span>School portal</span><span className="text-slate-300">/</span><span>{definition.title}</span>
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-950">{definition.title}</h1>
            <p className="mt-1.5 text-sm text-slate-500">{definition.description}</p>
          </div>
          <div className="flex flex-col gap-2 sm:flex-row">
            {definition.create ? (
              <button
                onClick={() => setFormOpen(true)}
                className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700"
              >
                {definition.create.label}
              </button>
            ) : null}
            <button
              onClick={onRefresh}
              disabled={loading}
              className="h-10 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50"
            >
              Refresh
            </button>
            <input
              aria-label={`Search ${definition.title.toLowerCase()}`}
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search records"
              className="h-10 rounded-xl border border-slate-200 bg-white px-3 text-sm outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-100 sm:w-52"
            />
          </div>
        </div>

        {error ? (
          <div role="alert" className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        ) : null}

        <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <p className="text-sm font-bold text-slate-900">{definition.title} records</p>
            <p className="mt-0.5 text-xs text-slate-400">
              {loading ? "Loading records…" : `${visibleRecords.length} record${visibleRecords.length === 1 ? "" : "s"}`}
            </p>
          </div>
          {loading ? (
            <div className="space-y-3 p-5">
              {[1, 2, 3].map((item) => <div key={item} className="h-12 animate-pulse rounded-lg bg-slate-50" />)}
            </div>
          ) : visibleRecords.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <h2 className="text-sm font-bold text-slate-800">{query ? "No matching records" : "No records yet"}</h2>
              <p className="mt-1 text-xs text-slate-500">
                {query ? "Try a different search term." : `Create the first ${definition.title.toLowerCase()} record to get started.`}
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[560px] text-left">
                <thead>
                  <tr className="bg-slate-50/80">
                    {columns.map((column) => (
                      <th key={column} className="px-5 py-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">
                        {column.replace(/_/g, " ")}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {visibleRecords.map((record, index) => (
                    <tr key={String(record.id || index)} className="hover:bg-slate-50/70">
                      {columns.map((column) => (
                        <td key={column} className="max-w-[360px] truncate px-5 py-3.5 text-xs text-slate-700">
                          {displayValue(record[column])}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>

      {formOpen && definition.create ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <form onSubmit={submitCreate} className="w-full max-w-2xl rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">{definition.create.label}</h2>
                <p className="mt-1 text-xs text-slate-500">The server will validate this record before saving it.</p>
              </div>
              <button type="button" aria-label="Close dialog" onClick={() => setFormOpen(false)} className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100">×</button>
            </div>
            <div className="mt-5 grid gap-4 sm:grid-cols-2">
              {definition.create.fields.map((field) => (
                <label key={field.name} className="grid gap-1.5 text-xs font-semibold text-slate-700">
                  <span>{field.label}</span>
                  <input
                    name={field.name}
                    type={field.type || "text"}
                    required={field.required}
                    min={field.min}
                    step={field.step}
                    className="h-10 rounded-lg border border-slate-200 px-3 text-sm font-normal outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-50"
                  />
                  {field.hint ? <span className="font-normal text-slate-400">{field.hint}</span> : null}
                </label>
              ))}
            </div>
            {error ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{error}</p> : null}
            <div className="mt-6 flex justify-end gap-2">
              <button type="button" onClick={() => setFormOpen(false)} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button>
              <button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">
                {saving ? "Saving…" : "Save record"}
              </button>
            </div>
          </form>
        </div>
      ) : null}
    </>
  );
}
