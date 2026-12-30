"use client";

import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const inputClass =
  "h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-800 outline-none transition focus:border-blue-400 focus:ring-4 focus:ring-blue-50";
const labelClass = "grid gap-1.5 text-xs font-semibold text-slate-700";

type Row = Record<string, unknown>;
type CollectionKey =
  | "sessions"
  | "subjects"
  | "schedules"
  | "marks"
  | "results"
  | "reportCards"
  | "years"
  | "classes"
  | "sections"
  | "schoolSubjects"
  | "classrooms"
  | "students";
type ExamTab = "sessions" | "subjects" | "schedules" | "marks" | "results";
type ExamForm = "session" | "subject" | "schedule" | "marks" | "calculate-result" | null;

const emptyData: Record<CollectionKey, Row[]> = {
  sessions: [],
  subjects: [],
  schedules: [],
  marks: [],
  results: [],
  reportCards: [],
  years: [],
  classes: [],
  sections: [],
  schoolSubjects: [],
  classrooms: [],
  students: [],
};

function valueOf(value: unknown): string {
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

function prettify(value: unknown): string {
  return valueOf(value).replace(/_/g, " ").replace(/\b\w/g, (letter) => letter.toUpperCase()) || "—";
}

function optionLabel(option: Row): string {
  const name = valueOf(option.name) || [option.first_name, option.last_name].map(valueOf).filter(Boolean).join(" ");
  const code = valueOf(option.code) || valueOf(option.admission_number);
  return [name || "Record", code].filter(Boolean).join(" · ");
}

function StateBadge({ value }: { value: unknown }) {
  const status = valueOf(value).toLowerCase();
  const tone =
    ["approved", "published", "completed"].includes(status)
      ? "bg-emerald-50 text-emerald-700"
      : ["returned", "recheck", "cancelled"].includes(status)
        ? "bg-amber-50 text-amber-700"
        : status === "draft"
          ? "bg-slate-100 text-slate-600"
          : "bg-blue-50 text-blue-700";
  return <span className={`inline-flex rounded-full px-2.5 py-1 text-[10px] font-semibold ${tone}`}>{prettify(status)}</span>;
}

export default function ExaminationsWorkspace({
  permissions,
  refreshKey,
  onRefresh,
}: {
  permissions: string[];
  refreshKey: number;
  onRefresh: () => void;
}) {
  const router = useRouter();
  const canSessions = permissions.includes("examination.sessions.manage");
  const canSubjects = permissions.includes("examination.subjects.manage");
  const canSchedules = permissions.includes("examination.schedules.manage");
  const canMarks = permissions.includes("examination.marks.manage");
  const canReviewMarks = permissions.includes("examination.marks.approve");
  const canResults = permissions.includes("examination.results.manage");
  const canReviewResults = permissions.includes("examination.results.approve");
  const canPublishResults = permissions.includes("examination.results.publish");
  const canReportCards = permissions.includes("examination.report_cards.manage");
  const canRequestRecheck = permissions.includes("examination.recheck.request");
  const canAcademic = permissions.includes("school.academic.manage");
  const canStudents = permissions.includes("school.students.manage");

  const [tab, setTab] = useState<ExamTab>(
    canSessions ? "sessions" : canSubjects ? "subjects" : canSchedules ? "schedules" : canMarks ? "marks" : "results",
  );
  const [data, setData] = useState<Record<CollectionKey, Row[]>>(emptyData);
  const [errors, setErrors] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeForm, setActiveForm] = useState<ExamForm>(null);
  const [formError, setFormError] = useState("");
  const [selectedYearId, setSelectedYearId] = useState("");
  const [academicTerms, setAcademicTerms] = useState<Row[]>([]);
  const [subjectClassId, setSubjectClassId] = useState("");
  const [editingMarks, setEditingMarks] = useState<Row | null>(null);
  const [search, setSearch] = useState("");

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
    const endpoints: { key: CollectionKey; path: string; allowed: boolean }[] = [
      { key: "sessions", path: "/api/v1/examination/sessions", allowed: canSessions },
      { key: "subjects", path: "/api/v1/examination/subjects", allowed: canSubjects },
      { key: "schedules", path: "/api/v1/examination/schedules", allowed: canSchedules },
      { key: "marks", path: "/api/v1/examination/marks", allowed: canMarks },
      { key: "results", path: "/api/v1/examination/results", allowed: canResults },
      { key: "reportCards", path: "/api/v1/examination/report-cards", allowed: canReportCards },
      { key: "years", path: "/api/v1/school/academic-years", allowed: canAcademic },
      { key: "classes", path: "/api/v1/school/classes", allowed: canAcademic },
      { key: "sections", path: "/api/v1/school/sections", allowed: canAcademic },
      { key: "schoolSubjects", path: "/api/v1/school/subjects", allowed: canAcademic },
      { key: "classrooms", path: "/api/v1/school/classrooms", allowed: canAcademic },
      { key: "students", path: "/api/v1/school/students", allowed: canStudents },
    ];

    async function load() {
      setLoading(true);
      setErrors([]);
      await Promise.all(
        endpoints.filter((endpoint) => endpoint.allowed).map(async ({ key, path }) => {
          try {
            const result = await request(path);
            if (!Array.isArray(result)) throw new Error("The server returned an unexpected records format.");
            if (!cancelled) setData((current) => ({ ...current, [key]: result as Row[] }));
          } catch (caught) {
            if (!cancelled) {
              const label = key.replace(/([A-Z])/g, " $1").toLowerCase();
              setErrors((current) => [...current, `${label}: ${caught instanceof Error ? caught.message : "Could not load."}`]);
            }
          }
        }),
      );
      if (!cancelled) setLoading(false);
    }

    void load();
    return () => {
      cancelled = true;
    };
  }, [
    canAcademic,
    canMarks,
    canReportCards,
    canResults,
    canSchedules,
    canSessions,
    canStudents,
    canSubjects,
    refreshKey,
    request,
  ]);

  useEffect(() => {
    let cancelled = false;
    async function loadTerms() {
      if (!canAcademic || !selectedYearId) {
        setAcademicTerms([]);
        return;
      }
      try {
        const terms = await request(`/api/v1/school/academic-years/${selectedYearId}/terms`);
        if (!cancelled && Array.isArray(terms)) setAcademicTerms(terms as Row[]);
      } catch (caught) {
        if (!cancelled) setFormError(caught instanceof Error ? caught.message : "Academic terms could not be loaded.");
      }
    }
    void loadTerms();
    return () => {
      cancelled = true;
    };
  }, [canAcademic, request, selectedYearId]);

  const visibleData = useMemo(() => {
    const rows = data[tab];
    const query = search.trim().toLowerCase();
    if (!query) return rows;
    return rows.filter((row) => Object.values(row).some((item) => valueOf(item).toLowerCase().includes(query)));
  }, [data, search, tab]);

  const tabs: { key: ExamTab; label: string; allowed: boolean }[] = [
    { key: "sessions", label: "Exam sessions", allowed: canSessions },
    { key: "subjects", label: "Subjects", allowed: canSubjects },
    { key: "schedules", label: "Schedules", allowed: canSchedules },
    { key: "marks", label: "Marks", allowed: canMarks },
    { key: "results", label: "Results", allowed: canResults || canReportCards },
  ];

  function openForm(form: ExamForm, marks: Row | null = null) {
    setFormError("");
    setEditingMarks(marks);
    setActiveForm(form);
    if (form === "session") {
      setSelectedYearId("");
      setAcademicTerms([]);
    }
    if (form === "subject") setSubjectClassId("");
  }

  async function submitForm(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!activeForm) return;
    const values = new FormData(event.currentTarget);
    const field = (name: string) => valueOf(values.get(name)).trim();
    let path = "";
    let method = "POST";
    let payload: Row = {};

    if (activeForm === "session") {
      path = "/api/v1/examination/sessions";
      payload = {
        academic_year_id: field("academic_year_id"),
        term_id: field("term_id") || null,
        name: field("name"),
        exam_type: field("exam_type"),
        start_date: field("start_date"),
        end_date: field("end_date"),
      };
    } else if (activeForm === "subject") {
      path = "/api/v1/examination/subjects";
      payload = {
        exam_session_id: field("exam_session_id"),
        class_id: field("class_id"),
        section_id: field("section_id"),
        subject_id: field("subject_id"),
        maximum_marks: Number(field("maximum_marks")),
        passing_marks: Number(field("passing_marks")),
        weightage: Number(field("weightage") || "100"),
      };
    } else if (activeForm === "schedule") {
      path = "/api/v1/examination/schedules";
      payload = {
        exam_subject_id: field("exam_subject_id"),
        exam_date: field("exam_date"),
        start_time: new Date(field("start_time")).toISOString(),
        end_time: new Date(field("end_time")).toISOString(),
        classroom_id: field("classroom_id") || null,
      };
    } else if (activeForm === "marks" && editingMarks) {
      path = `/api/v1/examination/marks/${valueOf(editingMarks.id)}`;
      method = "PATCH";
      payload = { marks_obtained: field("marks_obtained") === "" ? null : Number(field("marks_obtained")) };
    } else if (activeForm === "marks") {
      path = "/api/v1/examination/marks";
      payload = {
        exam_subject_id: field("exam_subject_id"),
        student_id: field("student_id"),
        marks_obtained: field("marks_obtained") === "" ? null : Number(field("marks_obtained")),
      };
    } else if (activeForm === "calculate-result") {
      path = `/api/v1/examination/sessions/${field("exam_session_id")}/students/${field("student_id")}/calculate`;
    }

    setSaving(true);
    setFormError("");
    try {
      await request(path, { method, ...(activeForm === "calculate-result" ? {} : { body: JSON.stringify(payload) }) });
      setActiveForm(null);
      setEditingMarks(null);
      onRefresh();
    } catch (caught) {
      setFormError(caught instanceof Error ? caught.message : "The action could not be completed.");
    } finally {
      setSaving(false);
    }
  }

  async function runAction(path: string, payload?: Row) {
    setSaving(true);
    setFormError("");
    setErrors([]);
    try {
      await request(path, { method: "POST", ...(payload ? { body: JSON.stringify(payload) } : {}) });
      onRefresh();
    } catch (caught) {
      setErrors([caught instanceof Error ? caught.message : "The action could not be completed."]);
    } finally {
      setSaving(false);
    }
  }

  function relatedName(collection: Row[], id: unknown): string {
    const row = collection.find((item) => valueOf(item.id) === valueOf(id));
    return row ? optionLabel(row) : valueOf(id) || "—";
  }

  function renderOptions(collection: Row[], emptyLabel: string) {
    return (
      <>
        <option value="">{emptyLabel}</option>
        {collection.map((item) => <option key={valueOf(item.id)} value={valueOf(item.id)}>{optionLabel(item)}</option>)}
      </>
    );
  }

  function renderIdOrSelect(
    name: string,
    label: string,
    collection: Row[],
    allowed: boolean,
    required = true,
  ) {
    return (
      <label className={labelClass}>{label}
        {allowed && collection.length ? (
          <select name={name} required={required} className={inputClass}>{renderOptions(collection, `Choose ${label.toLowerCase()}`)}</select>
        ) : (
          <input name={name} required={required} placeholder={`${label} ID`} className={inputClass} />
        )}
      </label>
    );
  }

  function renderExamSubjectSelect(name: string) {
    return data.subjects.length ? (
      <label className={labelClass}>Exam subject
        <select name={name} required className={inputClass}>
          <option value="">Choose exam subject</option>
          {data.subjects.map((item) => {
            const subjectName = relatedName(data.schoolSubjects, item.subject_id);
            const className = relatedName(data.classes, item.class_id);
            const sectionName = relatedName(data.sections, item.section_id);
            return <option key={valueOf(item.id)} value={valueOf(item.id)}>{subjectName} · {className} / {sectionName}</option>;
          })}
        </select>
      </label>
    ) : (
      <label className={labelClass}>Exam subject<input name={name} required placeholder="Exam subject ID" className={inputClass} /></label>
    );
  }

  const titleByForm: Record<Exclude<ExamForm, null>, string> = {
    session: "Create exam session",
    subject: "Add subject to session",
    schedule: "Schedule examination",
    marks: editingMarks ? "Edit marks" : "Enter student marks",
    "calculate-result": "Calculate student result",
  };

  return (
    <section>
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-700"><span>School portal</span><span className="text-slate-300">/</span><span>Examinations</span></div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-950">Examinations</h1>
          <p className="mt-1.5 text-sm text-slate-500">Set up sessions, schedule papers, manage marks, and move results through approval.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {canSessions && tab === "sessions" ? <button onClick={() => openForm("session")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">New session</button> : null}
          {canSubjects && tab === "subjects" ? <button onClick={() => openForm("subject")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">Add subject</button> : null}
          {canSchedules && tab === "schedules" ? <button onClick={() => openForm("schedule")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">Schedule paper</button> : null}
          {canMarks && tab === "marks" ? <button onClick={() => openForm("marks")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">Enter marks</button> : null}
          {canResults && tab === "results" ? <button onClick={() => openForm("calculate-result")} className="h-10 rounded-xl bg-blue-600 px-4 text-sm font-semibold text-white hover:bg-blue-700">Calculate result</button> : null}
          <button onClick={onRefresh} disabled={loading} className="h-10 rounded-xl border border-slate-200 bg-white px-4 text-sm font-semibold text-slate-600 hover:bg-slate-50 disabled:opacity-50">Refresh</button>
        </div>
      </div>

      <div className="mb-5 grid gap-3 sm:grid-cols-3">
        {[
          ["Sessions", data.sessions.length],
          ["Subjects configured", data.subjects.length],
          ["Marks awaiting review", data.marks.filter((mark) => mark.status === "submitted").length],
        ].map(([label, count]) => (
          <div key={String(label)} className="rounded-2xl border border-slate-200/80 bg-white p-4 shadow-sm">
            <p className="text-xs font-medium text-slate-500">{label}</p>
            <p className="mt-2 text-2xl font-bold text-slate-900">{loading || (label === "Sessions" && !canSessions) || (label === "Subjects configured" && !canSubjects) || (label === "Marks awaiting review" && !canMarks) ? "—" : count}</p>
            <span className="mt-2 inline-flex rounded-full bg-blue-50 px-2 py-1 text-[9px] font-semibold text-blue-700">Examination workspace</span>
          </div>
        ))}
      </div>

      {(errors.length > 0) ? (
        <div role="alert" className="mb-4 space-y-1 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-800">
          {errors.map((error) => <p key={error}>{error}</p>)}
        </div>
      ) : null}

      <div className="overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm">
        <div className="flex flex-col justify-between gap-3 border-b border-slate-100 p-4 sm:flex-row sm:items-center">
          <div className="flex flex-wrap gap-1 rounded-xl bg-slate-100 p-1">
            {tabs.filter((item) => item.allowed).map((item) => (
              <button key={item.key} onClick={() => setTab(item.key)} className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === item.key ? "bg-white text-slate-900 shadow-sm" : "text-slate-500"}`}>
                {item.label}
              </button>
            ))}
          </div>
          <label><span className="sr-only">Search examination records</span><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search records" className={`${inputClass} sm:w-64`} /></label>
        </div>

        {loading ? (
          <div className="space-y-3 p-5">{[1, 2, 3].map((item) => <div key={item} className="h-14 animate-pulse rounded-xl bg-slate-50" />)}</div>
        ) : tab === "sessions" ? (
          visibleData.length ? <div className="divide-y divide-slate-100">
            {visibleData.map((session) => <div key={valueOf(session.id)} className="flex flex-wrap items-center gap-3 px-5 py-4">
              <div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold text-slate-800">{valueOf(session.name)}</p><p className="mt-1 text-[10px] text-slate-500">{valueOf(session.exam_type)} · {valueOf(session.start_date)} – {valueOf(session.end_date)} · Year {relatedName(data.years, session.academic_year_id)}</p></div><StateBadge value={session.status} />
            </div>)}
          </div> : <EmptyState text="No exam sessions yet. Create a session to start configuring exams." />
        ) : tab === "subjects" ? (
          visibleData.length ? <div className="divide-y divide-slate-100">
            {visibleData.map((subject) => <div key={valueOf(subject.id)} className="flex flex-wrap items-center gap-3 px-5 py-4">
              <div className="min-w-0 flex-1"><p className="text-sm font-semibold text-slate-800">{relatedName(data.schoolSubjects, subject.subject_id)}</p><p className="mt-1 text-[10px] text-slate-500">{relatedName(data.sessions, subject.exam_session_id)} · {relatedName(data.classes, subject.class_id)} / {relatedName(data.sections, subject.section_id)}</p></div><span className="text-xs font-semibold text-slate-700">{valueOf(subject.maximum_marks)} max · {valueOf(subject.passing_marks)} to pass</span>
            </div>)}
          </div> : <EmptyState text="No subjects are configured for an exam session yet." />
        ) : tab === "schedules" ? (
          visibleData.length ? <div className="divide-y divide-slate-100">
            {visibleData.map((schedule) => {
              const examSubject = data.subjects.find((item) => valueOf(item.id) === valueOf(schedule.exam_subject_id));
              return <div key={valueOf(schedule.id)} className="flex flex-wrap items-center gap-3 px-5 py-4">
                <div className="min-w-0 flex-1"><p className="text-sm font-semibold text-slate-800">{examSubject ? relatedName(data.schoolSubjects, examSubject.subject_id) : valueOf(schedule.exam_subject_id)}</p><p className="mt-1 text-[10px] text-slate-500">{valueOf(schedule.exam_date)} · {valueOf(schedule.start_time)} – {valueOf(schedule.end_time)} · {examSubject ? relatedName(data.classes, examSubject.class_id) : ""}</p></div><StateBadge value={schedule.published ? "published" : "scheduled"} />
              </div>;
            })}
          </div> : <EmptyState text="No papers have been scheduled." />
        ) : tab === "marks" ? (
          visibleData.length ? <div className="divide-y divide-slate-100">
            {visibleData.map((mark) => {
              const examSubject = data.subjects.find((item) => valueOf(item.id) === valueOf(mark.exam_subject_id));
              return <div key={valueOf(mark.id)} className="flex flex-wrap items-center gap-3 px-5 py-4">
                <div className="min-w-0 flex-1"><p className="text-sm font-semibold text-slate-800">{relatedName(data.students, mark.student_id)}</p><p className="mt-1 text-[10px] text-slate-500">{examSubject ? relatedName(data.schoolSubjects, examSubject.subject_id) : valueOf(mark.exam_subject_id)} · {valueOf(mark.marks_obtained) || "Not entered"}{examSubject ? ` / ${valueOf(examSubject.maximum_marks)}` : ""}</p>{mark.review_reason ? <p className="mt-1 text-[10px] text-amber-700">{valueOf(mark.review_reason)}</p> : null}</div>
                <StateBadge value={mark.status} />
                <div className="flex flex-wrap gap-2">
                  {canMarks && ["draft", "returned"].includes(valueOf(mark.status)) ? <button disabled={saving} onClick={() => openForm("marks", mark)} className="text-[10px] font-semibold text-blue-700 hover:underline">Edit</button> : null}
                  {canMarks && ["draft", "returned"].includes(valueOf(mark.status)) && mark.marks_obtained !== null && mark.marks_obtained !== undefined ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/marks/${valueOf(mark.id)}/submit`)} className="text-[10px] font-semibold text-blue-700 hover:underline">Submit</button> : null}
                  {canReviewMarks && mark.status === "submitted" ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/marks/${valueOf(mark.id)}/approve`, {})} className="text-[10px] font-semibold text-emerald-700 hover:underline">Approve</button> : null}
                  {canReviewMarks && mark.status === "submitted" ? <button disabled={saving} onClick={() => { const reason = window.prompt("Reason for returning these marks:"); if (reason?.trim()) void runAction(`/api/v1/examination/marks/${valueOf(mark.id)}/return`, { reason }); }} className="text-[10px] font-semibold text-amber-700 hover:underline">Return</button> : null}
                </div>
              </div>;
            })}
          </div> : <EmptyState text="No marks are recorded yet." />
        ) : (
          visibleData.length ? <div className="divide-y divide-slate-100">
            {visibleData.map((result) => <div key={valueOf(result.id)} className="flex flex-wrap items-center gap-3 px-5 py-4">
              <div className="min-w-0 flex-1"><p className="text-sm font-semibold text-slate-800">{relatedName(data.students, result.student_id)}</p><p className="mt-1 text-[10px] text-slate-500">{relatedName(data.sessions, result.exam_session_id)} · {valueOf(result.obtained_marks)} / {valueOf(result.total_marks)} · {valueOf(result.percentage)}% · Grade {valueOf(result.grade) || "—"}</p></div>
              <StateBadge value={result.status} />
              <div className="flex flex-wrap gap-2">
                {canReviewResults && ["calculated", "recheck"].includes(valueOf(result.status)) ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/results/${valueOf(result.id)}/approve`)} className="text-[10px] font-semibold text-emerald-700 hover:underline">Approve</button> : null}
                {canReviewResults && ["calculated", "recheck"].includes(valueOf(result.status)) ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/results/${valueOf(result.id)}/return`)} className="text-[10px] font-semibold text-amber-700 hover:underline">Return</button> : null}
                {canReportCards && result.status === "approved" && !data.reportCards.some((card) => valueOf(card.exam_result_id) === valueOf(result.id)) ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/results/${valueOf(result.id)}/report-card`)} className="text-[10px] font-semibold text-blue-700 hover:underline">Generate report card</button> : null}
                {canPublishResults && result.status === "approved" && data.reportCards.some((card) => valueOf(card.exam_result_id) === valueOf(result.id)) ? <button disabled={saving} onClick={() => void runAction(`/api/v1/examination/results/${valueOf(result.id)}/publish`)} className="text-[10px] font-semibold text-blue-700 hover:underline">Publish</button> : null}
                {canRequestRecheck && result.status === "published" ? <button disabled={saving} onClick={() => { const reason = window.prompt("Reason for requesting a recheck:"); if (reason?.trim()) void runAction(`/api/v1/examination/results/${valueOf(result.id)}/recheck`, { reason }); }} className="text-[10px] font-semibold text-amber-700 hover:underline">Request recheck</button> : null}
              </div>
            </div>)}
          </div> : <EmptyState text={canResults ? "No calculated results are available yet." : "This role can view report-card records but cannot list or review examination results."} />
        )}

        {tab === "results" && canReportCards ? (
          <div className="border-t border-slate-100 px-5 py-3"><p className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Generated report cards</p><p className="mt-1 text-xs text-slate-600">{data.reportCards.length} report card{data.reportCards.length === 1 ? "" : "s"}{data.reportCards.length ? ` · Latest ${valueOf(data.reportCards[0].card_number)}` : ""}</p></div>
        ) : null}
      </div>

      {activeForm ? (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-sm">
          <form onSubmit={submitForm} onChange={(event) => {
            const target = event.target;
            if (!(target instanceof HTMLInputElement || target instanceof HTMLSelectElement)) return;
            if (target.name === "academic_year_id") setSelectedYearId(target.value);
            if (target.name === "class_id") setSubjectClassId(target.value);
          }} className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-7">
            <div className="mb-5 flex items-start justify-between gap-4"><div><h2 className="text-lg font-bold text-slate-900">{titleByForm[activeForm]}</h2><p className="mt-1 text-xs text-slate-500">The server validates tenant ownership and workflow rules.</p></div><button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} aria-label="Close dialog" className="rounded-lg px-2 py-1 text-xl leading-none text-slate-400 hover:bg-slate-100">×</button></div>
            <div className="grid gap-4 sm:grid-cols-2">
              {activeForm === "session" ? (
                <>
                  {renderIdOrSelect("academic_year_id", "Academic year", data.years, canAcademic)}
                  <label className={labelClass}>Term
                    {canAcademic ? <select name="term_id" className={inputClass}><option value="">No term</option>{academicTerms.map((term) => <option key={valueOf(term.id)} value={valueOf(term.id)}>{optionLabel(term)}</option>)}</select> : <input name="term_id" placeholder="Optional term ID" className={inputClass} />}</label>
                  <label className={labelClass}>Session name<input name="name" minLength={2} maxLength={200} required className={inputClass} /></label>
                  <label className={labelClass}>Exam type<input name="exam_type" minLength={2} maxLength={100} required placeholder="Mid-term, final…" className={inputClass} /></label>
                  <label className={labelClass}>Start date<input name="start_date" type="date" required className={inputClass} /></label>
                  <label className={labelClass}>End date<input name="end_date" type="date" required className={inputClass} /></label>
                </>
              ) : null}
              {activeForm === "subject" ? (
                <>
                  {renderIdOrSelect("exam_session_id", "Exam session", data.sessions, true)}
                  {renderIdOrSelect("class_id", "Class", data.classes, canAcademic)}
                  {renderIdOrSelect("section_id", "Section", subjectClassId ? data.sections.filter((section) => valueOf(section.class_id) === subjectClassId) : data.sections, canAcademic)}
                  {renderIdOrSelect("subject_id", "School subject", data.schoolSubjects, canAcademic)}
                  <label className={labelClass}>Maximum marks<input name="maximum_marks" type="number" min="0.01" step="0.01" required className={inputClass} /></label>
                  <label className={labelClass}>Passing marks<input name="passing_marks" type="number" min="0" step="0.01" required className={inputClass} /></label>
                  <label className={labelClass}>Weightage (%)<input name="weightage" type="number" min="0" step="0.01" defaultValue="100" required className={inputClass} /></label>
                </>
              ) : null}
              {activeForm === "schedule" ? (
                <>
                  {renderExamSubjectSelect("exam_subject_id")}
                  <label className={labelClass}>Exam date<input name="exam_date" type="date" required className={inputClass} /></label>
                  <label className={labelClass}>Start time<input name="start_time" type="datetime-local" required className={inputClass} /></label>
                  <label className={labelClass}>End time<input name="end_time" type="datetime-local" required className={inputClass} /></label>
                  <label className={labelClass}>Classroom
                    {canAcademic && data.classrooms.length ? <select name="classroom_id" className={inputClass}>{renderOptions(data.classrooms, "No classroom selected")}</select> : <input name="classroom_id" placeholder="Optional classroom ID" className={inputClass} />}</label>
                </>
              ) : null}
              {activeForm === "marks" ? (
                <>
                  {!editingMarks ? renderExamSubjectSelect("exam_subject_id") : <p className="text-xs text-slate-600 sm:col-span-2">{relatedName(data.schoolSubjects, data.subjects.find((subject) => valueOf(subject.id) === valueOf(editingMarks.exam_subject_id))?.subject_id)} · {relatedName(data.students, editingMarks.student_id)}</p>}
                  {!editingMarks ? renderIdOrSelect("student_id", "Student", data.students, canStudents) : null}
                  <label className={labelClass}>Marks obtained<input name="marks_obtained" type="number" min="0" step="0.01" defaultValue={valueOf(editingMarks?.marks_obtained)} placeholder="Enter score" className={inputClass} /></label>
                  <p className="text-[10px] font-normal text-slate-500 sm:col-span-2">Marks cannot exceed the subject maximum. A value is required before marks can be submitted for review.</p>
                </>
              ) : null}
              {activeForm === "calculate-result" ? (
                <>
                  {renderIdOrSelect("exam_session_id", "Exam session", data.sessions, true)}
                  {renderIdOrSelect("student_id", "Student", data.students, canStudents)}
                </>
              ) : null}
              {!canAcademic && ["session", "subject", "schedule"].includes(activeForm) ? <p className="text-[10px] text-amber-700 sm:col-span-2">Academic lookup permission is unavailable. Enter valid IDs supplied by your school administrator.</p> : null}
              {!canStudents && ["marks", "calculate-result"].includes(activeForm) ? <p className="text-[10px] text-amber-700 sm:col-span-2">Student lookup permission is unavailable. Enter the student ID supplied by your school administrator.</p> : null}
            </div>
            {formError ? <p role="alert" className="mt-4 rounded-lg bg-red-50 px-3 py-2 text-xs text-red-700">{formError}</p> : null}
            <div className="mt-6 flex justify-end gap-2"><button type="button" onClick={() => { setActiveForm(null); setFormError(""); }} className="h-10 rounded-lg px-4 text-sm font-semibold text-slate-600 hover:bg-slate-100">Cancel</button><button disabled={saving} className="h-10 rounded-lg bg-blue-600 px-5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60">{saving ? "Saving…" : "Save"}</button></div>
          </form>
        </div>
      ) : null}
    </section>
  );
}

function EmptyState({ text }: { text: string }) {
  return <div className="px-6 py-14 text-center"><h2 className="text-sm font-bold text-slate-800">Nothing here yet</h2><p className="mt-1 text-xs text-slate-500">{text}</p></div>;
}
