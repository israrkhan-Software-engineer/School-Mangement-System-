import { useEffect, useState } from "react";
import { useRouter } from "expo-router";
import {
  ActivityIndicator,
  Pressable,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import {
  getStoredValue,
  removeStoredValue,
} from "../utils/storage";

const apiUrl = process.env.EXPO_PUBLIC_API_URL || "http://localhost:8000";

type HomeContext = {
  full_name: string;
  email: string;
  school_name: string;
  role_code: string;
  role_name: string;
  permissions: string[];
};

type Section = {
  title: string;
  rows: Record<string, unknown>[];
};

function asObject(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function asRows(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value)
    ? value.map((item) => asObject(item))
    : [];
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  if (typeof value === "string" && value.includes("T")) {
    const date = new Date(value);
    if (!Number.isNaN(date.getTime())) return date.toLocaleDateString();
  }
  return String(value);
}

function recordTitle(row: Record<string, unknown>, fallback: string): string {
  const candidates = [
    "title",
    "name",
    "full_name",
    "subject_name",
    "applicant_name",
    "first_name",
  ];
  for (const key of candidates) {
    const value = row[key];
    if (typeof value === "string" && value.trim()) return value;
  }
  return fallback;
}

function recordDetails(row: Record<string, unknown>): [string, string][] {
  const candidates = [
    "status",
    "due_at",
    "start_time",
    "end_time",
    "weekday",
    "attendance_date",
    "exam_name",
    "class_name",
    "section_name",
    "admission_number",
    "employee_number",
  ];
  return candidates
    .filter((key) => row[key] !== undefined && row[key] !== null)
    .slice(0, 3)
    .map((key) => [key.replace(/_/g, " "), displayValue(row[key])]);
}

export default function HomeScreen() {
  const router = useRouter();
  const [home, setHome] = useState<HomeContext | null>(null);
  const [sections, setSections] = useState<Section[]>([]);
  const [summary, setSummary] = useState<[string, string, string][]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    load();
  }, [router]);

  async function load(isRefresh = false) {
    if (isRefresh) setRefreshing(true);
    else setLoading(true);
    setError("");

    const token = await getStoredValue("sms_token");
    if (!token) {
      router.replace("/login");
      return;
    }

    const request = async (path: string) => {
      const response = await fetch(`${apiUrl}/api/v1${path}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.status === 401) {
        await removeStoredValue("sms_token");
        await removeStoredValue("sms_tenant_id");
        await removeStoredValue("sms_role_id");
        router.replace("/login");
        throw new Error("Your session has expired.");
      }
      if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(
          body && typeof body.detail === "string"
            ? body.detail
            : "Could not load this workspace.",
        );
      }
      return response.json();
    };

    try {
      const context = (await request("/mobile/home")) as HomeContext;
      setHome(context);

      if (context.role_code === "school_admin") {
        const entries = await Promise.all([
          request("/school/students").then((value) => ["Students", asRows(value)] as const).catch(() => ["Students", []] as const),
          request("/school/staff").then((value) => ["Staff", asRows(value)] as const).catch(() => ["Staff", []] as const),
          request("/school/classes").then((value) => ["Classes", asRows(value)] as const).catch(() => ["Classes", []] as const),
          request("/school/notices").then((value) => ["Notices", asRows(value)] as const).catch(() => ["Notices", []] as const),
        ]);
        setSummary(entries.map(([title, rows]) => [title, String(rows.length), title]));
        setSections(entries.map(([title, rows]) => ({ title, rows: rows.slice(0, 8) })));
      } else if (context.role_code === "teacher") {
        const data = asObject(await request("/teacher/dashboard").catch(() => ({})));
        setSummary([
          ["Teaching groups", String(asRows(data.assignments).length), "Classes"],
          ["Assignments", String(asRows(data.pending_work).length), "Tasks"],
          ["Schedule", String(asRows(data.timetable).length), "Periods"],
        ]);
        setSections([
          { title: "My assignments", rows: asRows(data.pending_work).slice(0, 8) },
          { title: "Timetable", rows: asRows(data.timetable).slice(0, 8) },
        ]);
      } else if (context.role_code === "student") {
        const data = asObject(await request("/student/dashboard").catch(() => ({})));
        setSummary([
          ["Assignments", String(asRows(data.assignments).length), "Work"],
          ["Attendance", String(asRows(data.attendance).length), "Records"],
          ["Results", String(asRows(data.results).length), "Published"],
        ]);
        setSections([
          { title: "Assignments", rows: asRows(data.assignments).slice(0, 8) },
          { title: "Timetable", rows: asRows(data.timetable).slice(0, 8) },
          { title: "Attendance", rows: asRows(data.attendance).slice(0, 8) },
          { title: "Published results", rows: asRows(data.results).slice(0, 8) },
        ]);
      } else if (context.role_code === "parent") {
        const children = asRows(await request("/parent/children").catch(() => []));
        setSummary([
          ["Children", String(children.length), "Linked"],
          ["School", context.school_name, "Campus"],
        ]);
        setSections([{ title: "My children", rows: children.slice(0, 8) }]);
      } else {
        setSummary([
          ["Account", "Active", context.role_name],
          ["School", context.school_name, "Workspace"],
        ]);
        setSections([]);
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load your dashboard.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  async function logout() {
    await removeStoredValue("sms_token");
    await removeStoredValue("sms_tenant_id");
    await removeStoredValue("sms_role_id");
    router.replace("/login");
  }

  return (
    <ScrollView
      contentContainerStyle={styles.container}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={() => load(true)} />
      }
    >
      <View style={styles.header}>
        <View>
          <Text style={styles.overline}>{home?.school_name || "School workspace"}</Text>
          <Text style={styles.title}>{home ? `Welcome, ${home.full_name}` : "Dashboard"}</Text>
        </View>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>
            {(home?.full_name || "U")
              .split(/\s+/)
              .slice(0, 2)
              .map((part) => part[0])
              .join("")
              .toUpperCase()}
          </Text>
        </View>
      </View>

      {loading ? (
        <View style={styles.loading}>
          <ActivityIndicator size="large" color="#2563eb" />
          <Text style={styles.loadingText}>Loading your workspace…</Text>
        </View>
      ) : (
        <>
          {error ? (
            <View style={styles.errorCard}>
              <Text style={styles.errorText}>{error}</Text>
            </View>
          ) : null}

          {home ? (
            <View style={styles.roleCard}>
              <Text style={styles.roleLabel}>Active role</Text>
              <Text style={styles.roleName}>{home.role_name}</Text>
            </View>
          ) : null}

          <View style={styles.summaryGrid}>
            {summary.map(([label, value, detail]) => (
              <View key={`${label}-${detail}`} style={styles.summaryCard}>
                <Text style={styles.summaryLabel}>{label}</Text>
                <Text numberOfLines={1} style={styles.summaryValue}>{value}</Text>
                <Text style={styles.summaryDetail}>{detail}</Text>
              </View>
            ))}
          </View>

          {sections.map((section) => (
            <View key={section.title} style={styles.section}>
              <View style={styles.sectionHeader}>
                <Text style={styles.sectionTitle}>{section.title}</Text>
                <Text style={styles.sectionCount}>{section.rows.length}</Text>
              </View>
              {section.rows.length === 0 ? (
                <View style={styles.emptyCard}>
                  <Text style={styles.emptyText}>No records available yet.</Text>
                </View>
              ) : (
                section.rows.map((row, index) => (
                  <View key={String(row.id || index)} style={styles.recordCard}>
                    <Text style={styles.recordTitle}>
                      {recordTitle(row, `${section.title} ${index + 1}`)}
                    </Text>
                    {recordDetails(row).map(([label, value]) => (
                      <View key={label} style={styles.recordDetail}>
                        <Text style={styles.detailLabel}>{label}</Text>
                        <Text numberOfLines={1} style={styles.detailValue}>{value}</Text>
                      </View>
                    ))}
                  </View>
                ))
              )}
            </View>
          ))}
        </>
      )}

      <Pressable style={styles.button} onPress={logout}>
        <Text style={styles.buttonText}>Sign out</Text>
      </Pressable>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flexGrow: 1,
    paddingHorizontal: 18,
    paddingTop: 22,
    paddingBottom: 32,
    gap: 16,
  },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: 12,
  },
  overline: {
    color: "#64748b",
    fontSize: 12,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  title: {
    marginTop: 4,
    maxWidth: 280,
    color: "#0f172a",
    fontSize: 26,
    fontWeight: "800",
  },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: 22,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "#dbeafe",
  },
  avatarText: {
    color: "#1d4ed8",
    fontSize: 13,
    fontWeight: "800",
  },
  loading: {
    alignItems: "center",
    justifyContent: "center",
    gap: 10,
    minHeight: 180,
  },
  loadingText: {
    color: "#64748b",
    fontSize: 13,
  },
  errorCard: {
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#fecaca",
    backgroundColor: "#fef2f2",
    padding: 14,
  },
  errorText: {
    color: "#b91c1c",
    fontSize: 13,
  },
  roleCard: {
    borderRadius: 14,
    backgroundColor: "#0f172a",
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  roleLabel: {
    color: "#94a3b8",
    fontSize: 11,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  roleName: {
    marginTop: 3,
    color: "#ffffff",
    fontSize: 16,
    fontWeight: "800",
  },
  summaryGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 10,
  },
  summaryCard: {
    width: "48%",
    minHeight: 112,
    borderRadius: 14,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    backgroundColor: "#ffffff",
    padding: 14,
  },
  summaryLabel: {
    color: "#64748b",
    fontSize: 11,
    fontWeight: "700",
  },
  summaryValue: {
    marginTop: 8,
    color: "#0f172a",
    fontSize: 20,
    fontWeight: "800",
  },
  summaryDetail: {
    marginTop: 4,
    color: "#94a3b8",
    fontSize: 11,
  },
  section: {
    gap: 8,
  },
  sectionHeader: {
    marginBottom: 2,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  sectionTitle: {
    color: "#0f172a",
    fontSize: 17,
    fontWeight: "800",
  },
  sectionCount: {
    minWidth: 26,
    borderRadius: 13,
    backgroundColor: "#e2e8f0",
    paddingHorizontal: 8,
    paddingVertical: 4,
    color: "#475569",
    fontSize: 11,
    fontWeight: "800",
    textAlign: "center",
  },
  emptyCard: {
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    backgroundColor: "#ffffff",
    padding: 18,
  },
  emptyText: {
    color: "#94a3b8",
    fontSize: 13,
  },
  recordCard: {
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#e2e8f0",
    backgroundColor: "#ffffff",
    padding: 14,
  },
  recordTitle: {
    color: "#1e293b",
    fontSize: 14,
    fontWeight: "800",
  },
  recordDetail: {
    marginTop: 7,
    flexDirection: "row",
    justifyContent: "space-between",
    gap: 12,
  },
  detailLabel: {
    color: "#94a3b8",
    fontSize: 11,
    textTransform: "capitalize",
  },
  detailValue: {
    flex: 1,
    color: "#475569",
    fontSize: 11,
    fontWeight: "700",
    textAlign: "right",
  },
  button: {
    marginTop: 6,
    backgroundColor: "#1e293b",
    borderRadius: 12,
    paddingVertical: 14,
  },
  buttonText: { color: "#ffffff", textAlign: "center", fontWeight: "700" },
});
