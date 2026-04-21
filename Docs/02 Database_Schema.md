# Database Schema (Detailed Source of Truth)

Version: 2.4  
Date: 2026-03-24  
Based on: `Docs/00 requirements.md` and `Docs/01 System_Architecture.md`

## 1. Purpose and Scope

This document is the database source of truth for `dlild.com`.
It defines the relational schema that supports:

1. Category-wide ingestion from Amazon.sa and Noon.
2. Static Arabic taxonomy enforcement (exactly 12 categories).
3. Dynamic deal detection and expiration (`deal_expires_at`).
4. Zero-proxy operations with anti-ban telemetry.
5. Affiliate automation and click tracking.
6. User-centric features (favorites) and admin auditability.

## 2. Design Principles

1. Canonical product table stores current state; history is append-only.
2. Non-discounted products must be first-class records (`discount_percentage = 0`).
3. Deal expiration deactivates deal state, not the product row.
4. Proxy infrastructure is out of scope by policy.
5. Review and admin actions are auditable.

## 3. Entity Relationship Diagram (Mermaid)

```mermaid
erDiagram
    categories ||--o{ products : contains
    products ||--o{ product_images : has
    products ||--o{ price_history : snapshots
    products ||--o{ affiliate_click_events : receives
    products ||--o{ favorites : saved_by
    users ||--o{ favorites : owns

    ingestion_runs ||--o{ ingestion_run_items : contains
    ingestion_runs ||--o{ scraper_logs : emits
    ingestion_runs ||--o{ review_queue : generates
    products ||--o{ ingestion_run_items : imported_as
    products ||--o{ review_queue : flagged_in
    users ||--o{ admin_audit_logs : creates

    categories {
        bigint id PK
        string slug UK
        string name_ar UK
        string name_en
        bool is_active
        int sort_order
        datetime created_at
        datetime updated_at
    }

    products {
        bigint id PK
        bigint category_id FK
        string platform
        string source_product_id
        string source_url
        string affiliate_url
        string slug
        string title_ar
        string title_en
        text description_ar
        string brand
        string currency
        bigint price_current
        bigint price_original
        bigint savings_amount
        integer discount_percentage
        string deal_status
        datetime deal_expires_at
        datetime last_price_check_at
        bool is_active
        datetime published_at
        datetime created_at
        datetime updated_at
    }

    price_history {
        bigint id PK
        bigint product_id FK
        bigint ingestion_run_id FK
        bigint price_current
        bigint price_original
        bigint savings_amount
        integer discount_percentage
        string deal_status
        datetime deal_expires_at
        datetime captured_at
        datetime created_at
    }
```

## 4. Enumerations and Domain Constants

### 4.1 Platform Enum

1. `amazon`
2. `noon`

### 4.2 Deal Status Enum

1. `active_deal`
2. `expired_deal`
3. `standard`

### 4.3 Ingestion Status Enum

1. `running`
2. `success`
3. `partial_success`
4. `failed`

## 5. Static Arabic Taxonomy Enforcement

`categories` is a static controlled taxonomy table and must contain only the following rows:

1. جوالات
2. إلكترونيات
3. ملابس
4. جمال وعناية
5. أحذية
6. أجهزة منزلية
7. ساعات
8. أدوات مطبخ
9. إكسسوارات الجوالات
10. مستلزمات أطفال
11. مستلزمات سيارات
12. منوعات

Enforcement strategy:

1. Seed migration inserts exactly these 12 categories.
2. `categories.name_ar` unique constraint prevents duplicates.
3. Write access to taxonomy is admin-restricted.
4. `products.category_id` is NOT NULL FK to `categories.id` with `ON DELETE PROTECT`.

## 6. Detailed Table Definitions

Legend:

1. Nullability: `NN` = NOT NULL, `NULL` = nullable.
2. Defaults shown as SQL-style values.
3. Types are PostgreSQL-oriented and Django-compatible.

### 6.1 categories

Purpose: static Arabic category taxonomy for all products.

Fields:

