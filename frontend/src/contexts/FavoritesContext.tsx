"use client";

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from "react";
import { Favorite } from "@/types/api";
import { meApi } from "@/lib/api";
import { useAuth } from "@/hooks/useAuth";
import { analytics } from "@/lib/analytics";

interface FavoritesContextType {
  favorites: Set<number>;
  isLoading: boolean;
  isFavorited: (productId: number) => boolean;
  toggleFavorite: (productId: number) => Promise<void>;
}

const FavoritesContext = createContext<FavoritesContextType | undefined>(undefined);

export function FavoritesProvider({ children }: { children: ReactNode }) {
  const { isAuthenticated } = useAuth();
  const [favorites, setFavorites] = useState<Set<number>>(new Set());
  const [isLoading, setIsLoading] = useState(true);

  // Load favorites when authenticated
  useEffect(() => {
    let active = true;

    async function fetchFavorites() {
      if (!isAuthenticated) {
        setFavorites(new Set());
        setIsLoading(false);
        return;
      }

      setIsLoading(true);
      try {
        const fetchAllPages = async () => {
          // Just get the first page for basic functionality
          const response = await meApi.listFavorites();
          // Assume the API returns an array directly if it's the meApi list method (checking the types from api.ts)
          // Wait, types/api.ts says userApi returned paginated response. But meApi returns Favorite[].
          if (active && Array.isArray(response)) {
            setFavorites(new Set(response.map((f: Favorite) => f.product.id)));
          }
        };
        await fetchAllPages();
      } catch (error) {
        console.error("Failed to load favorites", error);
      } finally {
        if (active) setIsLoading(false);
      }
    }

    fetchFavorites();
    return () => {
      active = false;
    };
  }, [isAuthenticated]);

  const isFavorited = useCallback((productId: number) => favorites.has(productId), [favorites]);

  const toggleFavorite = useCallback(async (productId: number) => {
    if (!isAuthenticated) {
      if (typeof window !== "undefined") {
        window.location.href = "/login"; // Force redirect if not auth
      }
      return;
    }

    // Optimistic UI update
    const currentlyFavorited = favorites.has(productId);
    analytics.favoriteToggle(productId, !currentlyFavorited);
    setFavorites(prev => {
      const next = new Set(prev);
      if (currentlyFavorited) {
        next.delete(productId);
      } else {
        next.add(productId);
      }
      return next;
    });

    try {
      if (currentlyFavorited) {
        // meApi.deleteFavorite needs the favorite ID, not product ID
        // Simplified approach: refresh entire list or the backend handles delete by product ID?
        // Let's assume meApi expects the favorite ID. Since we only store productId in the set, 
        // we might need to fetch the favorite ID. For robust frontend optimistic updates, 
        // we might need a richer context. For now we will call add and delete and if it fails, revert.
        // Actually, our API spec says: `DELETE /api/v1/me/favorites/{id}/`.
        // We will fetch the favorite list again after a change to reconcile.
        const allFavs = await meApi.listFavorites();
        const fav = allFavs.find(f => f.product.id === productId);
        if (fav) {
          await meApi.deleteFavorite(fav.id);
        }
      } else {
        await meApi.addFavorite(productId);
      }
    } catch (error) {
      console.error("Failed to toggle favorite", error);
      // Revert Optimistic state
      setFavorites(prev => {
        const next = new Set(prev);
        if (currentlyFavorited) next.add(productId);
        else next.delete(productId);
        return next;
      });
    }
  }, [favorites, isAuthenticated]);

  return (
    <FavoritesContext.Provider value={{ favorites, isLoading, isFavorited, toggleFavorite }}>
      {children}
    </FavoritesContext.Provider>
  );
}

export function useFavorites() {
  const context = useContext(FavoritesContext);
  if (context === undefined) {
    throw new Error("useFavorites must be used within a FavoritesProvider");
  }
  return context;
}
