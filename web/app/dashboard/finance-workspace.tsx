"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const fieldClass =
  "h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-50";
const labelClass = "grid gap-1.5 text-xs font-semibold text-slate-700";

type Row = Record<string, unknown>;
type FinanceTab = "plans" | "invoices" | "payments" | "adjustments" | "expenses" | "reports";
type FinanceForm =
  | "fee-head"
  | "fee-plan"
  | "plan-item"
  | "assignment"
  | "invoice"
  | "payment"
  | "concession"
  | "refund"
  | "expense"
  | "reconciliation"
  | "close-period"
  | null;
type FinanceData = {
  feeHeads: Row[];
  plans: Row[];
  assignments: Row[];
  invoices: Row[];
  payments: Row[];
  concessions: Row[];
  refunds: Row[];
  expenses: Row[];
  reconciliations: Row[];
  periods: Row[];
  years: Row[];
  classes: Row[];
  students: Row[];
};

const emptyData: FinanceData = {
  feeHeads: [],
  plans: [],
  assignments: [],
  invoices: [],
  payments: [],
  concessions: [],
  refunds: [],
  expenses: [],
  reconciliations: [],
  periods: [],
  years: [],
  classes: [],
  students: [],
};

function text(value: unknown): string {
  return value === null || value === undefined ? "" : String(value);
}

function messageOf(body: unknown): string {
  if (typeof body === "string") return body;
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return "The request could not be completed.";
}

function labelOf(row: Row): string {
  const name = text(row.name) || [row.first_name, row.last_name].map(text).filter(Boolean).join(" ");
  return [name || "Record", text(row.code) || text(row.admission_number)].filter(Boolean).join(" · ");
}

function money(value: unknown): string {
  const amount = Number(value);
  return Number.isFinite(amount) ? amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : "—";
}