1. `id` - `bigserial`, `NN`, default auto, PK.
2. `slug` - `varchar(120)`, `NN`, unique.
3. `name_ar` - `varchar(255)`, `NN`, unique.
4. `name_en` - `varchar(255)`, `NULL`.
5. `is_active` - `boolean`, `NN`, default `true`.
6. `sort_order` - `integer`, `NN`, default `0`.
7. `created_at` - `timestamptz`, `NN`, default `now()`.
8. `updated_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `pk_categories` primary key (`id`).
2. `uq_categories_slug` unique (`slug`).
3. `uq_categories_name_ar` unique (`name_ar`).

Indexes:

1. `idx_categories_is_active_sort` on (`is_active`, `sort_order`).

### 6.2 products

Purpose: canonical product current state for APIs and business logic.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `category_id` - `bigint`, `NN`, FK -> `categories.id` (`ON DELETE PROTECT`).
3. `platform` - `varchar(16)`, `NN`.
4. `source_product_id` - `varchar(64)`, `NN`.
5. `source_url` - `varchar(1000)`, `NN`.
6. `affiliate_url` - `varchar(1000)`, `NULL`.
7. `slug` - `varchar(180)`, `NULL`.
8. `title_ar` - `varchar(512)`, `NN`.
9. `title_en` - `varchar(512)`, `NULL`.
10. `description_ar` - `text`, `NULL`.
11. `brand` - `varchar(255)`, `NULL`.
12. `currency` - `varchar(8)`, `NN`, default `'SAR'`.
13. `price_current` - `bigint`, `NN`.
14. `price_original` - `bigint`, `NULL`.
15. `savings_amount` - `bigint`, `NULL`.
16. `discount_percentage` - `integer`, `NN`, default `0`. Rounded to nearest integer.
17. `deal_status` - `varchar(16)`, `NN`, default `'standard'`.
18. `deal_expires_at` - `timestamptz`, `NULL`.
19. `rating_value` - `numeric(3,2)`, `NULL`.
20. `rating_count` - `integer`, `NULL`.
21. `image_url` - `varchar(1000)`, `NULL`.
22. `image_alt_text` - `varchar(255)`, `NULL`.
23. `last_price_check_at` - `timestamptz`, `NULL`.
24. `published_at` - `timestamptz`, `NULL`.
25. `is_active` - `boolean`, `NN`, default `true`.
26. `created_at` - `timestamptz`, `NN`, default `now()`.
27. `updated_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `pk_products` primary key (`id`).
2. `uq_products_platform_source_id` unique (`platform`, `source_product_id`).
3. `ck_products_platform` check platform in (`amazon`, `noon`).
4. `ck_products_price_current_non_negative` check `price_current >= 0`.
5. `ck_products_price_original_non_negative` check `price_original IS NULL OR price_original >= 0`.
6. `ck_products_discount_non_negative` check `discount_percentage >= 0`.
7. `ck_products_deal_status` check `deal_status IN ('active_deal', 'expired_deal', 'standard')`.
8. `ck_products_deal_consistency` check:
   - when `deal_status = 'standard'`, `discount_percentage = 0`.
   - when `deal_status = 'active_deal'`, `price_original IS NOT NULL AND price_original > price_current`.

Indexes:

1. `idx_products_category_active_updated` on (`category_id`, `is_active`, `updated_at DESC`).
2. `idx_products_platform_source` on (`platform`, `source_product_id`).
3. `idx_products_slug` on (`slug`).
4. `idx_products_deal_status` on (`deal_status`, `discount_percentage DESC`).
5. `idx_products_deal_expires_at` on (`deal_expires_at`) where `deal_status = 'active_deal'`.
6. `idx_products_last_price_check_at` on (`last_price_check_at`).

Notes:

1. Supports standard products explicitly (`discount_percentage = 0`, `deal_status = 'standard'`).
2. Supports fast cleanup scan for `deactivate_expired_deals` via `idx_products_deal_expires_at`.

### 6.3 product_images

Purpose: optional image gallery per product.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `product_id` - `bigint`, `NN`, FK -> `products.id` (`ON DELETE CASCADE`).
3. `image_url` - `varchar(1000)`, `NN`.
4. `alt_text` - `varchar(255)`, `NULL`.
5. `sort_order` - `integer`, `NN`, default `0`.
6. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `uq_product_images_product_url` unique (`product_id`, `image_url`).

Indexes:

