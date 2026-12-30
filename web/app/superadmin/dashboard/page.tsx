"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Application = {
  id: string;
  school_name: string;
  slug: string;
  contact_name: string;
  contact_email: string;
  status: string;
  review_reason?: string | null;
  created_at: string;
};

type Tenant = {
  id: string;
  name: string;
  slug: string;
  status: string;
  suspension_reason?: string | null;
  archived_reason?: string | null;
  created_at: string;
};

type Plan = {
  id: string;
  code: string;
  name: string;
  description?: string;
  billing_period: string;
  price: number;
  currency: string;
  user_limit: number;
  storage_limit_mb: number;
  enabled_modules: string[];
  is_active: boolean;
};

type Setting = {
  id: string;
  key: string;
  value: unknown;
  description?: string | null;
  is_sensitive: boolean;
};

type Usage = {
  tenant_id: string;
  tenant_name: string;
  tenant_slug: string;
  tenant_status: string;
  active_users: number;
  storage_mb: number;
  plan_name?: string | null;
  user_limit?: number | null;
  storage_limit_mb?: number | null;
};

type AuditEvent = {
  id: string;
  action: string;
  outcome: string;
  target_type: string;
  target_id: string;
  tenant_id?: string | null;
  created_at: string;
};

type LoginEvent = {
  id: string;
  email: string;
  outcome: string;
  reason?: string | null;
  ip_address?: string | null;
  mfa_required: boolean;
  created_at: string;
};

type PlatformUser = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  status: string;
  mfa_enabled: boolean;
  created_at: string;
};

type SupportGrant = {
  id: string;
  tenant_id: string;
  reason: string;
  expires_at: string;
  revoked_at?: string | null;
  revoked_reason?: string | null;
};

type Tab =
  | "overview"
  | "applications"
  | "tenants"
  | "subscriptions"
  | "usage"
  | "settings"
  | "support"
  | "audit"
  | "users";

