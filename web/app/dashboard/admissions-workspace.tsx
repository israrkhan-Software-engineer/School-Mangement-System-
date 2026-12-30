"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type Row = Record<string, unknown>;
type Application = Row & {
  id: string;
  application_number: string;
  applicant_name: string;
  guardian_name: string;
  guardian_email: string | null;
  guardian_phone: string;
  academic_year_id: string;
  desired_class_id: string | null;
  status: string;
  duplicate_warning: boolean;
  created_at: string;
};
type Enquiry = Row & {
  id: string;
  applicant_name: string;
  guardian_name: string;
  guardian_phone: string;
  status: string;
  created_at: string;
};
type Option = { id: string; name: string; academic_year_id?: string; class_id?: string };
type DetailData = {
  documents: Row[];
  assessments: Row[];
  decision: Row | null;
  offer: Row | null;
};
type ActiveForm =
  | "enquiry"
  | "application"
  | "edit-application"
  | "document"
  | "assessment"
  | "assessment-result"
  | "decision"
  | "offer"
  | "enrollment"
  | null;
type ListTab = "applications" | "enquiries";

const inputClass =
  "h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-50";
const labelClass = "grid gap-1.5 text-xs font-semibold text-slate-700";

function stringValue(value: unknown): string {
  return value === null || value === undefined ? "" : String(value);
}

function bodyMessage(body: unknown): string {
  if (typeof body === "string") return body;
  if (body && typeof body === "object" && "detail" in body) {
    const detail = (body as { detail?: unknown }).detail;
    if (typeof detail === "string") return detail;
  }
  return "The request could not be completed.";
}

function labelFor(value: unknown): string {
  return stringValue(value).replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase()) || "—";
}

function prettyDate(value: unknown): string {
  if (!value) return "—";
  const date = new Date(String(value));
  return Number.isNaN(date.getTime())
    ? String(value)
    : date.toLocaleDateString(undefined, { year: "numeric", month: "short", day: "numeric" });
}

function objectFromJson(value: FormDataEntryValue | null, label: string): Row {
  if (typeof value !== "string" || !value.trim()) return {};
  try {
    const parsed: unknown = JSON.parse(value);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
      throw new Error(`${label} must be a JSON object.`);
    }
    return parsed as Row;
  } catch (caught) {
    if (caught instanceof SyntaxError) throw new Error(`${label} must contain valid JSON.`);
    throw caught;
  }
}

