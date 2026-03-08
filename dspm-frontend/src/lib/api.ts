import { getToken } from "@/lib/auth";

const baseUrl = process.env.NEXT_PUBLIC_DSPM_API_BASE_URL ?? "http://localhost:8000";

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers ?? {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    const message = data?.detail || data?.error || response.statusText;
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}
