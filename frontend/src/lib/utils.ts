export const PLACEHOLDER_IMAGE_URL = "/images/placeholder.svg";

export function cn(...values: Array<string | false | null | undefined>) {
  return values.filter(Boolean).join(" ");
}

export function formatPrice(halalas?: number | null) {
  const riyals = typeof halalas === "number" ? halalas / 100 : 0;
  const parts = riyals.toFixed(2).split(".");
  const intPart = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return `${intPart}.${parts[1]} ر.س`;
}

export function formatDate(value?: string | null) {
  if (!value) {
    return "-";
  }

  return new Intl.DateTimeFormat("ar-SA", {
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(new Date(value));
}

export function calculateDiscount(original?: number | null, current?: number | null) {
  if (!original || !current || original <= current) {
    return 0;
  }

  return Math.round(((original - current) / original) * 100);
}

export function getDiscountLabel(original?: number | null, current?: number | null, fallback?: number | null) {
  const discount = fallback ?? calculateDiscount(original, current);
  return discount > 0 ? `${discount}%` : null;
}

export function formatSavings(original?: number | null, current?: number | null) {
  if (!original || !current || original <= current) {
    return null;
  }

  return formatPrice(original - current);
}

export function buildQueryString(params: Record<string, string | number | boolean | undefined | null>) {
  const searchParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value === undefined || value === null || value === "") {
      return;
    }

    searchParams.set(key, String(value));
  });

  const query = searchParams.toString();
  return query ? `?${query}` : "";
}

export function getProductImage(url?: string | null) {
  return url || PLACEHOLDER_IMAGE_URL;
}