function StatusBadge({ value }: { value: unknown }) {
  const status = stringValue(value).toLowerCase();
  const tone =
    status === "accepted" || status === "verified" || status === "enrolled"
      ? "bg-emerald-50 text-emerald-700"
      : status === "rejected" || status === "declined" || status === "withdrawn"
        ? "bg-red-50 text-red-700"
        : status === "under_review" || status === "assessment" || status === "issued"
          ? "bg-amber-50 text-amber-700"
          : "bg-slate-100 text-slate-600";
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold ${tone}`}>
      {labelFor(status)}
    </span>
  );
}

export default function AdmissionsWorkspace({
  permissions,
  onRefresh,
}: {
  permissions: string[];
  onRefresh: () => void;
}) {
  const router = useRouter();
  const canEnquiries = permissions.includes("admission.enquiries.manage");
  const canApplications = permissions.includes("admission.applications.manage");
  const canDocuments = permissions.includes("admission.documents.manage");
  const canAssessments = permissions.includes("admission.assessments.manage");
  const canDecisions = permissions.includes("admission.decisions.manage");
  const canOffers = permissions.includes("admission.offers.manage");
  const canConvert = permissions.includes("admission.enrollment.convert");
  const canAcademic = permissions.includes("school.academic.manage");

  const [tab, setTab] = useState<ListTab>(canApplications ? "applications" : "enquiries");
  const [applications, setApplications] = useState<Application[]>([]);
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [details, setDetails] = useState<DetailData>({
    documents: [],
    assessments: [],
    decision: null,
    offer: null,
  });
  const [detailErrors, setDetailErrors] = useState<string[]>([]);
  const [years, setYears] = useState<Option[]>([]);
  const [classes, setClasses] = useState<Option[]>([]);
  const [sections, setSections] = useState<Option[]>([]);
  const [enrollmentClassId, setEnrollmentClassId] = useState("");
  const [activeAssessmentId, setActiveAssessmentId] = useState("");
  const [search, setSearch] = useState("");
  const [activeForm, setActiveForm] = useState<ActiveForm>(null);
  const [formError, setFormError] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const selectedApplication = applications.find((item) => item.id === selectedId) || null;

  const request = useCallback(
    async (path: string, init?: RequestInit): Promise<unknown> => {
      const token = sessionStorage.getItem("sms_token");
      if (!token) {
        router.replace("/login");
        throw new Error("Please sign in again.");
      }
      const headers = new Headers(init?.headers);
      headers.set("Authorization", `Bearer ${token}`);
      if (init?.body && !(init.body instanceof FormData)) {
        headers.set("Content-Type", "application/json");
      }
      const response = await fetch(`${apiUrl}${path}`, { ...init, headers });
      if (response.status === 401) {
        sessionStorage.removeItem("sms_token");
        router.replace("/login");
        throw new Error("Your session has expired. Please sign in again.");
      }
      if (response.status === 204) return null;
      const body: unknown = await response.json().catch(() => null);
      if (!response.ok) throw new Error(bodyMessage(body));
      return body;
    },
    [router],
  );

  const loadLists = useCallback(async () => {
    const [applicationRows, enquiryRows] = await Promise.all([
      canApplications
        ? request("/api/v1/admission/applications")
        : Promise.resolve([]),
      canEnquiries
        ? request("/api/v1/admission/enquiries")
        : Promise.resolve([]),
    ]);
    setApplications(Array.isArray(applicationRows) ? (applicationRows as Application[]) : []);
    setEnquiries(Array.isArray(enquiryRows) ? (enquiryRows as Enquiry[]) : []);
  }, [canApplications, canEnquiries, request]);

  const loadDetails = useCallback(
    async (applicationId: string) => {
      setDetailErrors([]);
      const tasks: Promise<[keyof DetailData, unknown]>[] = [];
      if (canDocuments) {
        tasks.push(
          request(`/api/v1/admission/applications/${applicationId}/documents`)
            .then<[keyof DetailData, unknown]>((value) => ["documents", value])
            .catch<[keyof DetailData, unknown]>((caught) => {
              setDetailErrors((current) => [...current, `Documents: ${caught instanceof Error ? caught.message : "Could not load."}`]);
              return ["documents", []];
            }),
        );
      }
      if (canAssessments) {
        tasks.push(
          request(`/api/v1/admission/applications/${applicationId}/assessments`)
            .then<[keyof DetailData, unknown]>((value) => ["assessments", value])
            .catch<[keyof DetailData, unknown]>((caught) => {
              setDetailErrors((current) => [...current, `Assessments: ${caught instanceof Error ? caught.message : "Could not load."}`]);
              return ["assessments", []];
            }),
        );
      }
      if (canDecisions) {
        tasks.push(
          request(`/api/v1/admission/applications/${applicationId}/decision`)
            .then<[keyof DetailData, unknown]>((value) => ["decision", value])
            .catch<[keyof DetailData, unknown]>((caught) => {
              setDetailErrors((current) => [...current, `Decision: ${caught instanceof Error ? caught.message : "Could not load."}`]);
              return ["decision", null];
            }),
        );
      }
      if (canOffers) {
        tasks.push(
          request(`/api/v1/admission/applications/${applicationId}/offer`)
            .then<[keyof DetailData, unknown]>((value) => ["offer", value])
            .catch<[keyof DetailData, unknown]>((caught) => {
              setDetailErrors((current) => [...current, `Offer: ${caught instanceof Error ? caught.message : "Could not load."}`]);
              return ["offer", null];
            }),
        );
      }
      const rows = await Promise.all(tasks);
      const next: DetailData = {
        documents: [],
        assessments: [],
        decision: null,
        offer: null,
      };
      for (const [key, value] of rows) {
        if (key === "documents" && Array.isArray(value)) next.documents = value as Row[];
        else if (key === "assessments" && Array.isArray(value)) next.assessments = value as Row[];
        else if (key === "decision" && value && typeof value === "object") next.decision = value as Row;
        else if (key === "offer" && value && typeof value === "object") next.offer = value as Row;
      }
      setDetails(next);
    },
    [canAssessments, canDecisions, canDocuments, canOffers, request],
  );

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        await loadLists();
      } catch (caught) {
        if (!cancelled) setError(caught instanceof Error ? caught.message : "Could not load admissions.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [loadLists]);

  useEffect(() => {
    let cancelled = false;
    async function loadReferences() {
      if (!canAcademic) return;
      const results = await Promise.allSettled([
        request("/api/v1/school/academic-years"),
        request("/api/v1/school/classes"),
      ]);
      if (cancelled) return;
      const yearResult = results[0];
      const classResult = results[1];
      if (yearResult.status === "fulfilled" && Array.isArray(yearResult.value)) {
        setYears(yearResult.value as Option[]);
      }
      if (classResult.status === "fulfilled" && Array.isArray(classResult.value)) {
        setClasses(classResult.value as Option[]);
      }
      if (yearResult.status === "rejected" || classResult.status === "rejected") {
        const reason = yearResult.status === "rejected" ? yearResult.reason : classResult.status === "rejected" ? classResult.reason : null;
        setError(reason instanceof Error ? `Academic options could not be loaded: ${reason.message}` : "Academic options could not be loaded.");
      }
    }
    void loadReferences();
    return () => {
      cancelled = true;
    };
  }, [canAcademic, request]);

  useEffect(() => {
    let cancelled = false;
    async function loadSections() {
      if (!canAcademic || !selectedApplication) return;
      try {
        const rows = await request("/api/v1/school/sections");
        if (!cancelled && Array.isArray(rows)) setSections(rows as Option[]);
      } catch (caught) {
        if (!cancelled) setError(caught instanceof Error ? `Sections could not be loaded: ${caught.message}` : "Sections could not be loaded.");
      }
    }
    void loadSections();
    return () => {
      cancelled = true;
    };
  }, [canAcademic, request, selectedApplication]);

  useEffect(() => {
    if (!selectedId) {
      setDetails({ documents: [], assessments: [], decision: null, offer: null });
      return;
    }
    void loadDetails(selectedId);
  }, [loadDetails, selectedId]);

  const visibleApplications = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return applications;
    return applications.filter((application) =>
      [
        application.application_number,
        application.applicant_name,
        application.guardian_name,
        application.guardian_phone,
        application.status,
      ]
        .join(" ")
        .toLowerCase()
        .includes(query),
    );
  }, [applications, search]);

  const visibleEnquiries = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return enquiries;
    return enquiries.filter((enquiry) =>
      [enquiry.applicant_name, enquiry.guardian_name, enquiry.guardian_phone, enquiry.status]
        .join(" ")
        .toLowerCase()
        .includes(query),
    );
  }, [enquiries, search]);

  async function refreshData(applicationId = selectedId) {
    try {
      await loadLists();
      if (applicationId) await loadDetails(applicationId);
      onRefresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "The action succeeded, but the latest data could not be loaded.");
    }
  }

  function openForm(form: ActiveForm) {
    setFormError("");
    setActiveForm(form);
  }

  async function perform(
    path: string,
    method: "POST" | "PATCH",
    payload: Row,
    applicationId = selectedId,
  ) {
    setSaving(true);
    setFormError("");
    setError("");
    try {
      await request(path, { method, body: JSON.stringify(payload) });
      setActiveForm(null);
      await refreshData(applicationId);
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "The action could not be completed.");
    } finally {
      setSaving(false);
    }
  }

  async function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeForm) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const value = (name: string) => stringValue(data.get(name)).trim();

    try {
      if (activeForm === "enquiry") {
        const payload: Row = {
          applicant_name: value("applicant_name"),
          guardian_name: value("guardian_name"),
          guardian_phone: value("guardian_phone"),
          guardian_email: value("guardian_email") || null,
          desired_academic_year_id: value("desired_academic_year_id") || null,
          desired_class_id: value("desired_class_id") || null,
          notes: value("notes") || null,
        };
        await perform("/api/v1/admission/enquiries", "POST", payload, "");
        setTab("enquiries");
        return;
      }

      if (activeForm === "application" || activeForm === "edit-application") {
        const payload: Row = {
          applicant_name: value("applicant_name"),
          date_of_birth: value("date_of_birth") || null,
          guardian_name: value("guardian_name"),
          guardian_email: value("guardian_email") || null,
          guardian_phone: value("guardian_phone"),
          desired_class_id: value("desired_class_id") || null,
        };
        if (activeForm === "application") {
          payload.enquiry_id = value("enquiry_id") || null;
          payload.academic_year_id = value("academic_year_id");
          payload.form_data = objectFromJson(data.get("form_data"), "Application details");
          setSaving(true);
          try {
            const created = await request("/api/v1/admission/applications", {
              method: "POST",
              body: JSON.stringify(payload),
            });
            const id =
              created && typeof created === "object" && "id" in created
                ? stringValue((created as { id: unknown }).id)
                : "";
            setActiveForm(null);
            await refreshData(id);
            if (id) setSelectedId(id);
          } finally {
            setSaving(false);
          }
        } else {
          payload.form_data = objectFromJson(data.get("form_data"), "Application details");
          await perform(
            `/api/v1/admission/applications/${selectedId}`,
            "PATCH",
            payload,
          );
        }
        return;
      }

      if (activeForm === "document") {
        setSaving(true);
        try {
          const created = await request(`/api/v1/admission/applications/${selectedId}/documents`, {
            method: "POST",
            body: JSON.stringify({
              document_type: value("document_type"),
              document_name: value("document_name"),
            }),
          });
          let uploadError = "";
          const file = data.get("document_file");
          if (file instanceof File && file.size > 0) {
            const createdId =
              created && typeof created === "object" && "id" in created
                ? stringValue((created as { id: unknown }).id)
                : "";
            if (!createdId) {
              uploadError = "Checklist item was created, but the document ID was not returned; the file was not uploaded.";
            } else {
              try {
                const uploadData = new FormData();
                uploadData.append("file", file);
                const uploaded = await request("/api/v1/documents/upload", {
                  method: "POST",
                  body: uploadData,
                });
                if (!uploaded || typeof uploaded !== "object" || !("storage_key" in uploaded)) {
                  throw new Error("The upload response did not contain a storage key.");
                }
                await request(`/api/v1/admission/applications/${selectedId}/documents/${createdId}`, {
                  method: "PATCH",
                  body: JSON.stringify({
                    storage_key: stringValue((uploaded as { storage_key: unknown }).storage_key),
                    status: "received",
                    rejection_reason: null,
                  }),
                });
              } catch (caught) {
                uploadError = `Checklist item was saved, but the file upload failed: ${caught instanceof Error ? caught.message : "Unknown upload error."}`;
              }
            }
          }
          setActiveForm(null);
          setError(uploadError);
          await refreshData();
        } finally {
          setSaving(false);
        }
        return;
      }

      if (activeForm === "assessment") {
        const scheduledAt = value("scheduled_at");
        await perform(`/api/v1/admission/applications/${selectedId}/assessments`, "POST", {
          assessment_type: value("assessment_type"),
          scheduled_at: new Date(scheduledAt).toISOString(),
          location: value("location") || null,
        });
        return;
      }

      if (activeForm === "assessment-result") {
        await perform(
          `/api/v1/admission/applications/${selectedId}/assessments/${value("assessment_id")}`,
          "PATCH",
          {
            status: value("status"),
            result_data: objectFromJson(data.get("result_data"), "Assessment result"),
            notes: value("notes") || null,
          },
        );
        return;
      }

      if (activeForm === "decision") {
        await perform(`/api/v1/admission/applications/${selectedId}/decision`, "POST", {
          decision: value("decision"),
          reason: value("reason") || null,
        });
        return;
      }

      if (activeForm === "offer") {
        const expiresAt = value("expires_at");
        await perform(`/api/v1/admission/applications/${selectedId}/offer`, "POST", {
          expires_at: expiresAt ? new Date(expiresAt).toISOString() : null,
          terms: objectFromJson(data.get("terms"), "Offer terms"),
        });
        return;
      }

      if (activeForm === "enrollment") {
        await perform(`/api/v1/admission/applications/${selectedId}/convert`, "POST", {
          class_id: value("class_id"),
          section_id: value("section_id"),
          admission_number: value("admission_number"),
        });
      }
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "The form could not be submitted.");
    }
  }

  async function updateDocument(document: Row, status: string) {
    const reason =
      status === "rejected" ? window.prompt("Why was this document rejected?") : null;
    if (status === "rejected" && !reason?.trim()) return;
    setSaving(true);
    setError("");
    try {
      await request(
        `/api/v1/admission/applications/${selectedId}/documents/${stringValue(document.id)}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            storage_key: document.storage_key ?? null,
            status,
            rejection_reason: reason,
          }),
        },
      );
      await refreshData();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Document status could not be updated.");
    } finally {
      setSaving(false);
    }
  }

  async function respondToOffer(status: "accepted" | "declined") {
    if (!selectedId) return;
    setSaving(true);
    setError("");
    try {
      await request(`/api/v1/admission/applications/${selectedId}/offer-response`, {
        method: "POST",
        body: JSON.stringify({ status }),
      });
      await refreshData();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Offer response could not be saved.");
    } finally {
      setSaving(false);
    }
  }

  const filteredSections = selectedApplication
    ? sections.filter((section) => section.class_id === (enrollmentClassId || selectedApplication.desired_class_id) || !(enrollmentClassId || selectedApplication.desired_class_id))
    : sections;
  const selectedEnquiry = enquiries.find((enquiry) => enquiry.id === selectedApplication?.enquiry_id);

  return (
    <section>
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700">
            <span>School portal</span><span className="text-slate-300">/</span><span>Admissions</span>
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950">Admissions</h1>
          <p className="mt-1.5 text-sm text-slate-500">Track enquiries and guide applications through review, offer, and enrollment.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {canEnquiries ? (
            <button onClick={() => openForm("enquiry")} className="h-10 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-700 hover:bg-slate-50">
              New enquiry
            </button>
          ) : null}
          {canApplications ? (
            <button onClick={() => openForm("application")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">
              New application
            </button>
          ) : null}
        </div>
      </div>

      {error ? <div role="alert" className="mb-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</div> : null}

      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        {[
          ["Applications", applications.length, "bg-blue-50 text-blue-700"],
          ["In review", applications.filter((item) => ["submitted", "under_review", "assessment"].includes(item.status)).length, "bg-amber-50 text-amber-700"],
          ["Enquiries", enquiries.length, "bg-violet-50 text-violet-700"],
        ].map(([label, amount, tone]) => (
          <div key={String(label)} className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">{label}</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{loading ? "—" : amount}</p>
            <span className={`mt-2 inline-flex rounded-full px-2 py-1 text-[9px] font-semibold ${tone}`}>School admissions</span>
          </div>
        ))}
      </div>

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(360px,0.85fr)]">
        <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
          <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
            <div className="flex gap-1 rounded-xl bg-slate-100 p-1">
              {canApplications ? (
                <button onClick={() => setTab("applications")} className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === "applications" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"}`}>
                  Applications <span className="ml-1 text-[10px] text-slate-400">{applications.length}</span>
                </button>
              ) : null}
              {canEnquiries ? (
                <button onClick={() => setTab("enquiries")} className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === "enquiries" ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"}`}>
                  Enquiries <span className="ml-1 text-[10px] text-slate-400">{enquiries.length}</span>
                </button>
              ) : null}
            </div>
            <label>
              <span className="sr-only">Search admissions</span>
              <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search name, phone, status" className={`${inputClass} sm:w-64`} />
            </label>
          </div>

          {loading ? (
            <div className="space-y-3 p-5">{[1, 2, 3].map((item) => <div key={item} className="h-14 animate-pulse rounded-xl bg-slate-50" />)}</div>
          ) : tab === "applications" ? (
            visibleApplications.length ? (
              <div className="divide-y divide-slate-100">
                {visibleApplications.map((application) => (
                  <button
                    key={application.id}
                    onClick={() => { setSelectedId(application.id); setActiveForm(null); setEnrollmentClassId(""); setActiveAssessmentId(""); }}
                    className={`flex w-full items-center gap-3 px-4 py-3.5 text-left transition hover:bg-slate-50 ${selectedId === application.id ? "bg-blue-50/60" : ""}`}
                  >
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-xs font-bold text-blue-700">
                      {application.applicant_name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase()}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className="truncate text-sm font-semibold text-slate-800">{application.applicant_name}</span>
                        <StatusBadge value={application.status} />
                        {application.duplicate_warning ? <span className="rounded-full bg-amber-100 px-2 py-1 text-[9px] font-semibold text-amber-800">Possible duplicate</span> : null}
                      </span>
                      <span className="mt-1 block truncate text-[10px] text-slate-500">{application.application_number} · Guardian {application.guardian_name} · {application.guardian_phone}</span>
                    </span>
                    <span className="hidden text-[10px] text-slate-400 sm:block">{prettyDate(application.created_at)}</span>
                    <span aria-hidden="true" className="text-slate-300">›</span>
                  </button>
                ))}
              </div>
            ) : (
              <div className="px-6 py-14 text-center">
                <h2 className="text-sm font-bold text-slate-800">{search ? "No matching applications" : "No applications yet"}</h2>
                <p className="mt-1 text-xs text-slate-500">{search ? "Try another search." : "Create an application to begin the admission workflow."}</p>
              </div>
            )
          ) : visibleEnquiries.length ? (
            <div className="divide-y divide-slate-100">
              {visibleEnquiries.map((enquiry) => (
                <article key={enquiry.id} className="flex items-center gap-3 px-4 py-3.5">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-50 text-xs font-bold text-violet-700">
                    {enquiry.applicant_name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase()}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-semibold text-slate-800">{enquiry.applicant_name}</span>
                    <span className="mt-1 block truncate text-[10px] text-slate-500">Guardian {enquiry.guardian_name} · {enquiry.guardian_phone}</span>
                  </span>
                  <StatusBadge value={enquiry.status} />
                  {canApplications ? (
                    <button onClick={() => openForm("application")} className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-[10px] font-semibold text-blue-700 hover:bg-blue-50">
                      Start application
                    </button>
                  ) : null}
                </article>
              ))}
            </div>
          ) : (
            <div className="px-6 py-14 text-center">
              <h2 className="text-sm font-bold text-slate-800">{search ? "No matching enquiries" : "No enquiries yet"}</h2>
              <p className="mt-1 text-xs text-slate-500">{search ? "Try another search." : "Capture an enquiry to keep prospective students organized."}</p>
            </div>
          )}
        </div>

        {selectedApplication ? (
          <aside className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
            <div className="border-b border-slate-100 bg-slate-50/70 p-4">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">{selectedApplication.application_number}</p>
                  <h2 className="mt-1 text-lg font-bold text-slate-900">{selectedApplication.applicant_name}</h2>
                  <p className="mt-1 text-xs text-slate-500">{selectedApplication.guardian_name} · {selectedApplication.guardian_phone}</p>
                </div>
                <button onClick={() => { setSelectedId(""); setActiveForm(null); }} aria-label="Close application details" className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-white">×</button>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <StatusBadge value={selectedApplication.status} />
                {selectedApplication.duplicate_warning ? <span className="text-[10px] font-semibold text-amber-700">Possible duplicate match</span> : null}
              </div>
            </div>

            <div className="max-h-[75vh] space-y-4 overflow-y-auto p-4">
              {detailErrors.map((message) => <p key={message} role="status" className="rounded-lg bg-amber-50 px-3 py-2 text-[10px] text-amber-800">{message}</p>)}
              {canApplications && ["draft", "submitted"].includes(selectedApplication.status) ? (
                <button onClick={() => openForm("edit-application")} className="text-xs font-semibold text-blue-700 hover:underline">Edit application details</button>
              ) : null}

              <div className="grid grid-cols-2 gap-3 rounded-xl border border-slate-100 p-3">
                <div><p className="text-[9px] uppercase tracking-wide text-slate-400">Guardian email</p><p className="mt-1 break-all text-xs font-medium text-slate-700">{selectedApplication.guardian_email || "Not provided"}</p></div>
                <div><p className="text-[9px] uppercase tracking-wide text-slate-400">Created</p><p className="mt-1 text-xs font-medium text-slate-700">{prettyDate(selectedApplication.created_at)}</p></div>
                {selectedEnquiry ? <div className="col-span-2"><p className="text-[9px] uppercase tracking-wide text-slate-400">Linked enquiry</p><p className="mt-1 text-xs font-medium text-slate-700">{selectedEnquiry.applicant_name}</p></div> : null}
              </div>

              {canApplications ? (
                <section className="rounded-xl border border-slate-100 p-3">
                  <h3 className="text-xs font-bold text-slate-800">Application workflow</h3>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {selectedApplication.status === "draft" ? (
                      <button disabled={saving} onClick={() => void perform(`/api/v1/admission/applications/${selectedId}/status`, "POST", { status: "submitted" })} className="rounded-lg bg-blue-600 px-3 py-2 text-[10px] font-semibold text-white disabled:opacity-50">Submit application</button>
                    ) : null}
                    {selectedApplication.status === "submitted" ? (
                      <button disabled={saving} onClick={() => void perform(`/api/v1/admission/applications/${selectedId}/status`, "POST", { status: "under_review" })} className="rounded-lg bg-blue-600 px-3 py-2 text-[10px] font-semibold text-white disabled:opacity-50">Start review</button>
                    ) : null}
                    {["draft", "submitted", "under_review", "assessment"].includes(selectedApplication.status) ? (
                      <button disabled={saving} onClick={() => {
                        const reason = window.prompt("Reason for withdrawing this application:");
                        if (reason?.trim()) void perform(`/api/v1/admission/applications/${selectedId}/status`, "POST", { status: "withdrawn", reason });
                      }} className="rounded-lg border border-slate-200 px-3 py-2 text-[10px] font-semibold text-slate-600 disabled:opacity-50">Withdraw</button>
                    ) : null}
                    {["under_review", "assessment"].includes(selectedApplication.status) && canDecisions ? (
                      <button onClick={() => openForm("decision")} className="rounded-lg border border-slate-200 px-3 py-2 text-[10px] font-semibold text-slate-700 hover:bg-slate-50">Record decision</button>
                    ) : null}
                  </div>
                </section>
              ) : null}

              {canDocuments ? (
                <section className="rounded-xl border border-slate-100 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-xs font-bold text-slate-800">Document checklist</h3>
                    <button onClick={() => openForm("document")} className="text-[10px] font-semibold text-blue-700 hover:underline">Add document</button>
                  </div>
                  {details.documents.length ? (
                    <div className="mt-2 divide-y divide-slate-100">
                      {details.documents.map((document) => (
                        <div key={stringValue(document.id)} className="py-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="min-w-0">
                              <span className="block truncate text-[11px] font-semibold text-slate-700">{stringValue(document.document_name)}</span>
                              <span className="text-[9px] text-slate-400">{labelFor(document.document_type)}{document.storage_key ? " · File attached" : ""}</span>
                            </span>
                            <StatusBadge value={document.status} />
                          </div>
                          {["required", "received"].includes(stringValue(document.status)) ? (
                            <div className="mt-2 flex gap-2">
                              {document.status === "received" ? <button disabled={saving} onClick={() => void updateDocument(document, "verified")} className="text-[9px] font-semibold text-emerald-700 disabled:opacity-50">Mark verified</button> : null}
                              <button disabled={saving} onClick={() => void updateDocument(document, document.status === "required" ? "received" : "required")} className="text-[9px] font-semibold text-slate-500 disabled:opacity-50">{document.status === "required" ? "Mark received" : "Mark required"}</button>
                              <button disabled={saving} onClick={() => void updateDocument(document, "rejected")} className="text-[9px] font-semibold text-red-600 disabled:opacity-50">Reject</button>
                            </div>
                          ) : null}
                          {document.rejection_reason ? <p className="mt-1 text-[9px] text-red-600">{stringValue(document.rejection_reason)}</p> : null}
                        </div>
                      ))}
                    </div>
                  ) : <p className="mt-2 text-[10px] text-slate-500">No checklist items added.</p>}
                </section>
              ) : null}

              {canAssessments ? (
                <section className="rounded-xl border border-slate-100 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-xs font-bold text-slate-800">Assessments</h3>
                    {["under_review", "assessment"].includes(selectedApplication.status) ? <button onClick={() => openForm("assessment")} className="text-[10px] font-semibold text-blue-700 hover:underline">Schedule</button> : null}
                  </div>
                  {details.assessments.length ? (
                    <div className="mt-2 divide-y divide-slate-100">
                      {details.assessments.map((assessment) => (
                        <div key={stringValue(assessment.id)} className="flex items-center gap-2 py-2">
                          <span className="min-w-0 flex-1">
                            <span className="block text-[11px] font-semibold text-slate-700">{stringValue(assessment.assessment_type)}</span>
                            <span className="text-[9px] text-slate-400">{prettyDate(assessment.scheduled_at)} · {stringValue(assessment.location) || "Location not set"}</span>
                          </span>
                          <StatusBadge value={assessment.status} />
                          {assessment.status === "scheduled" ? <button onClick={() => { setActiveAssessmentId(stringValue(assessment.id)); setActiveForm("assessment-result"); setFormError(""); }} className="text-[9px] font-semibold text-blue-700 hover:underline">Record result</button> : null}
                        </div>
                      ))}
                    </div>
                  ) : <p className="mt-2 text-[10px] text-slate-500">No assessments scheduled.</p>}
                  {activeForm === "assessment-result" ? (
                    <form onSubmit={submitForm} className="mt-3 grid gap-2 border-t border-slate-100 pt-3">
                      <input name="assessment_id" type="hidden" value={activeAssessmentId} readOnly />
                      <select name="status" className={inputClass} required>
                        <option value="completed">Completed</option><option value="cancelled">Cancelled</option>
                      </select>
                      <textarea name="result_data" defaultValue="{}" aria-label="Assessment result data as JSON" className={`${inputClass} min-h-16 py-2 font-mono text-[10px]`} />
                      <input name="notes" placeholder="Notes" className={inputClass} />
                      <button disabled={saving} className="rounded-lg bg-blue-600 px-3 py-2 text-[10px] font-semibold text-white disabled:opacity-50">Save outcome</button>
                      {formError ? <p role="alert" className="text-[10px] text-red-600">{formError}</p> : null}
                    </form>
                  ) : null}
                </section>
              ) : null}

              {canDecisions || canOffers ? (
                <section className="rounded-xl border border-slate-100 p-3">
                  <h3 className="text-xs font-bold text-slate-800">Decision and offer</h3>
                  {details.decision ? (
                    <div className="mt-2 rounded-lg bg-slate-50 p-2.5">
                      <div className="flex items-center justify-between"><span className="text-[11px] font-semibold text-slate-700">{labelFor(details.decision.decision)}</span><StatusBadge value={details.decision.decision} /></div>
                      <p className="mt-1 text-[9px] text-slate-500">{stringValue(details.decision.reason) || "No decision notes"}</p>
                    </div>
                  ) : <p className="mt-2 text-[10px] text-slate-500">No decision recorded.</p>}
                  {details.offer ? (
                    <div className="mt-2 rounded-lg border border-slate-100 p-2.5">
                      <div className="flex items-center justify-between gap-2"><span className="text-[11px] font-semibold text-slate-700">{stringValue(details.offer.offer_number)}</span><StatusBadge value={details.offer.status} /></div>
                      <p className="mt-1 text-[9px] text-slate-500">Expires {prettyDate(details.offer.expires_at)}</p>
                      {details.offer.terms ? <pre className="mt-2 max-h-24 overflow-auto whitespace-pre-wrap break-words rounded bg-slate-50 p-2 text-[9px] text-slate-600">{JSON.stringify(details.offer.terms, null, 2)}</pre> : null}
                      {canOffers && details.offer.status === "issued" ? (
                        <div className="mt-2 flex gap-2">
                          <button disabled={saving} onClick={() => void respondToOffer("accepted")} className="rounded-lg bg-emerald-600 px-2.5 py-1.5 text-[9px] font-semibold text-white disabled:opacity-50">Record acceptance</button>
                          <button disabled={saving} onClick={() => void respondToOffer("declined")} className="rounded-lg border border-slate-200 px-2.5 py-1.5 text-[9px] font-semibold text-slate-600 disabled:opacity-50">Record decline</button>
                        </div>
                      ) : null}
                    </div>
                  ) : null}
                  {canOffers && details.decision?.decision === "offer" && !details.offer ? (
                    <button onClick={() => openForm("offer")} className="mt-2 rounded-lg border border-slate-200 px-3 py-2 text-[10px] font-semibold text-blue-700 hover:bg-blue-50">Issue offer</button>
                  ) : null}
                </section>
              ) : null}

              {canConvert && details.offer?.status === "accepted" && selectedApplication.status !== "enrolled" ? (
                <section className="rounded-xl border border-emerald-100 bg-emerald-50/40 p-3">
                  <h3 className="text-xs font-bold text-slate-800">Convert to enrollment</h3>
                  <p className="mt-1 text-[10px] text-slate-500">An accepted offer is required. The server validates the academic year, class, section and admission number.</p>
                  <button onClick={() => { setEnrollmentClassId(stringValue(selectedApplication.desired_class_id)); openForm("enrollment"); }} className="mt-3 rounded-lg bg-emerald-700 px-3 py-2 text-[10px] font-semibold text-white hover:bg-emerald-800">Create student and enrollment</button>
                </section>
              ) : null}

              {activeForm && activeForm !== "assessment-result" ? (
                <form onSubmit={submitForm} className="rounded-xl border border-blue-100 bg-blue-50/40 p-3">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h3 className="text-xs font-bold text-slate-800">{formTitle(activeForm)}</h3>
                    <button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} aria-label="Close form" className="text-lg leading-none text-slate-400 hover:text-slate-700">×</button>
                  </div>
                  <div className="grid gap-2.5">
                    {renderFormFields(activeForm, {
                      enquiries,
                      years,
                      classes,
                      sections: filteredSections,
                      selectedApplication,
                      canAcademic,
                      onEnrollmentClassChange: setEnrollmentClassId,
                    })}
                  </div>
                  {formError ? <p role="alert" className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-[10px] text-red-700">{formError}</p> : null}
                  <div className="mt-3 flex justify-end gap-2">
                    <button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} className="rounded-lg px-3 py-2 text-[10px] font-semibold text-slate-600 hover:bg-white">Cancel</button>
                    <button disabled={saving} className="rounded-lg bg-blue-600 px-3 py-2 text-[10px] font-semibold text-white disabled:opacity-50">{saving ? "Saving…" : "Save"}</button>
                  </div>
                </form>
              ) : null}
            </div>
          </aside>
        ) : null}
      </div>

      {activeForm && !selectedApplication ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <form onSubmit={submitForm} className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-7">
            <div className="mb-5 flex items-start justify-between gap-4">
              <div>
                <h2 className="text-lg font-bold text-slate-900">{formTitle(activeForm)}</h2>
                <p className="mt-1 text-xs text-slate-500">The server validates the record and its workflow state.</p>
              </div>
              <button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} aria-label="Close form" className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100">×</button>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              {renderFormFields(activeForm, {
                enquiries,
                years,
                classes,
                sections,
                selectedApplication: null,
                canAcademic,
                onEnrollmentClassChange: setEnrollmentClassId,
              })}
            </div>
            {formError ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{formError}</p> : null}
            <div className="mt-6 flex justify-end gap-2">
              <button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button>
              <button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">{saving ? "Saving…" : "Save"}</button>
            </div>
          </form>
        </div>
      ) : null}
    </section>
  );
}

