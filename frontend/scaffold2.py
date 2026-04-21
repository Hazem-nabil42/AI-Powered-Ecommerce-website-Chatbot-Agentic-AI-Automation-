import os
content = '''import { AuthTokens, DjangoApiError } from "../types/api";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface FetchOptions extends RequestInit { requiresAuth?: boolean; }

export class ApiError extends Error {
  public status: number;
  public data: DjangoApiError;
  constructor(status: number, data: DjangoApiError) { super(data.detail || "API Error"); this.name = "ApiError"; this.status = status; this.data = data; }
}

async function getAuthToken(): Promise<string | null> {
  if (typeof window === "undefined") {
    const { cookies } = await import("next/headers");
    const cookieStore = await cookies();
    return cookieStore.get("access_token")?.value || null;
  } else {
    const match = document.cookie.match(new RegExp('(^| )access_token=([^;]+)'));
    return match ? match[2] : null;
  }
}

async function getRefreshToken(): Promise<string | null> {
  if (typeof window === "undefined") {
    const { cookies } = await import("next/headers");
    const cookieStore = await cookies();
    return cookieStore.get("refresh_token")?.value || null;
  } else {
    const match = document.cookie.match(new RegExp('(^| )refresh_token=([^;]+)'));
    return match ? match[2] : null;
  }
}

async function refreshTokens(): Promise<string | null> {
  const refresh = await getRefreshToken();
  if (!refresh) return null;
  try {
    const res = await fetch(${API_URL}/api/v1/auth/token/refresh/, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh }) });
    if (!res.ok) return null;
    const tokens: AuthTokens = await res.json();
    return tokens.access;
  } catch { return null; }
}

async function fetchClient<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { requiresAuth = true, ...customConfig } = options;
  const headers = new Headers(customConfig.headers);
  if (!headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  let token = requiresAuth ? await getAuthToken() : null;
  if (token) headers.set("Authorization", Bearer );
  const config = { ...customConfig, headers };
  let response = await fetch(${API_URL}, config);
  
  if (response.status === 401 && requiresAuth && token) {
    const newToken = await refreshTokens();
    if (newToken) {
      headers.set("Authorization", Bearer );
      response = await fetch(${API_URL}, { ...config, headers });
    } else {
      if (typeof window !== "undefined") window.location.href = "/login";
    }
  }

  if (!response.ok) {
    let errorData: DjangoApiError;
    try { errorData = await response.json(); } catch { errorData = { detail: response.statusText }; }
    throw new ApiError(response.status, errorData);
  }

  if (response.status === 204) return {} as T;
  return response.json();
}

export const api = {
  get: <T>(path: string, options?: FetchOptions) => fetchClient<T>(path, { method: "GET", ...options }),
  post: <T>(path: string, body?: any, options?: FetchOptions) => fetchClient<T>(path, { method: "POST", body: body ? JSON.stringify(body) : undefined, ...options }),
  put: <T>(path: string, body: any, options?: FetchOptions) => fetchClient<T>(path, { method: "PUT", body: JSON.stringify(body), ...options }),
  patch: <T>(path: string, body: any, options?: FetchOptions) => fetchClient<T>(path, { method: "PATCH", body: JSON.stringify(body), ...options }),
  delete: <T>(path: string, options?: FetchOptions) => fetchClient<T>(path, { method: "DELETE", ...options })
};'''

open('src/lib/api.ts', 'w', encoding='utf-8').write(content)
