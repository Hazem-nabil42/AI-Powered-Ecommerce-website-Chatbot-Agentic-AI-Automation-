import { request } from "./api";
import { Favorite, Alert, PaginatedResponse, ProductSummary } from "../types/api";

export const userApi = {
  // Favorites
  listFavorites: async (page = 1) => {
    return request<PaginatedResponse<Favorite>>(`/api/v1/me/favorites/?page=${page}`, { method: "GET", requiresAuth: true });
  },
  addFavorite: async (productId: number) => {
    return request<Favorite>("/api/v1/me/favorites/", {
      method: "POST",
      body: JSON.stringify({ product: productId }),
      requiresAuth: true,
    });
  },
  removeFavorite: async (productId: number) => {
    return request<void>(`/api/v1/me/favorites/${productId}/`, { method: "DELETE", requiresAuth: true });
  },

  // Alerts
  listAlerts: async (page = 1) => {
    return request<PaginatedResponse<Alert>>(`/api/v1/me/alerts/?page=${page}`, { method: "GET", requiresAuth: true });
  },
  createAlert: async (productId: number, targetPrice: number) => {
    return request<Alert>("/api/v1/me/alerts/", {
      method: "POST",
      body: JSON.stringify({ product: productId, target_price: targetPrice }),
      requiresAuth: true,
    });
  },
  deleteAlert: async (alertId: number) => {
    return request<void>(`/api/v1/me/alerts/${alertId}/`, { method: "DELETE", requiresAuth: true });
  },
};
