import {
  Alert,
  AssistantMessage,
  Category,
  ChatProduct,
  Conversation,
  DjangoApiError,
  Favorite,
  PaginatedResponse,
  ProductDetail,
  ProductList,
  ProductListQuery,
  SendMessageResponse,
} from "@/types/api";
import { buildQueryString } from "@/lib/utils";

const API_URL = process.env.DJANGO_API_URL || process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

/**
 * For browser-side requests we use a relative path so they go through Next.js rewrites
 * (same-origin, no CORS). For server-side (SSR/RSC) we must use an absolute URL.
 * Server-side paths always get a trailing slash so Django's APPEND_SLASH doesn't redirect.
 */
function buildUrl(path: string): string {
  if (typeof window === "undefined") {
    // Server-side: hit Django directly, ensure trailing slash before any query string
    const [pathname, query] = path.split("?");
    const withSlash = pathname.endsWith("/") ? pathname : `${pathname}/`;
    return `${API_URL}${withSlash}${query ? `?${query}` : ""}`;
  }
  // Client-side: use relative URL so Next.js rewrites handle the proxy
  return path;
}

export interface FetchOptions extends RequestInit {
  requiresAuth?: boolean;
  cache?: RequestCache;
  next?: {
    revalidate?: number | false;
    tags?: string[];
  };
}

export class ApiError extends Error {
  status: number;
  data: DjangoApiError;

  constructor(status: number, data: DjangoApiError) {
    super(typeof data.detail === "string" ? data.detail : "حدث خطأ أثناء الاتصال بالخادم");
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

async function parseError(response: Response) {
  try {
    return (await response.json()) as DjangoApiError;
  } catch {
    return { detail: response.statusText } satisfies DjangoApiError;
  }
}

/**
 * Read the access token from the JS-accessible cookie set by the BFF /api/auth/login handler.
 * The access token has a short TTL (5 min) so storing it in a non-httpOnly cookie is acceptable.
 * The refresh token (long-lived) is always httpOnly and never readable here.
 */
function getAccessTokenFromCookie(): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(/(?:^|;\s*)dlild_access=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function silentRefresh(): Promise<string | null> {
  try {
    const res = await fetch("/api/auth/refresh", {
      method: "POST",
      credentials: "same-origin",
    });
    if (!res.ok) return null;
    // After refresh, the BFF sets a new dlild_access cookie. Read it now.
    return getAccessTokenFromCookie();
  } catch {
    return null;
  }
}

export async function request<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const { requiresAuth = false, headers, ...rest } = options;
  const url = buildUrl(path);
  const requestHeaders = new Headers(headers);

  if (!requestHeaders.has("Content-Type") && !(rest.body instanceof FormData)) {
    requestHeaders.set("Content-Type", "application/json");
  }

  if (requiresAuth) {
    const token = getAccessTokenFromCookie();
    if (token) {
      requestHeaders.set("Authorization", `Bearer ${token}`);
    }
  }

  let response = await fetch(url, { ...rest, headers: requestHeaders });

  if (response.status === 401 && requiresAuth && typeof window !== "undefined") {
    const newToken = await silentRefresh();

    if (newToken) {
      requestHeaders.set("Authorization", `Bearer ${newToken}`);
      response = await fetch(url, { ...rest, headers: requestHeaders });
    } else {
      window.location.href = "/login?reason=expired";
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, await parseError(response));
  }

  if (response.status === 204) {
    return {} as T;
  }

  return (await response.json()) as T;
}

export const catalogApi = {
  listCategories: async (): Promise<Category[]> => {
    const data = await request<PaginatedResponse<Category> | Category[]>("/api/v1/categories", { method: "GET", cache: "no-store" });
    return Array.isArray(data) ? data : data.results;
  },
  getCategory: (id: number | string) => request<Category>(`/api/v1/categories/${id}`, { method: "GET", cache: "no-store" }),
  listProducts: (params: ProductListQuery = {}) =>
    request<PaginatedResponse<ProductList>>(`/api/v1/products${buildQueryString(params)}`, {
      method: "GET",
      cache: "no-store",
    }),
  getProduct: (id: number | string) => request<ProductDetail>(`/api/v1/products/${id}`, { method: "GET", cache: "no-store" }),
};

export const meApi = {
  listFavorites: () => request<Favorite[]>("/api/v1/me/favorites", { method: "GET", requiresAuth: true }),
  addFavorite: (productId: number) =>
    request<Favorite>("/api/v1/me/favorites", {
      method: "POST",
      body: JSON.stringify({ product_id: productId }),
      requiresAuth: true,
    }),
  deleteFavorite: (id: number) => request<void>(`/api/v1/me/favorites/${id}`, { method: "DELETE", requiresAuth: true }),
  listAlerts: () => request<Alert[]>("/api/v1/me/alerts", { method: "GET", requiresAuth: true }),
  createAlert: (productId: number, targetPrice: number) =>
    request<Alert>("/api/v1/me/alerts", {
      method: "POST",
      body: JSON.stringify({ product_id: productId, target_price: targetPrice }),
      requiresAuth: true,
    }),
  deleteAlert: (id: number) => request<void>(`/api/v1/me/alerts/${id}`, { method: "DELETE", requiresAuth: true }),
};

export const assistantApi = {
  listConversations: () => request<Conversation[]>("/api/v1/assistant/conversations", { method: "GET", requiresAuth: true }),
  createConversation: (context_json: Record<string, unknown> = {}) =>
    request<Conversation>("/api/v1/assistant/conversations", {
      method: "POST",
      body: JSON.stringify({ context_json }),
      requiresAuth: false,
    }),
  getConversation: (id: number) =>
    request<Conversation>(`/api/v1/assistant/conversations/${id}`, {
      method: "GET",
      requiresAuth: false,
    }),
  // Backend returns { user_message, assistant_message, products, rate_limit }
  sendMessage: (conversationId: number, content: string) =>
    request<SendMessageResponse>(`/api/v1/assistant/conversations/${conversationId}/messages`, {
      method: "POST",
      body: JSON.stringify({ content }),
      requiresAuth: false,
    }),
  getMessageStatus: (conversationId: number, messageId: number) =>
    request<{ status: string; assistant_message: AssistantMessage; products: ChatProduct[] }>(
      `/api/v1/assistant/conversations/${conversationId}/messages/${messageId}/status`,
      { method: "GET", requiresAuth: false }
    ),
};