function formTitle(form: ActiveForm): string {
  const titles: Partial<Record<NonNullable<ActiveForm>, string>> = {
    enquiry: "New admission enquiry",
    application: "Create application",
    "edit-application": "Edit application",
    document: "Add checklist document",
    assessment: "Schedule assessment",
    "assessment-result": "Record assessment outcome",
    decision: "Record admission decision",
    offer: "Issue admission offer",
    enrollment: "Convert accepted offer",
  };
  return form ? titles[form] || "Admission form" : "Admission form";
}

function renderFormFields(
  form: ActiveForm,
  data: {
    enquiries: Enquiry[];
    years: Option[];
    classes: Option[];
    sections: Option[];
    selectedApplication: Application | null;
    canAcademic: boolean;
    onEnrollmentClassChange: (classId: string) => void;
  },
) {
  const selected = data.selectedApplication;
  switch (form) {
    case "enquiry":
      return (
        <>
          <label className={labelClass}>Applicant name<input name="applicant_name" minLength={2} maxLength={200} required className={inputClass} /></label>
          <label className={labelClass}>Parent / guardian name<input name="guardian_name" minLength={2} maxLength={200} required className={inputClass} /></label>
          <label className={labelClass}>Guardian phone<input name="guardian_phone" minLength={5} maxLength={50} required className={inputClass} /></label>
          <label className={labelClass}>Guardian email<input name="guardian_email" type="email" className={inputClass} /></label>
          <label className={labelClass}>Academic year<select name="desired_academic_year_id" className={inputClass}><option value="">Not selected</option>{data.years.map((year) => <option key={year.id} value={year.id}>{year.name}</option>)}</select></label>
          <label className={labelClass}>Class<select name="desired_class_id" className={inputClass}><option value="">Not selected</option>{data.classes.map((schoolClass) => <option key={schoolClass.id} value={schoolClass.id}>{schoolClass.name}</option>)}</select></label>
          <label className={`${labelClass} sm:col-span-2`}>Notes<textarea name="notes" maxLength={4000} className={`${inputClass} min-h-20 py-2`} /></label>
        </>
      );
    case "application":
    case "edit-application":
      return (
        <>
          {form === "application" ? (
            <>
              <label className={labelClass}>Linked enquiry<select name="enquiry_id" className={inputClass}><option value="">No linked enquiry</option>{data.enquiries.map((enquiry) => <option key={enquiry.id} value={enquiry.id}>{enquiry.applicant_name} · {enquiry.guardian_phone}</option>)}</select></label>
              <label className={labelClass}>Academic year{data.years.length ? <select name="academic_year_id" required className={inputClass}><option value="">Choose year</option>{data.years.map((year) => <option key={year.id} value={year.id}>{year.name}</option>)}</select> : <input name="academic_year_id" required placeholder="Academic year ID" className={inputClass} />}</label>
            </>
          ) : null}
          <label className={labelClass}>Applicant name<input name="applicant_name" defaultValue={selected?.applicant_name} minLength={2} maxLength={200} required className={inputClass} /></label>
          <label className={labelClass}>Date of birth<input name="date_of_birth" type="date" defaultValue={stringValue(selected?.date_of_birth).slice(0, 10)} className={inputClass} /></label>
          <label className={labelClass}>Parent / guardian name<input name="guardian_name" defaultValue={selected?.guardian_name} minLength={2} maxLength={200} required className={inputClass} /></label>
          <label className={labelClass}>Guardian phone<input name="guardian_phone" defaultValue={selected?.guardian_phone} minLength={5} maxLength={50} required className={inputClass} /></label>
          <label className={labelClass}>Guardian email<input name="guardian_email" type="email" defaultValue={stringValue(selected?.guardian_email)} className={inputClass} /></label>
          <label className={labelClass}>Desired class{data.classes.length ? <select name="desired_class_id" defaultValue={stringValue(selected?.desired_class_id)} className={inputClass}><option value="">Not selected</option>{data.classes.map((schoolClass) => <option key={schoolClass.id} value={schoolClass.id}>{schoolClass.name}</option>)}</select> : <input name="desired_class_id" defaultValue={stringValue(selected?.desired_class_id)} placeholder="Optional class ID" className={inputClass} />}</label>
          <label className={`${labelClass} sm:col-span-2`}>Additional application details (JSON object)<textarea name="form_data" defaultValue={JSON.stringify(selected?.form_data || {}, null, 2)} className={`${inputClass} min-h-24 py-2 font-mono text-xs`} /></label>
          {!data.canAcademic && form === "application" ? <p className="text-[10px] text-amber-700 sm:col-span-2">Academic lookup permission is unavailable. Enter the academic year ID from your school administrator.</p> : null}
        </>
      );
    case "document":
      return (
        <>
          <label className={labelClass}>Document type<input name="document_type" minLength={2} maxLength={100} required placeholder="For example: birth certificate" className={inputClass} /></label>
          <label className={labelClass}>Checklist label<input name="document_name" minLength={2} maxLength={200} required placeholder="Document name" className={inputClass} /></label>
          <label className={`${labelClass} sm:col-span-2`}>Attach file (optional)<input name="document_file" type="file" accept=".pdf,.png,.jpg,.jpeg,.doc,.docx,.xlsx" className={`${inputClass} h-auto py-2`} /><span className="font-normal text-slate-500">The API validates allowed file extensions; the item is recorded as received after upload succeeds.</span></label>
        </>
      );
    case "assessment":
      return (
        <>
          <label className={labelClass}>Assessment type<input name="assessment_type" minLength={2} maxLength={100} required placeholder="Interview, entrance test…" className={inputClass} /></label>
          <label className={labelClass}>Scheduled date and time<input name="scheduled_at" type="datetime-local" required className={inputClass} /></label>
          <label className={`${labelClass} sm:col-span-2`}>Location<input name="location" maxLength={300} className={inputClass} /></label>
        </>
      );
    case "decision":
      return (
        <>
          <label className={`${labelClass} sm:col-span-2`}>Decision<select name="decision" required className={inputClass}><option value="offer">Offer admission</option><option value="waitlist">Waitlist</option><option value="reject">Reject</option></select></label>
          <label className={`${labelClass} sm:col-span-2`}>Reason / notes<textarea name="reason" maxLength={2000} className={`${inputClass} min-h-20 py-2`} /></label>
        </>
      );
    case "offer":
      return (
        <>
          <label className={labelClass}>Offer expiry (optional)<input name="expires_at" type="datetime-local" className={inputClass} /></label>
          <label className={`${labelClass} sm:col-span-2`}>Offer terms (JSON object)<textarea name="terms" defaultValue="{}" className={`${inputClass} min-h-24 py-2 font-mono text-xs`} /></label>
        </>
      );
    case "enrollment":
      return (
        <>
          <label className={labelClass}>Class{data.classes.length ? <select name="class_id" required defaultValue={selected?.desired_class_id || ""} onChange={(event) => data.onEnrollmentClassChange(event.target.value)} className={inputClass}><option value="">Choose class</option>{data.classes.filter((item) => item.academic_year_id === selected?.academic_year_id).map((schoolClass) => <option key={schoolClass.id} value={schoolClass.id}>{schoolClass.name}</option>)}</select> : <input name="class_id" required placeholder="Class ID" onChange={(event) => data.onEnrollmentClassChange(event.target.value)} className={inputClass} />}</label>
          <label className={labelClass}>Section{data.sections.length ? <select name="section_id" required className={inputClass}><option value="">Choose section</option>{data.sections.map((section) => <option key={section.id} value={section.id}>{section.name}</option>)}</select> : <input name="section_id" required placeholder="Section ID" className={inputClass} />}</label>
          <label className={`${labelClass} sm:col-span-2`}>Admission number<input name="admission_number" minLength={1} maxLength={100} required className={inputClass} /></label>
        </>
      );
    default:
      return null;
  }
}
