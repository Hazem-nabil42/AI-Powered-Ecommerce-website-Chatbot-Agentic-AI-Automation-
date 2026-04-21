export type DealStatus = "standard" | "active_deal" | "expired_deal";
export type MessageRole = "user" | "assistant" | "system";
export type MessageStatus = "processing" | "completed" | "failed";

export interface Category {
  id: number;
  slug: string;
  name_ar: string;
  is_active?: boolean;
  product_count?: number;
}

export interface ProductSummary {
  id: number;
  slug?: string | null;
  title_ar: string;
  price_current: number;
  price_original: number | null;
  image_url: string | null;
  image_alt_text?: string | null;
  currency?: string;
}

export interface ProductList extends ProductSummary {
  category: Category;
  platform: string;
  discount_percentage: number;
  deal_status: DealStatus;
  updated_at: string;
}

export interface PriceHistory {
  price_current: number;
  price_original: number | null;
  discount_percentage: number;
  deal_status: DealStatus;
  captured_at: string;
}

export interface ProductImage {
  image_url: string;
  alt_text: string | null;
  sort_order: number;
}

export interface ProductDetail extends ProductList {
  title_en: string | null;
  description_ar: string | null;
  brand: string | null;
  source_url?: string | null;
  affiliate_url?: string | null;
  deal_expires_at: string | null;
  rating_value: number | null;
  rating_count: number | null;
  price_history: PriceHistory[];
  images: ProductImage[];
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Favorite {
  id: number;
  product: ProductSummary;
  created_at: string;
}

export interface Alert {
  id: number;
  product: ProductSummary;
  target_price: number;
  is_active: boolean;
  created_at: string;
}

export interface AssistantMessage {
  id: number;
  role: MessageRole;
  content: string;
  product_ids_context: number[] | null;
  tokens_in: number | null;
  tokens_out: number | null;
  latency_ms: number | null;
  status: MessageStatus;
  created_at: string;
}

export interface Conversation {
  id: number;
  title: string | null;
  context_json: Record<string, unknown>;
  model_used: string;
  total_tokens: number;
  is_closed: boolean;
  messages: AssistantMessage[];
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthUser {
  id: number | null;
  email: string | null;
  username: string | null;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  username: string;
  password: string;
  password2: string;
}

export interface ProductListQuery {
  page?: number;
  page_size?: number;
  search?: string;
  ordering?: string;
  deal_status?: string;
  category__slug?: string;
  category?: string;
  price_current__gte?: number;
  price_current__lte?: number;
  [key: string]: string | number | boolean | undefined;
}

export interface DjangoApiError {
  detail?: string;
  non_field_errors?: string[];
  [key: string]: unknown;
}

/** Matches ProductCardSerializer fields returned inside chat responses */
export interface ChatProduct {
  id: number;
  title_ar: string;
  price_current: number;
  price_original: number | null;
  discount_percentage: number;
  brand: string | null;
  platform: string;
  image_url: string | null;
  source_url: string;
  affiliate_url: string | null;
}

/** Actual shape returned by SendMessageView (POST /messages/) */
export interface SendMessageResponse {
  user_message: AssistantMessage;
  assistant_message: AssistantMessage;
  products: ChatProduct[];
  rate_limit: {
    remaining: number;
    limit: number;
    resets_at: string;
  };
}