1. `idx_product_images_product_sort` on (`product_id`, `sort_order`).

### 6.4 price_history

Purpose: append-only price and deal-state timeline.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `product_id` - `bigint`, `NN`, FK -> `products.id` (`ON DELETE CASCADE`).
3. `ingestion_run_id` - `bigint`, `NULL`, FK -> `ingestion_runs.id` (`ON DELETE SET NULL`).
4. `price_current` - `bigint`, `NN`.
5. `price_original` - `bigint`, `NULL`.
6. `savings_amount` - `bigint`, `NULL`.
7. `discount_percentage` - `integer`, `NN`, default `0`. Rounded to nearest integer.
8. `deal_status` - `varchar(16)`, `NN`, default `'standard'`.
9. `deal_expires_at` - `timestamptz`, `NULL`.
10. `captured_at` - `timestamptz`, `NN`.
11. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_price_history_price_current_non_negative` check `price_current >= 0`.
2. `ck_price_history_price_original_non_negative` check `price_original IS NULL OR price_original >= 0`.
3. `ck_price_history_deal_status` check `deal_status IN ('active_deal', 'expired_deal', 'standard')`.
4. Optional dedupe unique: (`product_id`, `captured_at`).

Indexes:

1. `idx_price_history_product_captured_desc` on (`product_id`, `captured_at DESC`).
2. `idx_price_history_captured_at` on (`captured_at DESC`).
3. `idx_price_history_deal_expires_at` on (`deal_expires_at`) where `deal_status = 'active_deal'`.

### 6.5 ingestion_runs

Purpose: track each ingestion execution.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `source` - `varchar(16)`, `NN` (amazon, noon, all).
3. `triggered_by` - `varchar(16)`, `NN` (scheduler, admin).
4. `status` - `varchar(24)`, `NN`.
5. `started_at` - `timestamptz`, `NN`.
6. `finished_at` - `timestamptz`, `NULL`.
7. `stats_json` - `jsonb`, `NN`, default `'{}'::jsonb`.
8. `error_summary` - `text`, `NULL`.
9. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_ingestion_runs_status` check in (`running`, `success`, `partial_success`, `failed`).
2. `ck_ingestion_runs_time_order` check `finished_at IS NULL OR finished_at >= started_at`.

Indexes:

1. `idx_ingestion_runs_source_started_desc` on (`source`, `started_at DESC`).
2. `idx_ingestion_runs_status` on (`status`, `started_at DESC`).

### 6.6 ingestion_run_items

Purpose: per-record diagnostics for ingestion quality and troubleshooting.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `run_id` - `bigint`, `NN`, FK -> `ingestion_runs.id` (`ON DELETE CASCADE`).
3. `product_id` - `bigint`, `NULL`, FK -> `products.id` (`ON DELETE SET NULL`).
4. `source_product_id` - `varchar(64)`, `NULL`.
5. `status` - `varchar(24)`, `NN`.
6. `failure_reason` - `text`, `NULL`.
7. `payload_hash` - `varchar(64)`, `NULL`.
8. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_ingestion_run_items_status` check in (`created`, `updated`, `skipped`, `failed`, `review`).

Indexes:

1. `idx_ingestion_run_items_run_status` on (`run_id`, `status`).
2. `idx_ingestion_run_items_source_product_id` on (`source_product_id`).

### 6.7 review_queue

Purpose: hold low-confidence or invalid records for manual admin review.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `run_id` - `bigint`, `NULL`, FK -> `ingestion_runs.id` (`ON DELETE SET NULL`).
3. `product_id` - `bigint`, `NULL`, FK -> `products.id` (`ON DELETE SET NULL`).
4. `platform` - `varchar(16)`, `NN`.
5. `source_product_id` - `varchar(64)`, `NULL`.
6. `status` - `varchar(24)`, `NN`, default `'pending'`.
7. `reason_code` - `varchar(64)`, `NN`.
8. `reason_details` - `text`, `NULL`.
9. `payload_json` - `jsonb`, `NN`, default `'{}'::jsonb`.
10. `reviewed_by_user_id` - `bigint`, `NULL`, FK -> `users.id` (`ON DELETE SET NULL`).
11. `reviewed_at` - `timestamptz`, `NULL`.
12. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_review_queue_platform` check platform in (`amazon`, `noon`).
2. `ck_review_queue_status` check in (`pending`, `approved`, `rejected`).