function FinanceStatus({ value }: { value: unknown }) {
  const status = text(value).toLowerCase();
  const tone = ["approved", "paid", "completed", "matched"].includes(status)
    ? "bg-emerald-50 text-emerald-700"
    : ["rejected", "cancelled", "reversed"].includes(status)
      ? "bg-red-50 text-red-700"
      : ["pending", "draft", "partial", "open"].includes(status)
        ? "bg-amber-50 text-amber-700"
        : "bg-slate-100 text-slate-600";
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold ${tone}`}>{status.replace(/_/g, " ") || "—"}</span>;
}

export default function FinanceWorkspace({
  permissions,
  refreshKey,
  onRefresh,
}: {
  permissions: string[];
  refreshKey: number;
  onRefresh: () => void;
}) {
  const router = useRouter();
  const canFees = permissions.includes("finance.fees.manage");
  const canInvoices = permissions.includes("finance.invoices.manage");
  const canPayments = permissions.includes("finance.payments.manage");
  const canConcessions = permissions.includes("finance.concessions.manage");
  const canRefunds = permissions.includes("finance.refunds.manage");
  const canExpenses = permissions.includes("finance.expenses.manage");
  const canReconcile = permissions.includes("finance.reconciliation.manage");
  const canPeriods = permissions.includes("finance.periods.manage");
  const canApprove = permissions.includes("finance.approvals.manage");
  const canReports = permissions.includes("finance.reports.view");
  const canAcademic = permissions.includes("school.academic.manage");
  const canStudents = permissions.includes("school.students.manage");

  const [tab, setTab] = useState<FinanceTab>(
    canFees ? "plans" : canInvoices ? "invoices" : canPayments ? "payments" : canConcessions || canRefunds ? "adjustments" : canExpenses ? "expenses" : "reports",
  );
  const [data, setData] = useState<FinanceData>(emptyData);
  const [summary, setSummary] = useState<Row | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [activeForm, setActiveForm] = useState<FinanceForm>(null);
  const [formError, setFormError] = useState("");
  const [activePlanId, setActivePlanId] = useState("");
  const [planItems, setPlanItems] = useState<Row[]>([]);

  const request = useCallback(
    async (path: string, init?: RequestInit): Promise<unknown> => {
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
      if (!response.ok) throw new Error(messageOf(body));
      return body;
    },
    [router],
  );

  useEffect(() => {
    let cancelled = false;
    const endpoints: { key: keyof FinanceData; path: string; allowed: boolean }[] = [
      { key: "feeHeads", path: "/api/v1/finance/fee-heads", allowed: canFees },
      { key: "plans", path: "/api/v1/finance/fee-plans", allowed: canFees },
      { key: "assignments", path: "/api/v1/finance/student-assignment", allowed: canFees },
      { key: "invoices", path: "/api/v1/finance/invoices", allowed: canInvoices },
      { key: "payments", path: "/api/v1/finance/payments", allowed: canPayments },
      { key: "concessions", path: "/api/v1/finance/concessions", allowed: canConcessions },
      { key: "refunds", path: "/api/v1/finance/refunds", allowed: canRefunds },
      { key: "expenses", path: "/api/v1/finance/expenses", allowed: canExpenses },
      { key: "reconciliations", path: "/api/v1/finance/reconciliation", allowed: canReconcile },
      { key: "periods", path: "/api/v1/finance/periods", allowed: canPeriods },
      { key: "years", path: "/api/v1/school/academic-years", allowed: canAcademic },
      { key: "classes", path: "/api/v1/school/classes", allowed: canAcademic },
      { key: "students", path: "/api/v1/school/students", allowed: canStudents },
    ];

    async function load() {
      setLoading(true);
      setErrors([]);
      await Promise.all(endpoints.filter((endpoint) => endpoint.allowed).map(async ({ key, path }) => {
        try {
          const result = await request(path);
          if (!Array.isArray(result)) throw new Error("The server returned an unexpected records format.");
          if (!cancelled) setData((current) => ({ ...current, [key]: result as Row[] }));
        } catch (caught) {
          if (!cancelled) setErrors((current) => [...current, `${key}: ${caught instanceof Error ? caught.message : "Could not load."}`]);
        }
      }));
      if (canReports) {
        try {
          const result = await request("/api/v1/finance/reports/summary");
          if (!cancelled && result && typeof result === "object") setSummary(result as Row);
        } catch (caught) {
          if (!cancelled) setErrors((current) => [...current, `report: ${caught instanceof Error ? caught.message : "Could not load."}`]);
        }
      }
      if (!cancelled) setLoading(false);
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [
    canAcademic,
    canConcessions,
    canExpenses,
    canFees,
    canInvoices,
    canPayments,
    canPeriods,
    canReconcile,
    canRefunds,
    canReports,
    canStudents,
    refreshKey,
    request,
  ]);

  useEffect(() => {
    let cancelled = false;
    async function loadItems() {
      if (!activePlanId || !canFees) {
        setPlanItems([]);
        return;
      }
      try {
        const rows = await request(`/api/v1/finance/fee-plans/${activePlanId}/items`);
        if (!cancelled && Array.isArray(rows)) setPlanItems(rows as Row[]);
      } catch (caught) {
        if (!cancelled) setErrors((current) => [...current, `plan items: ${caught instanceof Error ? caught.message : "Could not load."}`]);
      }
    }
    void loadItems();
    return () => {
      cancelled = true;
    };
  }, [activePlanId, canFees, request, refreshKey]);

  const tabs: { key: FinanceTab; label: string; allowed: boolean }[] = [
    { key: "plans", label: "Fee plans", allowed: canFees },
    { key: "invoices", label: "Invoices", allowed: canInvoices },
    { key: "payments", label: "Payments", allowed: canPayments },
    { key: "adjustments", label: "Concessions & refunds", allowed: canConcessions || canRefunds },
    { key: "expenses", label: "Expenses", allowed: canExpenses },
    { key: "reports", label: "Reports & close", allowed: canReports || canReconcile || canPeriods },
  ];

  function openForm(form: FinanceForm) {
    setFormError("");
    setActiveForm(form);
  }

  function selected(collection: Row[], id: unknown): Row | undefined {
    return collection.find((row) => text(row.id) === text(id));
  }

  async function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeForm) return;
    const values = new FormData(event.currentTarget);
    const field = (name: string) => text(values.get(name)).trim();
    let path = "";
    let payload: Row = {};

    switch (activeForm) {
      case "fee-head":
        path = "/api/v1/finance/fee-heads";
        payload = { code: field("code"), name: field("name"), category: field("category") };
        break;
      case "fee-plan":
        path = "/api/v1/finance/fee-plans";
        payload = {
          academic_year_id: field("academic_year_id"),
          class_id: field("class_id") || null,
          name: field("name"),
          billing_frequency: field("billing_frequency"),
          effective_from: field("effective_from"),
          effective_to: field("effective_to") || null,
          grace_period_days: Number(field("grace_period_days") || 0),
          late_fee_amount: Number(field("late_fee_amount") || 0),
        };
        break;
      case "plan-item":
        path = `/api/v1/finance/fee-plans/${field("fee_plan_id")}/items`;
        payload = {
          fee_head_id: field("fee_head_id"),
          amount: Number(field("amount")),
          due_offset_days: Number(field("due_offset_days") || 0),
        };
        break;
      case "assignment":
        path = "/api/v1/finance/student-assignment";
        payload = {
          student_id: field("student_id"),
          fee_plan_id: field("fee_plan_id"),
          academic_year_id: field("academic_year_id"),
          effective_from: field("effective_from"),
          effective_to: field("effective_to") || null,
        };
        break;
      case "invoice":
        path = "/api/v1/finance/invoices";
        payload = {
          student_id: field("student_id"),
          academic_year_id: field("academic_year_id"),
          fee_assignment_id: field("fee_assignment_id"),
          invoice_date: field("invoice_date"),
          due_date: field("due_date") || null,
          currency: field("currency").toUpperCase(),
        };
        break;
      case "payment":
        path = "/api/v1/finance/payments";
        payload = {
          invoice_id: field("invoice_id"),
          amount: Number(field("amount")),
          method: field("method"),
          reference: field("reference") || null,
          paid_at: new Date(field("paid_at")).toISOString(),
        };
        break;
      case "concession":
        path = "/api/v1/finance/concessions";
        payload = {
          student_id: field("student_id"),
          invoice_id: field("invoice_id") || null,
          amount: Number(field("amount")),
          reason: field("reason"),
        };
        break;
      case "refund":
        path = "/api/v1/finance/refunds";
        payload = { payment_id: field("payment_id"), amount: Number(field("amount")), reason: field("reason") };
        break;
      case "expense":
        path = "/api/v1/finance/expenses";
        payload = {
          category: field("category"),
          amount: Number(field("amount")),
          expense_date: field("expense_date"),
          description: field("description"),
          document_key: field("document_key") || null,
        };
        break;
      case "reconciliation":
        path = "/api/v1/finance/reconciliation";
        payload = { payment_id: field("payment_id"), external_reference: field("external_reference") };
        break;
      case "close-period":
        path = "/api/v1/finance/periods/close";
        payload = {
          academic_year_id: field("academic_year_id"),
          period_start: field("period_start"),
          period_end: field("period_end"),
          reason: field("reason"),
        };
        break;
    }

    setSaving(true);
    setFormError("");
    try {
      await request(path, { method: "POST", body: JSON.stringify(payload) });
      setActiveForm(null);
      onRefresh();
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "The record could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  async function runAction(path: string, payload: Row = {}) {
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

  const forms: Record<Exclude<FinanceForm, null>, string> = {
    "fee-head": "Add fee head",
    "fee-plan": "Create fee plan",
    "plan-item": "Add plan charge",
    assignment: "Assign plan to student",
    invoice: "Generate invoice",
    payment: "Record payment",
    concession: "Request concession",
    refund: "Request refund",
    expense: "Record expense",
    reconciliation: "Reconcile payment",
    "close-period": "Close financial period",
  };

  return (
    <section>
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div><div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700"><span>School portal</span><span className="text-slate-300">/</span><span>Finance</span></div><h1 className="text-2xl font-bold tracking-tight text-slate-950">Finance</h1><p className="mt-1.5 text-sm text-slate-500">Manage fee plans, invoices, collections, adjustments, expenses and financial controls.</p></div>
        <button onClick={onRefresh} disabled={loading} className="h-10 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50">Refresh finance</button>
      </div>

      {errors.length ? <div role="alert" className="mb-4 space-y-1 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">{errors.map((error) => <p key={error}>{error}</p>)}</div> : null}

      {canReports && summary ? (
        <div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ["Net collections", summary.net_collection],
            ["Outstanding", summary.outstanding_total],
            ["Invoices issued", summary.invoice_total],
            ["Approved expenses", summary.expense_total],
          ].map(([label, amount]) => <article key={String(label)} className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm"><p className="text-xs font-medium text-slate-500">{String(label)}</p><p className="mt-2 text-xl font-bold text-slate-900">{loading ? "—" : money(amount)}</p><p className="mt-1 text-[9px] text-slate-400">All dates · server-calculated</p></article>)}
        </div>
      ) : null}

      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
          <div className="flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">
            {tabs.filter((item) => item.allowed).map((item) => <button key={item.key} onClick={() => setTab(item.key)} className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === item.key ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"}`}>{item.label}</button>)}
          </div>
          <label><span className="sr-only">Search finance records</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search records" className={`${fieldClass} sm:w-56`} /></label>
        </div>

        <div className="flex flex-wrap gap-2 border-b border-slate-100 px-4 py-3">
          {tab === "plans" && canFees ? <><ActionButton onClick={() => openForm("fee-head")}>Add fee head</ActionButton><ActionButton onClick={() => openForm("fee-plan")}>Create plan</ActionButton><ActionButton onClick={() => openForm("plan-item")}>Add plan charge</ActionButton><ActionButton onClick={() => openForm("assignment")}>Assign to student</ActionButton></> : null}
          {tab === "invoices" && canInvoices ? <ActionButton onClick={() => openForm("invoice")}>Generate invoice</ActionButton> : null}
          {tab === "payments" && canPayments ? <ActionButton onClick={() => openForm("payment")}>Record payment</ActionButton> : null}
          {tab === "adjustments" ? <>{canConcessions ? <ActionButton onClick={() => openForm("concession")}>Request concession</ActionButton> : null}{canRefunds ? <ActionButton onClick={() => openForm("refund")}>Request refund</ActionButton> : null}</> : null}
          {tab === "expenses" && canExpenses ? <ActionButton onClick={() => openForm("expense")}>Record expense</ActionButton> : null}
          {tab === "reports" ? <>{canReconcile ? <ActionButton onClick={() => openForm("reconciliation")}>Reconcile payment</ActionButton> : null}{canPeriods ? <ActionButton onClick={() => openForm("close-period")}>Close period</ActionButton> : null}</> : null}
        </div>

        {loading ? <div className="space-y-3 p-5">{[1, 2, 3].map((item) => <div key={item} className="h-12 animate-pulse rounded-xl bg-slate-50" />)}</div> : (
          <div className="overflow-x-auto">
            {tab === "plans" ? (
              data.plans.length ? <table className="w-full min-w-[720px] text-left"><thead><TableHeader labels={["Fee plan", "Frequency", "Effective", "Status", "Actions"]} /></thead><tbody className="divide-y divide-slate-100">
                {data.plans.filter((row) => !search || Object.values(row).some((value) => text(value).toLowerCase().includes(search.toLowerCase()))).map((plan) => <tr key={text(plan.id)} className="hover:bg-slate-50"><td className="px-5 py-3.5"><p className="text-xs font-semibold text-slate-800">{text(plan.name)}</p><p className="mt-1 text-[10px] text-slate-400">{text(plan.id)}</p></td><td className="px-5 py-3.5 text-xs text-slate-600">{text(plan.billing_frequency).replace(/_/g, " ")}</td><td className="px-5 py-3.5 text-xs text-slate-600">{text(plan.effective_from)} – {text(plan.effective_to) || "ongoing"}</td><td className="px-5 py-3.5"><FinanceStatus value={plan.status} /></td><td className="px-5 py-3.5"><div className="flex flex-wrap gap-2"><button onClick={() => { setActivePlanId(text(plan.id)); }} className="text-[10px] font-semibold text-blue-700 hover:underline">View charges</button>{canApprove && plan.status === "draft" ? <button disabled={saving} onClick={() => void runAction(`/api/v1/finance/fee-plans/${text(plan.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700 hover:underline">Approve</button> : null}{canApprove && plan.status === "draft" ? <button disabled={saving} onClick={() => void runAction(`/api/v1/finance/fee-plans/${text(plan.id)}/reject`)} className="text-[10px] font-semibold text-red-600 hover:underline">Reject</button> : null}</div></td></tr>)}
              </tbody></table> : <EmptyState text="Create a fee head and plan to configure student billing." />
            ) : null}
            {tab === "invoices" ? (
              data.invoices.length ? <table className="w-full min-w-[720px] text-left"><thead><TableHeader labels={["Invoice", "Student", "Date / due", "Outstanding", "Status", ""]} /></thead><tbody className="divide-y divide-slate-100">
                {data.invoices.filter((row) => !search || Object.values(row).some((value) => text(value).toLowerCase().includes(search.toLowerCase()))).map((invoice) => <tr key={text(invoice.id)} className="hover:bg-slate-50"><td className="px-5 py-3.5 text-xs font-semibold text-slate-800">{text(invoice.invoice_number)}</td><td className="px-5 py-3.5 text-xs text-slate-600">{studentName(data.students, invoice.student_id)}</td><td className="px-5 py-3.5 text-[10px] text-slate-600">{text(invoice.invoice_date)} · Due {text(invoice.due_date) || "—"}</td><td className="px-5 py-3.5 text-xs font-semibold text-slate-700">{text(invoice.currency)} {money(invoice.outstanding_amount)}</td><td className="px-5 py-3.5"><FinanceStatus value={invoice.status} /></td><td className="px-5 py-3.5">{canInvoices && invoice.status !== "paid" && invoice.status !== "cancelled" ? <button disabled={saving} onClick={() => void runAction(`/api/v1/finance/invoices/${text(invoice.id)}/apply-late-fee`)} className="text-[10px] font-semibold text-amber-700 hover:underline">Apply late fee</button> : null}</td></tr>)}
              </tbody></table> : <EmptyState text="No invoices are available." />
            ) : null}
            {tab === "payments" ? (
              data.payments.length ? <table className="w-full min-w-[720px] text-left"><thead><TableHeader labels={["Payment", "Invoice", "Paid at", "Amount", "Method", "Status"]} /></thead><tbody className="divide-y divide-slate-100">
                {data.payments.filter((row) => !search || Object.values(row).some((value) => text(value).toLowerCase().includes(search.toLowerCase()))).map((payment) => <tr key={text(payment.id)} className="hover:bg-slate-50"><td className="px-5 py-3.5 text-[10px] text-slate-500">{text(payment.id)}</td><td className="px-5 py-3.5 text-[10px] text-slate-600">{invoiceNumber(data.invoices, payment.invoice_id)}</td><td className="px-5 py-3.5 text-[10px] text-slate-600">{text(payment.paid_at)}</td><td className="px-5 py-3.5 text-xs font-semibold text-slate-700">{money(payment.amount)}</td><td className="px-5 py-3.5 text-xs text-slate-600">{text(payment.method).replace(/_/g, " ")}</td><td className="px-5 py-3.5"><FinanceStatus value={payment.status} /></td></tr>)}
              </tbody></table> : <EmptyState text="No payments have been recorded." />
            ) : null}
            {tab === "adjustments" ? (
              <div className="grid gap-5 p-4 lg:grid-cols-2">
                {canConcessions ? <RecordList title="Concessions" rows={data.concessions} search={search} label={(row) => `${text(row.reason)} · ${money(row.amount)}`} status={(row) => row.status} actions={(row) => canApprove && row.status === "pending" ? <><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/concessions/${text(row.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/concessions/${text(row.id)}/reject`)} className="text-[10px] font-semibold text-red-600">Reject</button></> : null} /> : null}
                {canRefunds ? <RecordList title="Refunds" rows={data.refunds} search={search} label={(row) => `${text(row.reason)} · ${money(row.amount)}`} status={(row) => row.status} actions={(row) => canApprove && row.status === "pending" ? <><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/refunds/${text(row.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/refunds/${text(row.id)}/reject`)} className="text-[10px] font-semibold text-red-600">Reject</button></> : null} /> : null}
              </div>
            ) : null}
            {tab === "expenses" ? (
              data.expenses.length ? <table className="w-full min-w-[700px] text-left"><thead><TableHeader labels={["Expense", "Category", "Date", "Amount", "Status", "Actions"]} /></thead><tbody className="divide-y divide-slate-100">
                {data.expenses.filter((row) => !search || Object.values(row).some((value) => text(value).toLowerCase().includes(search.toLowerCase()))).map((expense) => <tr key={text(expense.id)} className="hover:bg-slate-50"><td className="max-w-[280px] px-5 py-3.5"><p className="truncate text-xs font-semibold text-slate-800">{text(expense.description)}</p><p className="mt-1 text-[10px] text-slate-400">{text(expense.id)}</p></td><td className="px-5 py-3.5 text-xs text-slate-600">{text(expense.category)}</td><td className="px-5 py-3.5 text-xs text-slate-600">{text(expense.expense_date)}</td><td className="px-5 py-3.5 text-xs font-semibold text-slate-700">{money(expense.amount)}</td><td className="px-5 py-3.5"><FinanceStatus value={expense.status} /></td><td className="px-5 py-3.5">{canApprove && expense.status === "pending" ? <div className="flex gap-2"><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/expenses/${text(expense.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700">Approve</button><button disabled={saving} onClick={() => void runAction(`/api/v1/finance/expenses/${text(expense.id)}/reject`)} className="text-[10px] font-semibold text-red-600">Reject</button></div> : null}</td></tr>)}
              </tbody></table> : <EmptyState text="No expenses have been submitted." />
            ) : null}
            {tab === "reports" ? (
              <div className="grid gap-4 p-5 md:grid-cols-2">
                {canReports ? <article className="rounded-xl border border-slate-100 p-4"><h2 className="text-sm font-bold text-slate-800">Collection summary</h2><dl className="mt-3 grid grid-cols-2 gap-3 text-xs">{Object.entries(summary || {}).map(([key, amount]) => <div key={key}><dt className="text-[10px] capitalize text-slate-400">{key.replace(/_/g, " ")}</dt><dd className="mt-1 font-semibold text-slate-700">{key.endsWith("count") ? text(amount) : money(amount)}</dd></div>)}</dl></article> : null}
                {canReconcile ? <RecordList title="Reconciliations" rows={data.reconciliations} search={search} label={(row) => `${text(row.external_reference)} · Payment ${text(row.payment_id)}`} status={() => "matched"} actions={() => null} /> : null}
                {canPeriods ? <RecordList title="Closed periods" rows={data.periods} search={search} label={(row) => `${text(row.period_start)} – ${text(row.period_end)}`} status={(row) => row.status} actions={() => null} /> : null}
              </div>
            ) : null}
          </div>
        )}

        {tab === "plans" && activePlanId ? <div className="border-t border-slate-100 p-4"><div className="mb-3 flex items-center justify-between"><h2 className="text-xs font-bold text-slate-800">Plan charges</h2><button onClick={() => setActivePlanId("")} className="text-[10px] font-semibold text-slate-500">Close</button></div>{planItems.length ? <div className="flex flex-wrap gap-2">{planItems.map((item) => <span key={text(item.id)} className="rounded-lg bg-slate-50 px-3 py-2 text-[10px] text-slate-700">{text(selected(data.feeHeads, item.fee_head_id)?.name) || text(item.fee_head_id)} · {money(item.amount)} · due +{text(item.due_offset_days)} days</span>)}</div> : <p className="text-[10px] text-slate-500">No charges added to this plan yet.</p>}</div> : null}
      </div>

      {activeForm ? <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm"><form onSubmit={submitForm} className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-7"><div className="mb-5 flex items-start justify-between gap-4"><div><h2 className="text-lg font-bold text-slate-900">{forms[activeForm]}</h2><p className="mt-1 text-xs text-slate-500">The server checks account ownership, balances, and approval rules.</p></div><button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} aria-label="Close dialog" className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100">×</button></div>
        <div className="grid gap-4 sm:grid-cols-2">
          {activeForm === "fee-head" ? <><label className={labelClass}>Code<input name="code" maxLength={50} required className={fieldClass} /></label><label className={labelClass}>Name<input name="name" maxLength={200} required className={fieldClass} /></label><label className={labelClass}>Category<input name="category" maxLength={100} required className={fieldClass} /></label></> : null}
          {activeForm === "fee-plan" ? <>{lookupField("academic_year_id", "Academic year", data.years, canAcademic)}<label className={labelClass}>Class (optional){canAcademic && data.classes.length ? <select name="class_id" className={fieldClass}><option value="">All classes</option>{data.classes.map((row) => <option key={text(row.id)} value={text(row.id)}>{labelOf(row)}</option>)}</select> : <input name="class_id" placeholder="Optional class ID" className={fieldClass} />}</label><label className={labelClass}>Plan name<input name="name" maxLength={200} required className={fieldClass} /></label><label className={labelClass}>Billing frequency<select name="billing_frequency" required className={fieldClass}><option value="one_time">One time</option><option value="monthly">Monthly</option><option value="term">Per term</option><option value="annual">Annual</option></select></label><label className={labelClass}>Effective from<input name="effective_from" type="date" required className={fieldClass} /></label><label className={labelClass}>Effective to (optional)<input name="effective_to" type="date" className={fieldClass} /></label><label className={labelClass}>Grace period (days)<input name="grace_period_days" type="number" min="0" max="365" defaultValue="0" className={fieldClass} /></label><label className={labelClass}>Late fee amount<input name="late_fee_amount" type="number" min="0" step="0.01" defaultValue="0" className={fieldClass} /></label></> : null}
          {activeForm === "plan-item" ? <>{lookupField("fee_plan_id", "Fee plan", data.plans, true)}{lookupField("fee_head_id", "Fee head", data.feeHeads, true)}<label className={labelClass}>Amount<input name="amount" type="number" min="0.01" step="0.01" required className={fieldClass} /></label><label className={labelClass}>Due offset (days)<input name="due_offset_days" type="number" min="0" defaultValue="0" className={fieldClass} /></label></> : null}
          {activeForm === "assignment" ? <>{lookupField("student_id", "Student", data.students, canStudents)}{lookupField("fee_plan_id", "Fee plan", data.plans, true)}{lookupField("academic_year_id", "Academic year", data.years, canAcademic)}<label className={labelClass}>Effective from<input name="effective_from" type="date" required className={fieldClass} /></label><label className={labelClass}>Effective to (optional)<input name="effective_to" type="date" className={fieldClass} /></label></> : null}
          {activeForm === "invoice" ? <>{lookupField("student_id", "Student", data.students, canStudents)}{optionField("fee_assignment_id", "Fee assignment", data.assignments, (row) => `${studentName(data.students, row.student_id)} · ${text(selected(data.plans, row.fee_plan_id)?.name) || text(row.fee_plan_id)}`, true)}{lookupField("academic_year_id", "Academic year", data.years, canAcademic)}<label className={labelClass}>Invoice date<input name="invoice_date" type="date" required className={fieldClass} /></label><label className={labelClass}>Due date (optional)<input name="due_date" type="date" className={fieldClass} /></label><label className={labelClass}>Currency code<input name="currency" minLength={3} maxLength={3} required placeholder="Enter the school currency code" className={fieldClass} /></label></> : null}
          {activeForm === "payment" ? <>{optionField("invoice_id", "Invoice", data.invoices, (row) => `${text(row.invoice_number)} · outstanding ${money(row.outstanding_amount)}`, true)}<label className={labelClass}>Amount<input name="amount" type="number" min="0.01" step="0.01" required className={fieldClass} /></label><label className={labelClass}>Method<select name="method" required className={fieldClass}><option value="cash">Cash</option><option value="bank_transfer">Bank transfer</option><option value="online">Online</option></select></label><label className={labelClass}>Reference (optional)<input name="reference" maxLength={200} className={fieldClass} /></label><label className={labelClass}>Paid at<input name="paid_at" type="datetime-local" required className={fieldClass} /></label></> : null}
          {activeForm === "concession" ? <>{lookupField("student_id", "Student", data.students, canStudents)}{optionField("invoice_id", "Invoice (optional)", data.invoices, (row) => `${text(row.invoice_number)} · ${money(row.outstanding_amount)} outstanding`, false, "No invoice") }<label className={labelClass}>Amount<input name="amount" type="number" min="0.01" step="0.01" required className={fieldClass} /></label><label className={`${labelClass} sm:col-span-2`}>Reason<textarea name="reason" minLength={3} maxLength={4000} required className={`${fieldClass} min-h-20 py-2`} /></label></> : null}
          {activeForm === "refund" ? <>{optionField("payment_id", "Payment", data.payments, (row) => `${money(row.amount)} · ${text(row.method)} · ${text(row.id)}`, true)}<label className={labelClass}>Amount<input name="amount" type="number" min="0.01" step="0.01" required className={fieldClass} /></label><label className={`${labelClass} sm:col-span-2`}>Reason<textarea name="reason" minLength={3} maxLength={4000} required className={`${fieldClass} min-h-20 py-2`} /></label></> : null}
          {activeForm === "expense" ? <><label className={labelClass}>Category<input name="category" maxLength={100} required className={fieldClass} /></label><label className={labelClass}>Amount<input name="amount" type="number" min="0.01" step="0.01" required className={fieldClass} /></label><label className={labelClass}>Expense date<input name="expense_date" type="date" required className={fieldClass} /></label><label className={labelClass}>Document key (optional)<input name="document_key" maxLength={1000} className={fieldClass} /></label><label className={`${labelClass} sm:col-span-2`}>Description<textarea name="description" maxLength={4000} required className={`${fieldClass} min-h-20 py-2`} /></label></> : null}
          {activeForm === "reconciliation" ? <>{optionField("payment_id", "Payment", data.payments, (row) => `${money(row.amount)} · ${text(row.method)} · ${text(row.id)}`, true)}<label className={labelClass}>External reference<input name="external_reference" maxLength={200} required className={fieldClass} /></label></> : null}
          {activeForm === "close-period" ? <>{lookupField("academic_year_id", "Academic year", data.years, canAcademic)}<label className={labelClass}>Period start<input name="period_start" type="date" required className={fieldClass} /></label><label className={labelClass}>Period end<input name="period_end" type="date" required className={fieldClass} /></label><label className={`${labelClass} sm:col-span-2`}>Reason<textarea name="reason" minLength={3} maxLength={2000} required className={`${fieldClass} min-h-20 py-2`} /></label></> : null}
          {!canAcademic && ["fee-plan", "assignment", "invoice", "close-period"].includes(activeForm) ? <p className="text-[10px] text-amber-700 sm:col-span-2">Academic lookup permission is unavailable. Enter a valid academic year ID from your school administrator.</p> : null}
          {!canStudents && ["assignment", "invoice", "concession"].includes(activeForm) ? <p className="text-[10px] text-amber-700 sm:col-span-2">Student lookup permission is unavailable. Enter the student ID supplied by your school administrator.</p> : null}
        </div>
        {formError ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{formError}</p> : null}
        <div className="mt-6 flex justify-end gap-2"><button type="button" onClick={() => setActiveForm(null)} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button><button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">{saving ? "Saving…" : "Save"}</button></div>
      </form></div> : null}
    </section>
  );

  function lookupField(name: string, label: string, rows: Row[], allowed: boolean) {
    if (!allowed) return <label className={labelClass}>{label}<input name={name} required placeholder={`${label} ID`} className={fieldClass} /></label>;
    return optionField(name, label, rows, labelOf, true);
  }

  function optionField(
    name: string,
    label: string,
    rows: Row[],
    getLabel: (row: Row) => string,
    required: boolean,
    emptyLabel = `Choose ${label.toLowerCase()}`,
  ) {
    return <label className={labelClass}>{label}{rows.length ? <select name={name} required={required} className={fieldClass}><option value="">{emptyLabel}</option>{rows.map((row) => <option key={text(row.id)} value={text(row.id)}>{getLabel(row)}</option>)}</select> : <input name={name} required={required} placeholder={`${label} ID`} className={fieldClass} />}</label>;
  }
}

function studentName(students: Row[], id: unknown): string {
  const student = students.find((row) => text(row.id) === text(id));
  return student ? labelOf(student) : text(id) || "—";
}

function invoiceNumber(invoices: Row[], id: unknown): string {
  const invoice = invoices.find((row) => text(row.id) === text(id));
  return invoice ? text(invoice.invoice_number) : text(id) || "—";
}

function ActionButton({ children, onClick }: { children: React.ReactNode; onClick: () => void }) {
  return <button onClick={onClick} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-[10px] font-semibold text-slate-700 hover:bg-slate-50">{children}</button>;
}

function TableHeader({ labels }: { labels: string[] }) {
  return <tr className="bg-slate-50/80">{labels.map((label) => <th key={label} className="px-5 py-3 text-[10px] font-bold uppercase tracking-wider text-slate-500">{label}</th>)}</tr>;
}

function RecordList({
  title,
  rows,
  search,
  label,
  status,
  actions,
}: {
  title: string;
  rows: Row[];
  search: string;
  label: (row: Row) => string;
  status: (row: Row) => unknown;
  actions: (row: Row) => React.ReactNode;
}) {
  const filtered = rows.filter((row) => !search || Object.values(row).some((value) => text(value).toLowerCase().includes(search.toLowerCase())));
  return <section className="overflow-hidden rounded-xl border border-slate-100"><div className="border-b border-slate-100 px-3 py-2.5 text-xs font-bold text-slate-800">{title}</div>{filtered.length ? <div className="divide-y divide-slate-100">{filtered.map((row) => <div key={text(row.id)} className="flex flex-wrap items-center gap-2 px-3 py-3"><span className="min-w-0 flex-1 truncate text-[10px] text-slate-700">{label(row)}</span><FinanceStatus value={status(row)} /><span className="flex gap-2">{actions(row)}</span></div>)}</div> : <p className="px-3 py-8 text-center text-[10px] text-slate-500">No {title.toLowerCase()} to display.</p>}</section>;
}

function EmptyState({ text: message }: { text: string }) {
  return <div className="px-6 py-14 text-center"><h2 className="text-sm font-bold text-slate-800">No records yet</h2><p className="mt-1 text-xs text-slate-500">{message}</p></div>;
}