export default function SuperAdminDashboardPage() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState<Tab>("overview");
  const [applications, setApplications] = useState<Application[]>([]);
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [usage, setUsage] = useState<Usage[]>([]);
  const [settings, setSettings] = useState<Setting[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>([]);
  const [loginHistory, setLoginHistory] = useState<LoginEvent[]>([]);
  const [platformUsers, setPlatformUsers] = useState<PlatformUser[]>([]);
  const [supportGrants, setSupportGrants] = useState<Record<string, SupportGrant[]>>({});
  const [dashboard, setDashboard] = useState<Record<string, number>>({});
  const [error, setError] = useState("");
  const [workingId, setWorkingId] = useState("");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  async function authorizedFetch(path: string, options?: RequestInit) {
    const token = sessionStorage.getItem("sms_platform_token");
    if (!token) {
      router.replace("/superadmin/login");
      throw new Error("Please sign in again");
    }
    const response = await fetch(`${apiUrl}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
        ...(options?.headers || {}),
      },
    });
    if (response.status === 401) {
      sessionStorage.removeItem("sms_platform_token");
      router.replace("/superadmin/login");
      throw new Error("Session expired");
    }
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      throw new Error(body.detail || "Request failed");
    }
    if (response.status === 204) return null;
    return response.json();
  }

  async function load() {
    setError("");
    try {
      const [
        dashboardData,
        applicationRows,
        tenantRows,
        planRows,
        usageRows,
        settingRows,
        auditRows,
        loginRows,
        userRows,
      ] = await Promise.all([
        authorizedFetch("/api/v1/platform/dashboard"),
        authorizedFetch("/api/v1/platform/tenant-applications"),
        authorizedFetch("/api/v1/platform/tenants"),
        authorizedFetch("/api/v1/platform/subscription-plans"),
        authorizedFetch("/api/v1/platform/usage"),
        authorizedFetch("/api/v1/platform/settings"),
        authorizedFetch("/api/v1/platform/audit-events?limit=100"),
        authorizedFetch("/api/v1/platform/login-history?limit=100"),
        authorizedFetch("/api/v1/platform/users"),
      ]);
      setDashboard(dashboardData);
      setApplications(applicationRows);
      setTenants(tenantRows);
      setPlans(planRows);
      setUsage(usageRows);
      setSettings(settingRows);
      setAudit(auditRows);
      setLoginHistory(loginRows);
      setPlatformUsers(userRows);

      const grants: Record<string, SupportGrant[]> = {};
      await Promise.all(
        tenantRows.map(async (tenant: Tenant) => {
          grants[tenant.id] = await authorizedFetch(
            `/api/v1/platform/support-access/${tenant.id}`
          );
        })
      );
      setSupportGrants(grants);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Failed to load data");
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function approveApplication(id: string) {
    setWorkingId(id);
    try {
      await authorizedFetch(`/api/v1/platform/tenant-applications/${id}/approve`, {
        method: "POST",
        body: "{}",
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Approval failed");
    } finally {
      setWorkingId("");
    }
  }

  async function rejectApplication(id: string) {
    const reason = window.prompt("Enter rejection reason:");
    if (!reason) return;
    setWorkingId(id);
    try {
      await authorizedFetch(`/api/v1/platform/tenant-applications/${id}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Rejection failed");
    } finally {
      setWorkingId("");
    }
  }

  async function requestCorrections(id: string) {
    const reason = window.prompt("Describe the corrections required:");
    if (!reason) return;
    setWorkingId(id);
    try {
      await authorizedFetch(
        `/api/v1/platform/tenant-applications/${id}/request-corrections`,
        { method: "POST", body: JSON.stringify({ reason }) }
      );
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Request failed");
    } finally {
      setWorkingId("");
    }
  }

  async function setTenantStatus(
    tenantId: string,
    action: "suspend" | "reactivate" | "archive"
  ) {
    const reason = window.prompt(`Enter ${action} reason:`);
    if (!reason) return;
    setWorkingId(tenantId);
    try {
      await authorizedFetch(`/api/v1/platform/tenants/${tenantId}/${action}`, {
        method: "POST",
        body: JSON.stringify({ reason }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Tenant action failed");
    } finally {
      setWorkingId("");
    }
  }

  async function createPlan() {
    const code = window.prompt("Plan code:");
    const name = window.prompt("Plan name:");
    if (!code || !name) return;
    const billingPeriod = window.prompt("Billing period (monthly/yearly):", "monthly");
    if (!billingPeriod) return;
    setWorkingId(code);
    try {
      await authorizedFetch("/api/v1/platform/subscription-plans", {
        method: "POST",
        body: JSON.stringify({
          code,
          name,
          billing_period: billingPeriod,
          price: 0,
          currency: "PKR",
          user_limit: 100,
          storage_limit_mb: 5000,
          enabled_modules: [
            "academic",
            "finance",
            "admission",
            "examination",
            "hr",
            "transport",
            "library",
            "inventory",
          ],
          description: "Platform subscription plan",
        }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Plan creation failed");
    } finally {
      setWorkingId("");
    }
  }

  async function assignSubscription(tenantId: string) {
    if (plans.length === 0) {
      setError("Create a subscription plan first.");
      return;
    }
    const planId = window.prompt(
      `Plan ID (${plans.map((plan) => `${plan.name}: ${plan.id}`).join(", ")})`
    );
    if (!planId) return;
    const start = window.prompt("Period start (YYYY-MM-DD)");
    const end = window.prompt("Period end (YYYY-MM-DD)");
    if (!start || !end) return;
    setWorkingId(tenantId);
    try {
      await authorizedFetch(`/api/v1/platform/tenants/${tenantId}/subscription`, {
        method: "PUT",
        body: JSON.stringify({
          plan_id: planId,
          status: "active",
          billing_period: "monthly",
          trial_ends_at: null,
          current_period_start: start,
          current_period_end: end,
          grace_period_ends_at: null,
        }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Subscription update failed");
    } finally {
      setWorkingId("");
    }
  }

  async function saveSetting(key: string, current: unknown) {
    const value = window.prompt(
      `New JSON value for ${key}`,
      JSON.stringify(current)
    );
    if (!value) return;
    try {
      const parsed = JSON.parse(value);
      await authorizedFetch(`/api/v1/platform/settings/${encodeURIComponent(key)}`, {
        method: "PUT",
        body: JSON.stringify({ value: parsed }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Setting update failed");
    }
  }

  async function addSetting() {
    const key = window.prompt("Setting key:");
    if (!key) return;
    const rawValue = window.prompt("Setting value as JSON:", "{}");
    if (!rawValue) return;
    try {
      await authorizedFetch(`/api/v1/platform/settings/${encodeURIComponent(key)}`, {
        method: "PUT",
        body: JSON.stringify({
          value: JSON.parse(rawValue),
          description: "Platform configuration",
        }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Setting update failed");
    }
  }

  async function createPlatformUser() {
    const email = window.prompt("Platform user email:");
    const fullName = window.prompt("Full name:");
    const password = window.prompt("Temporary password:");
    if (!email || !fullName || !password) return;
    const role = window.prompt("Role (super_admin/support):", "support");
    if (role !== "super_admin" && role !== "support") return;
    try {
      await authorizedFetch("/api/v1/platform/users", {
        method: "POST",
        body: JSON.stringify({ email, full_name: fullName, password, role }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "User creation failed");
    }
  }

  async function setPlatformUserStatus(userId: string, status: "active" | "suspended" | "deactivated") {
    try {
      await authorizedFetch(`/api/v1/platform/users/${userId}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Status update failed");
    }
  }

  async function grantSupport(tenantId: string) {
    const reason = window.prompt("Support access reason:");
    if (!reason) return;
    const minutes = window.prompt("Access duration in minutes:", "60");
    try {
      await authorizedFetch(`/api/v1/platform/support-access/${tenantId}`, {
        method: "POST",
        body: JSON.stringify({
          reason,
          expires_in_minutes: Number(minutes || 60),
        }),
      });
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Support access failed");
    }
  }

  async function revokeSupport(tenantId: string, grantId: string) {
    const reason = window.prompt("Revoke reason:");
    if (!reason) return;
    try {
      await authorizedFetch(
        `/api/v1/platform/support-access/${tenantId}/${grantId}`,
        { method: "DELETE", body: JSON.stringify({ reason }) }
      );
      await load();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Revocation failed");
    }
  }

  function logout() {
    sessionStorage.removeItem("sms_platform_token");
    router.replace("/superadmin/login");
  }

  const tabs: { id: Tab; label: string }[] = [
    { id: "overview", label: "Overview" },
    { id: "applications", label: "Applications" },
    { id: "tenants", label: "Tenants" },
    { id: "subscriptions", label: "Subscriptions" },
    { id: "usage", label: "Usage" },
    { id: "settings", label: "Global settings" },
    { id: "support", label: "Support access" },
    { id: "audit", label: "Audit & login" },
    { id: "users", label: "Platform users" },
  ];

  return (
    <div className="min-h-screen bg-slate-100">
      <Sidebar
        tabs={tabs}
        activeTab={activeTab}
        onSelect={setActiveTab}
        className="hidden lg:flex"
      />

      {mobileNavOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <button
            aria-label="Close navigation"
            className="absolute inset-0 bg-slate-950/60"
            onClick={() => setMobileNavOpen(false)}
          />
          <Sidebar
            tabs={tabs}
            activeTab={activeTab}
            onSelect={(tab) => {
              setActiveTab(tab);
              setMobileNavOpen(false);
            }}
            className="relative flex h-full w-[280px] max-w-[85vw] shadow-2xl"
          />
        </div>
      ) : null}

      <div className="lg:pl-[264px]">
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
          <div className="flex h-[76px] items-center justify-between gap-4 px-4 sm:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <button
                aria-label="Open navigation"
                onClick={() => setMobileNavOpen(true)}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-slate-200 text-slate-700 transition hover:bg-slate-50 lg:hidden"
              >
                <MenuIcon />
              </button>
              <div className="min-w-0">
                <p className="truncate text-xs font-semibold uppercase tracking-wider text-red-700">Platform administration</p>
                <h1 className="truncate text-lg font-bold text-slate-950 sm:text-xl">Super Admin Center</h1>
              </div>
            </div>
            <button
              onClick={logout}
              className="shrink-0 rounded-xl border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-700 transition hover:border-red-200 hover:bg-red-50 hover:text-red-700 sm:px-4"
            >
              Sign out
            </button>
          </div>
        </header>

        <main className="mx-auto max-w-[1500px] px-4 py-6 sm:px-6 sm:py-8">
        {error ? (
          <div className="mb-6 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        ) : null}

        {activeTab === "overview" ? (
          <section className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {[
                ["Applications", dashboard.application_count],
                ["Tenants", dashboard.tenant_count],
                ["Active tenants", dashboard.active_tenant_count],
                ["School users", dashboard.school_user_count],
                ["Platform users", dashboard.platform_user_count],
                ["Suspended tenants", dashboard.suspended_tenant_count],
                ["Active support access", dashboard.active_support_access_count],
              ].map(([label, value]) => (
                <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-5">
                  <p className="text-sm text-slate-500">{label}</p>
                  <p className="mt-2 text-3xl font-bold">{Number(value || 0)}</p>
                </div>
              ))}
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-6">
              <h2 className="font-bold">Recent platform activity</h2>
              <div className="mt-4 space-y-3">
                {audit.slice(0, 8).map((event) => (
                  <div key={event.id} className="flex justify-between border-b border-slate-100 pb-3 text-sm">
                    <div>
                      <p className="font-medium">{event.action}</p>
                      <p className="text-slate-500">{event.target_type} · {event.target_id}</p>
                    </div>
                    <span className="text-slate-500">
                      {new Date(event.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </section>
        ) : null}

        {activeTab === "applications" ? (
          <TableCard title="Tenant applications">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr>
                  <th className="px-5 py-3">School</th>
                  <th className="px-5 py-3">Slug</th>
                  <th className="px-5 py-3">Contact</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {applications.map((application) => (
                  <tr key={application.id} className="border-t border-slate-100">
                    <td className="px-5 py-4 font-medium">{application.school_name}</td>
                    <td className="px-5 py-4">{application.slug}</td>
                    <td className="px-5 py-4">{application.contact_name}<br /><span className="text-slate-500">{application.contact_email}</span></td>
                    <td className="px-5 py-4">
                      <StatusBadge status={application.status} />
                    </td>
                    <td className="px-5 py-4">
                      {application.status === "pending" || application.status === "corrections_requested" ? (
                        <div className="flex flex-wrap gap-2">
                          <ActionButton tone="green" disabled={workingId === application.id} onClick={() => approveApplication(application.id)}>Approve</ActionButton>
                          <ActionButton tone="amber" disabled={workingId === application.id} onClick={() => requestCorrections(application.id)}>Request corrections</ActionButton>
                          <ActionButton tone="red" disabled={workingId === application.id} onClick={() => rejectApplication(application.id)}>Reject</ActionButton>
                        </div>
                      ) : (
                        <span className="text-slate-400">No actions</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableCard>
        ) : null}

        {activeTab === "tenants" ? (
          <TableCard title="Provisioned tenants">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr><th className="px-5 py-3">Tenant</th><th className="px-5 py-3">Slug</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Actions</th></tr>
              </thead>
              <tbody>
                {tenants.map((tenant) => (
                  <tr key={tenant.id} className="border-t border-slate-100">
                    <td className="px-5 py-4 font-medium">{tenant.name}</td>
                    <td className="px-5 py-4">{tenant.slug}</td>
                    <td className="px-5 py-4"><StatusBadge status={tenant.status} /></td>
                    <td className="px-5 py-4">
                      <div className="flex flex-wrap gap-2">
                        {tenant.status === "active" ? (
                          <>
                            <ActionButton tone="amber" disabled={workingId === tenant.id} onClick={() => setTenantStatus(tenant.id, "suspend")}>Suspend</ActionButton>
                            <ActionButton tone="red" disabled={workingId === tenant.id} onClick={() => setTenantStatus(tenant.id, "archive")}>Archive</ActionButton>
                          </>
                        ) : tenant.status === "suspended" ? (
                          <>
                            <ActionButton tone="green" disabled={workingId === tenant.id} onClick={() => setTenantStatus(tenant.id, "reactivate")}>Reactivate</ActionButton>
                            <ActionButton tone="red" disabled={workingId === tenant.id} onClick={() => setTenantStatus(tenant.id, "archive")}>Archive</ActionButton>
                          </>
                        ) : null}
                        <ActionButton tone="blue" onClick={() => assignSubscription(tenant.id)}>Subscription</ActionButton>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableCard>
        ) : null}

        {activeTab === "subscriptions" ? (
          <section className="space-y-6">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">Subscription plans</h2>
              <ActionButton tone="blue" onClick={createPlan}>Create plan</ActionButton>
            </div>
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {plans.map((plan) => (
                <div key={plan.id} className="rounded-xl border border-slate-200 bg-white p-5">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="text-xs text-slate-500">{plan.code}</p>
                      <h3 className="mt-1 text-lg font-bold">{plan.name}</h3>
                    </div>
                    <StatusBadge status={plan.is_active ? "active" : "inactive"} />
                  </div>
                  <p className="mt-3 text-2xl font-bold">{plan.currency} {plan.price}</p>
                  <p className="text-sm text-slate-500">{plan.billing_period}</p>
                  <div className="mt-4 space-y-2 text-sm">
                    <p>User limit: {plan.user_limit || "Unlimited"}</p>
                    <p>Storage: {plan.storage_limit_mb || "Unlimited"} MB</p>
                    <p>Modules: {plan.enabled_modules.join(", ") || "None"}</p>
                  </div>
                  <p className="mt-3 break-all text-xs text-slate-400">ID: {plan.id}</p>
                </div>
              ))}
            </div>
            {plans.length === 0 ? (
              <EmptyState text="No subscription plans configured." />
            ) : null}
          </section>
        ) : null}

        {activeTab === "usage" ? (
          <TableCard title="Tenant usage">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr><th className="px-5 py-3">Tenant</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Plan</th><th className="px-5 py-3">Users</th><th className="px-5 py-3">Storage</th></tr>
              </thead>
              <tbody>
                {usage.map((row) => (
                  <tr key={row.tenant_id} className="border-t border-slate-100">
                    <td className="px-5 py-4 font-medium">{row.tenant_name}<br /><span className="text-slate-500">{row.tenant_slug}</span></td>
                    <td className="px-5 py-4"><StatusBadge status={row.tenant_status} /></td>
                    <td className="px-5 py-4">{row.plan_name || "Not assigned"}</td>
                    <td className="px-5 py-4">{row.active_users}/{row.user_limit || "Unlimited"}</td>
                    <td className="px-5 py-4">{row.storage_mb}/{row.storage_limit_mb || "Unlimited"} MB</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableCard>
        ) : null}

        {activeTab === "settings" ? (
          <section className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">Global platform settings</h2>
              <ActionButton tone="blue" onClick={addSetting}>Add setting</ActionButton>
            </div>
            <div className="grid gap-4 md:grid-cols-2">
              {settings.map((setting) => (
                <div key={setting.id} className="rounded-xl border border-slate-200 bg-white p-5">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="font-bold">{setting.key}</p>
                      <p className="mt-1 text-sm text-slate-500">{setting.description || "No description"}</p>
                    </div>
                    {setting.is_sensitive ? <StatusBadge status="sensitive" /> : null}
                  </div>
                  <pre className="mt-4 overflow-x-auto rounded-lg bg-slate-950 p-3 text-xs text-slate-100">
                    {setting.is_sensitive ? "********" : JSON.stringify(setting.value, null, 2)}
                  </pre>
                  <ActionButton tone="blue" onClick={() => saveSetting(setting.key, setting.value)}>Edit</ActionButton>
                </div>
              ))}
            </div>
            {settings.length === 0 ? <EmptyState text="No global settings configured." /> : null}
          </section>
        ) : null}

        {activeTab === "support" ? (
          <TableCard title="Tenant support access">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 text-slate-500">
                <tr><th className="px-5 py-3">Tenant</th><th className="px-5 py-3">Active grants</th><th className="px-5 py-3">Action</th></tr>
              </thead>
              <tbody>
                {tenants.map((tenant) => {
                  const grants = (supportGrants[tenant.id] || []).filter(
                    (grant) => !grant.revoked_at
                  );
                  return (
                    <tr key={tenant.id} className="border-t border-slate-100">
                      <td className="px-5 py-4 font-medium">{tenant.name}<br /><span className="text-slate-500">{tenant.slug}</span></td>
                      <td className="px-5 py-4">
                        {grants.length === 0 ? (
                          <span className="text-slate-500">None</span>
                        ) : grants.map((grant) => (
                          <div key={grant.id} className="mb-2 rounded border border-slate-200 p-2">
                            <p>{grant.reason}</p>
                            <p className="text-xs text-slate-500">Expires {new Date(grant.expires_at).toLocaleString()}</p>
                            <button onClick={() => revokeSupport(tenant.id, grant.id)} className="mt-2 text-xs font-semibold text-red-700">Revoke</button>
                          </div>
                        ))}
                      </td>
                      <td className="px-5 py-4"><ActionButton tone="blue" onClick={() => grantSupport(tenant.id)}>Grant access</ActionButton></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </TableCard>
        ) : null}

        {activeTab === "audit" ? (
          <section className="grid gap-6 xl:grid-cols-2">
            <TableCard title="Platform audit events">
              <div className="max-h-[600px] overflow-y-auto">
                {audit.map((event) => (
                  <div key={event.id} className="border-b border-slate-100 px-5 py-4 text-sm">
                    <div className="flex justify-between gap-4">
                      <p className="font-medium">{event.action}</p>
                      <StatusBadge status={event.outcome} />
                    </div>
                    <p className="mt-1 text-slate-500">{event.target_type}: {event.target_id}</p>
                    <p className="mt-1 text-xs text-slate-400">{new Date(event.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            </TableCard>
            <TableCard title="Login history">
              <div className="max-h-[600px] overflow-y-auto">
                {loginHistory.map((event) => (
                  <div key={event.id} className="border-b border-slate-100 px-5 py-4 text-sm">
                    <div className="flex justify-between gap-4">
                      <p className="font-medium">{event.email}</p>
                      <StatusBadge status={event.outcome} />
                    </div>
                    <p className="mt-1 text-slate-500">
                      {event.reason || "Success"} · MFA {event.mfa_required ? "required" : "not required"}
                    </p>
                    <p className="mt-1 text-xs text-slate-400">{event.ip_address || "Unknown IP"} · {new Date(event.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            </TableCard>
          </section>
        ) : null}

        {activeTab === "users" ? (
          <section className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold">Platform users</h2>
              <ActionButton tone="blue" onClick={createPlatformUser}>Create user</ActionButton>
            </div>
            <TableCard title="Super Admin and Support users">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-slate-500">
                  <tr><th className="px-5 py-3">User</th><th className="px-5 py-3">Role</th><th className="px-5 py-3">MFA</th><th className="px-5 py-3">Status</th><th className="px-5 py-3">Actions</th></tr>
                </thead>
                <tbody>
                  {platformUsers.map((user) => (
                    <tr key={user.id} className="border-t border-slate-100">
                      <td className="px-5 py-4 font-medium">{user.full_name}<br /><span className="text-slate-500">{user.email}</span></td>
                      <td className="px-5 py-4">{user.role}</td>
                      <td className="px-5 py-4">{user.mfa_enabled ? "Enabled" : "Not enabled"}</td>
                      <td className="px-5 py-4"><StatusBadge status={user.status} /></td>
                      <td className="px-5 py-4">
                        {user.status === "active" ? (
                          <ActionButton tone="amber" onClick={() => setPlatformUserStatus(user.id, "suspended")}>Suspend</ActionButton>
                        ) : (
                          <ActionButton tone="green" onClick={() => setPlatformUserStatus(user.id, "active")}>Activate</ActionButton>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableCard>
          </section>
        ) : null}
        </main>
      </div>
    </div>
  );
}

function Sidebar({
  tabs,
  activeTab,
  onSelect,
  className,
}: {
  tabs: { id: Tab; label: string }[];
  activeTab: Tab;
  onSelect: (tab: Tab) => void;
  className: string;
}) {
  return (
    <aside className={`fixed inset-y-0 left-0 z-40 flex-col bg-[#101827] text-white ${className}`}>
      <div className="flex h-[76px] items-center gap-3 border-b border-white/10 px-5">
        <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-red-600 text-xs font-extrabold tracking-wide">SA</span>
        <div>
          <p className="text-sm font-bold">Super Admin</p>
          <p className="mt-0.5 text-[11px] text-slate-400">Platform console</p>
        </div>
      </div>
      <div className="px-3 pt-7">
        <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">Management</p>
        <nav className="space-y-1">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onSelect(tab.id)}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${
                activeTab === tab.id
                  ? "bg-red-600 text-white shadow-lg shadow-red-950/20"
                  : "text-slate-300 hover:bg-white/[0.06] hover:text-white"
              }`}
            >
              <SidebarIcon tab={tab.id} />
              <span>{tab.label}</span>
            </button>
          ))}
        </nav>
      </div>
      <div className="mt-auto border-t border-white/10 p-4">
        <div className="rounded-xl bg-white/[0.06] p-3">
          <p className="text-xs font-semibold">Protected area</p>
          <p className="mt-1 text-[11px] leading-5 text-slate-400">Platform controls for authorized administrators.</p>
        </div>
      </div>
    </aside>
  );
}

function SidebarIcon({ tab }: { tab: Tab }) {
  const paths: Record<Tab, string> = {
    overview: "M3 3h7v7H3z M14 3h7v5h-7z M14 12h7v9h-7z M3 14h7v7H3z",
    applications: "M8 6h13 M8 12h13 M8 18h13 M3 6h.01 M3 12h.01 M3 18h.01",
    tenants: "M3 21h18 M5 21V7l8-4v18 M19 21V11l-6-4 M9 9v.01 M9 12v.01 M9 15v.01 M9 18v.01",
    subscriptions: "M12 2v20 M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6",
    usage: "M3 3v18h18 M7 14l4-4 4 4 6-7",
    settings: "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8z M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-1.7 2.94-.08-.02a1.7 1.7 0 0 0-1.74.55l-.05.07h-3.4l-.05-.07a1.7 1.7 0 0 0-1.74-.55l-.08.02-1.7-2.94.06-.06A1.7 1.7 0 0 0 9.6 15l-.09-.04v-3.4l.09-.04a1.7 1.7 0 0 0-.34-1.88l-.06-.06 1.7-2.94.08.02a1.7 1.7 0 0 0 1.74-.55l.05-.07h3.4l.05.07a1.7 1.7 0 0 0 1.74.55l.08-.02 1.7 2.94-.06.06A1.7 1.7 0 0 0 19.6 11l.09.04v3.4z",
    support: "M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11z M9 12l2 2 4-4",
    audit: "M3 3v18h18 M7 14l4-4 4 4 6-7",
    users: "M16 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2 M10 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M20 8v6 M23 11h-6",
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
      <path d={paths[tab]} />
    </svg>
  );
}

function MenuIcon() {
  return (
    <svg aria-hidden="true" className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
      <path d="M4 6h16M4 12h16M4 18h16" />
    </svg>
  );
}

function TableCard({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className="border-b border-slate-200 px-5 py-4">
        <h2 className="font-bold">{title}</h2>
      </div>
      <div className="overflow-x-auto">{children}</div>
    </section>
  );
}

function EmptyState({ text }: { text: string }) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center text-slate-500">
      {text}
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const tone =
    status === "active" || status === "approved" || status === "success" || status === "paid"
      ? "bg-emerald-100 text-emerald-700"
      : status === "pending" || status === "trial" || status === "suspended"
        ? "bg-amber-100 text-amber-700"
        : status === "failure" || status === "rejected" || status === "deactivated" || status === "archived"
          ? "bg-red-100 text-red-700"
          : "bg-slate-100 text-slate-700";
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${tone}`}>
      {status}
    </span>
  );
}

function ActionButton({
  children,
  tone,
  onClick,
  disabled,
}: {
  children: React.ReactNode;
  tone: "green" | "amber" | "red" | "blue";
  onClick: () => void;
  disabled?: boolean;
}) {
  const tones = {
    green: "bg-emerald-600 text-white",
    amber: "border border-amber-300 text-amber-700",
    red: "bg-red-600 text-white",
    blue: "border border-blue-300 text-blue-700",
  };
  return (
    <button
      disabled={disabled}
      onClick={onClick}
      className={`rounded-md px-3 py-2 text-xs font-semibold disabled:opacity-50 ${tones[tone]}`}
    >
      {children}
    </button>
  );
}