Indexes:

1. `idx_review_queue_status_created` on (`status`, `created_at DESC`).
2. `idx_review_queue_platform_source` on (`platform`, `source_product_id`).

### 6.8 scraper_logs

Purpose: anti-ban and operational telemetry for scraper executions.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `run_id` - `bigint`, `NN`, FK -> `ingestion_runs.id` (`ON DELETE CASCADE`).
3. `platform` - `varchar(16)`, `NN`.
4. `task_name` - `varchar(128)`, `NN`.
5. `target_url` - `varchar(1000)`, `NULL`.
6. `tls_profile` - `varchar(64)`, `NULL`.
7. `user_agent_hash` - `varchar(128)`, `NULL`.
8. `status` - `varchar(24)`, `NN`.
9. `http_status` - `integer`, `NULL`.
10. `duration_ms` - `integer`, `NULL`.
11. `error_code` - `varchar(64)`, `NULL`.
12. `error_message` - `text`, `NULL`.
13. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_scraper_logs_platform` check platform in (`amazon`, `noon`).
2. `ck_scraper_logs_status` check in (`success`, `retry`, `failed`, `blocked`, `parse_error`).

Indexes:

1. `idx_scraper_logs_platform_created_desc` on (`platform`, `created_at DESC`).
2. `idx_scraper_logs_status_created_desc` on (`status`, `created_at DESC`).
3. `idx_scraper_logs_run_created` on (`run_id`, `created_at`).
4. `idx_scraper_logs_tls_profile` on (`tls_profile`, `created_at DESC`).

Note: `proxy_id` and any proxy table are intentionally removed by zero-proxy policy.

### 6.9 affiliate_platform_settings

Purpose: source-specific affiliate parameters and tracking settings.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `platform` - `varchar(16)`, `NN`, unique.
3. `tracking_id` - `varchar(128)`, `NULL`.
4. `default_params_json` - `jsonb`, `NN`, default `'{}'::jsonb`.
5. `is_active` - `boolean`, `NN`, default `true`.
6. `updated_by_user_id` - `bigint`, `NULL`, FK -> `users.id` (`ON DELETE SET NULL`).
7. `updated_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_affiliate_settings_platform` check in (`amazon`, `noon`).

Indexes:

1. `uq_affiliate_platform_settings_platform` unique (`platform`).
2. `idx_affiliate_platform_settings_active` on (`is_active`).

### 6.10 affiliate_click_events

Purpose: outbound click tracking for affiliate analytics.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `product_id` - `bigint`, `NN`, FK -> `products.id` (`ON DELETE CASCADE`).
3. `platform` - `varchar(16)`, `NN`.
4. `source_page` - `varchar(255)`, `NULL`.
5. `placement` - `varchar(64)`, `NULL`.
6. `user_agent` - `text`, `NULL`.
7. `ip_hash` - `varchar(128)`, `NULL`.
8. `referrer` - `text`, `NULL`.
9. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `ck_affiliate_click_events_platform` check in (`amazon`, `noon`).

Indexes:

1. `idx_affiliate_click_events_product_created_desc` on (`product_id`, `created_at DESC`).
2. `idx_affiliate_click_events_platform_created_desc` on (`platform`, `created_at DESC`).
3. `idx_affiliate_click_events_created_desc` on (`created_at DESC`).

### 6.11 users (Custom User Model)

Purpose: authentication and ownership of user-centric features.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `email` - `varchar(254)`, `NN`, unique.
3. `full_name` - `varchar(255)`, `NULL`.
4. `is_active` - `boolean`, `NN`, default `true`.
5. `is_staff` - `boolean`, `NN`, default `false`.
6. `is_superuser` - `boolean`, `NN`, default `false`.
7. `last_login` - `timestamptz`, `NULL`.
8. `date_joined` - `timestamptz`, `NN`, default `now()`.

Indexes:

1. `uq_users_email` unique (`email`).
2. `idx_users_is_active` on (`is_active`).

### 6.12 favorites

Purpose: many-to-many join between users and products.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `user_id` - `bigint`, `NN`, FK -> `users.id` (`ON DELETE CASCADE`).
3. `product_id` - `bigint`, `NN`, FK -> `products.id` (`ON DELETE CASCADE`).
4. `created_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `uq_favorites_user_product` unique (`user_id`, `product_id`).

