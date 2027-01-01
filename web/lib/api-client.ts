export type ApiError = {
  status: number;
  detail: string;
};

export type HomeContext = {
  tenant_id: string;
  role_id: string;
  user_id: string;
  full_name: string;
  email: string;
  school_name: string;
  role_code: string;
  role_name: string;
  permissions: string[];
  features: string[];
};

const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export async function apiRequest<T>(
  path: string,
  token: string,
  init?: RequestInit,
): Promise<T> {
  const headers = new Headers(init?.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init?.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${apiUrl}${path}`, { ...init, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw {
      status: response.status,
      detail:
        body && typeof body === "object" && "detail" in body
          ? String((body as { detail: unknown }).detail)
          : "The request could not be completed.",
    } satisfies ApiError;
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
