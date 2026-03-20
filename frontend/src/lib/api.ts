const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

interface FetchOptions extends RequestInit {
  token?: string;
}

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { token, headers: customHeaders, ...rest } = options;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...customHeaders as Record<string, string>,
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${BACKEND_URL}${path}`, { headers, ...rest });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    const message = typeof error.detail === "string" ? error.detail : JSON.stringify(error.detail) || res.statusText;
    throw new Error(message);
  }
  return res.json();
}