Indexes:

1. `idx_favorites_user_created_desc` on (`user_id`, `created_at DESC`).
2. `idx_favorites_product_created_desc` on (`product_id`, `created_at DESC`).

### 6.14 user_product_alerts

Purpose: user-defined price threshold alerts. Notification triggers when `current_price < target_price`.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `user_id` - `bigint`, `NN`, FK -> `users.id` (`ON DELETE CASCADE`).
3. `product_id` - `bigint`, `NN`, FK -> `products.id` (`ON DELETE CASCADE`).
4. `target_price` - `bigint`, `NN`. In minor units (halalas).
5. `is_active` - `boolean`, `NN`, default `true`.
6. `last_notified_at` - `timestamptz`, `NULL`.
7. `created_at` - `timestamptz`, `NN`, default `now()`.
8. `updated_at` - `timestamptz`, `NN`, default `now()`.

Constraints:

1. `uq_user_product_alerts_user_product` unique (`user_id`, `product_id`).
2. `ck_user_product_alerts_target_price_positive` check `target_price > 0`.

Indexes:

1. `idx_user_product_alerts_user_active` on (`user_id`, `is_active`).
2. `idx_user_product_alerts_product_active` on (`product_id`, `is_active`) where `is_active = true`.

### 6.13 admin_audit_logs

Purpose: mandatory audit trail for admin and review operations.

Fields:

1. `id` - `bigserial`, `NN`, PK.
2. `admin_user_id` - `bigint`, `NN`, FK -> `users.id` (`ON DELETE RESTRICT`).
3. `action` - `varchar(128)`, `NN`.
4. `target_type` - `varchar(64)`, `NULL`.
5. `target_id` - `varchar(64)`, `NULL`.
6. `metadata_json` - `jsonb`, `NN`, default `'{}'::jsonb`.
7. `ip_hash` - `varchar(128)`, `NULL`.
8. `created_at` - `timestamptz`, `NN`, default `now()`.

Indexes:

1. `idx_admin_audit_logs_user_created_desc` on (`admin_user_id`, `created_at DESC`).
2. `idx_admin_audit_logs_action_created_desc` on (`action`, `created_at DESC`).

## 7. Relationship Rules

1. One category has many products (`categories 1:N products`).
2. One product has many price snapshots (`products 1:N price_history`).
3. One product has many affiliate clicks (`products 1:N affiliate_click_events`).
4. One ingestion run has many items/logs/review entries (`ingestion_runs 1:N`).
5. Users and products are many-to-many through favorites (`users M:N products` via `favorites`).
6. Users and products are many-to-many through alerts (`users M:N products` via `user_product_alerts`).
7. Admin actions are one-to-many from users to audit logs (`users 1:N admin_audit_logs`).

## 8. Deal Lifecycle and Expiration Persistence Rules

1. Deal eligibility: `price_original > price_current`.
2. Standard product persistence: if no valid discount, keep product with `discount_percentage = 0` and `deal_status = 'standard'`.
3. Expiration rule: when `deal_expires_at <= now()`, set `deal_status = 'expired_deal'`.
4. Product deletion is forbidden for expiry transitions.
5. Each state/price change writes a new `price_history` row with matching `deal_expires_at` snapshot.

## 9. Zero-Proxy Policy Impact on Schema

1. Removed: proxy-related tables and fields (`proxy_pool`, `proxy_id`, rotation metadata).
2. Retained for anti-ban auditability: `scraper_logs.tls_profile`, `scraper_logs.user_agent_hash`.
3. Operational analytics rely on log status, TLS profile grouping, and time-series indexes.

## 10. Indexing Strategy (High Priority)

