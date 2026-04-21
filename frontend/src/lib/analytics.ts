type EventParams = Record<string, string | number | boolean>;

/**
 * Fire a custom Google Analytics event.
 * Safe to call server-side (no-ops gracefully).
 */
export function trackEvent(eventName: string, params?: EventParams) {
  if (typeof window === "undefined") return;
  const gtag = (window as any).gtag;
  if (typeof gtag === "function") {
    gtag("event", eventName, params);
  }
}

export const analytics = {
  search: (query: string) => trackEvent("search", { search_term: query }),
  favoriteToggle: (productId: number, added: boolean) =>
    trackEvent(added ? "add_to_wishlist" : "remove_from_wishlist", { item_id: productId }),
  chatOpen: () => trackEvent("chat_open"),
  chatMessage: () => trackEvent("chat_message_sent"),
  affiliateClick: (productId: number) => trackEvent("affiliate_click", { item_id: productId }),
  alertCreate: (productId: number) => trackEvent("alert_create", { item_id: productId }),
};
