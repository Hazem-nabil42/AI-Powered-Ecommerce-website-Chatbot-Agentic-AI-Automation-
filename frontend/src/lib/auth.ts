import { AuthUser } from "@/types/api";

/**
 * Auth helpers — all auth state lives in httpOnly cookies managed by the BFF
 * route handlers under /api/auth/*. Client code never reads/writes JWT directly.
 */

/** Calls the BFF /api/auth/me endpoint to get the current user from the cookie. */
export async function fetchCurrentUser(): Promise<AuthUser | null> {
  try {
    const res = await fetch("/api/auth/me", { credentials: "same-origin" });
    if (!res.ok) return null;
    return (await res.json()) as AuthUser;
  } catch {
    return null;
  }
}

/** Calls the BFF /api/auth/refresh to silently rotate the access-token cookie. */
export async function refreshSession(): Promise<boolean> {
  try {
    const res = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "same-origin",
    });
    return res.ok;
  } catch {
    return false;
  }
}

/** Calls the BFF /api/auth/logout to clear auth cookies. */
export async function clearSession(): Promise<void> {
  try {
    await fetch("/api/auth/logout", {
      method: "POST",
      credentials: "same-origin",
    });
  } catch {
    // ignore
  }
}