1. Upsert identity: `products(platform, source_product_id)` unique.
2. Expiration cleanup: partial index on `products(deal_expires_at)` where `deal_status = 'active_deal'`.
3. Active deals feed: `products(deal_status, discount_percentage DESC)`.
4. Category listing: `products(category_id, is_active, updated_at DESC)`.
5. Price history timeline: `price_history(product_id, captured_at DESC)`.
6. Review operations: `review_queue(status, created_at DESC)`.
7. Affiliate analytics: `affiliate_click_events(product_id, created_at DESC)` and `affiliate_click_events(platform, created_at DESC)`.
8. Anti-ban diagnostics: `scraper_logs(status, created_at DESC)` and `scraper_logs(tls_profile, created_at DESC)`.

## 11. Migration and Data Governance Notes

1. Apply enum/check constraints before enabling write traffic.
2. Seed static taxonomy in an immutable migration.
3. Backfill `deal_status` from existing price fields:
   - `active_deal` when `price_original > price_current` and not expired.
   - `expired_deal` when `deal_expires_at <= now()`.
   - otherwise `standard`.
4. Add heavy indexes in separate migrations for large tables.

## 12. Phase 8 — AI Shopping Assistant Tables

These tables support the AI Shopping Assistant (Phase 8). They are isolated from the core 14-table schema and do not affect scraper or deal logic.

### 12.1 assistant_conversations

1. `id` - `bigserial`, PK.
2. `user_id` - FK -> `users.id`, nullable (supports anonymous conversations).
3. `title` - nullable (auto-generated from first message or null).
4. `context_json` - jsonb, default `{}`. Stores conversation metadata (e.g., category filter, platform filter).
5. `model_used` - varchar(50), default `'gemini-2.0-flash'`. Tracks which LLM model was used.
6. `total_tokens` - integer, default 0. Running total of tokens consumed in this conversation.
7. `created_at`, `updated_at`.

### 12.2 assistant_messages

1. `id` - `bigserial`, PK.
2. `conversation_id` - FK -> `assistant_conversations.id`, CASCADE.
3. `role` - enum-like text (`user`, `assistant`, `system`).
4. `content` - text.
5. `product_ids_context` - integer array, nullable. Stores the product IDs that were sent as context for this message (for auditability).
6. `tokens_in` - nullable integer. Input tokens consumed by this message.
7. `tokens_out` - nullable integer. Output tokens generated for this response.
8. `latency_ms` - nullable integer. Round-trip time to LLM in milliseconds.
9. `status` - varchar(12), default `'completed'`. Tracks async response generation state. One of: `processing`, `completed`, `failed`. Indexed for polling queries.
10. `created_at`.

**Status field purpose:** When Gemini fails and the response falls back to an async OpenRouter Celery task, the message is created with `status='processing'`. The frontend polls `GET /api/v1/assistant/conversations/{id}/` until the status transitions to `completed` or `failed`.

### 12.3 assistant_rate_limits

1. `id` - `bigserial`, PK.
2. `user_id` - FK -> `users.id`, nullable (null = anonymous/IP-based).
3. `ip_address` - inet, nullable. For anonymous user rate limiting.
4. `date` - date. The calendar day this quota applies to.
5. `request_count` - integer, default 0. Number of AI requests made today.
6. `tokens_used` - integer, default 0. Total tokens consumed today.
7. `created_at`, `updated_at`.
8. Unique constraint: `(user_id, date)` or `(ip_address, date)`.

**Indexes:**
- `assistant_conversations`: index on `user_id`, index on `created_at`.
- `assistant_messages`: index on `conversation_id`, index on `created_at`, index on `status`.
- `assistant_rate_limits`: unique index on `(user_id, date)`, index on `(ip_address, date)`.

## 13. Validation Checklist

1. Domain identity is `dlild.com`.
2. Categories are static and restricted to the 12 Arabic taxonomy values.
3. `products` includes `deal_expires_at` and deal filter field (`deal_status`).
4. `price_history` includes `deal_expires_at` and remains append-only.
5. Non-discounted products are valid (`discount_percentage = 0`, `deal_status = 'standard'`).
6. Proxy tables/fields are removed.
7. `scraper_logs` includes `tls_profile` and `user_agent_hash`.
8. `users`, `favorites`, and `admin_audit_logs` are present.
9. Affiliate tables and indexes are fully documented.
10. AI tables are activated under Phase 8 scope (assistant_conversations, assistant_messages, assistant_rate_limits).
