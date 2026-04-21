# Scraper Output JSON Schema (Canonical Contract)

Version: 2.2  
Date: 2026-03-18  
Targets: Scraper output (Scrapy pipeline) -> ProductNormalizer -> Django DB (`dlild.com`)

## 1. Purpose

This document defines the canonical JSON contract emitted by the scraper pipeline before persistence.

Goals:

1. Standardize category-wide ingestion payloads for Amazon.sa and Noon.
2. Enforce static Arabic taxonomy mapping at payload-contract level.
3. Guarantee compatibility with `Docs/02 Database_Schema.md`.
4. Support dynamic deal expiration using `deal_expires_at`.
5. Capture anti-ban telemetry for observability without proxies.

## 2. Canonical JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://dlild.com/schemas/scraper-product.schema.json",
  "title": "ScrapedProductPayload",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "platform",
    "source_product_id",
    "source_url",
    "source_category_label",
    "mapped_static_category",
    "title_ar",
    "currency",
    "price_current",
    "discount_percentage",
    "deal_expires_at",
    "image_url",
    "gallery_urls",
    "extraction_meta"
  ],
  "properties": {
    "platform": {
      "type": "string",
      "enum": ["amazon", "noon"]
    },
    "source_product_id": {
      "type": "string",
      "minLength": 3,
      "maxLength": 64,
      "pattern": "^[A-Za-z0-9_-]+$"
    },
    "source_url": {
      "type": "string",
      "format": "uri",
      "maxLength": 1000
    },
    "source_category_label": {
      "type": "string",
      "minLength": 1,
      "maxLength": 255,
      "description": "Raw source category label from Amazon/Noon."
    },
    "mapped_static_category": {
      "type": "string",
      "enum": [
        "جوالات",
        "إلكترونيات",
        "ملابس",
        "جمال وعناية",
        "أحذية",
        "أجهزة منزلية",
        "ساعات",
        "أدوات مطبخ",
        "إكسسوارات الجوالات",
        "مستلزمات أطفال",
        "مستلزمات سيارات",
        "منوعات"
      ]
    },
    "title_ar": {
      "type": "string",
      "minLength": 3,
      "maxLength": 512
    },
    "title_en": {
      "type": ["string", "null"],
      "maxLength": 512
    },
    "description_ar": {
      "type": ["string", "null"],
      "maxLength": 20000
    },
    "brand": {
      "type": ["string", "null"],
      "maxLength": 255
    },
    "currency": {
      "type": "string",
      "enum": ["SAR"]
    },
    "price_current": {
      "type": "integer",
      "minimum": 0,
      "description": "Minor units (halalas)."
    },
    "price_original": {
      "type": ["integer", "null"],
      "minimum": 0,
      "description": "Minor units (halalas). Nullable when no discount exists."
    },
    "discount_percentage": {
      "type": "integer",
      "minimum": 0,
      "maximum": 100,
      "description": "Rounded to nearest integer. Set to 0 for non-deal products."
    },
    "deal_expires_at": {
      "type": ["string", "null"],
      "format": "date-time",
      "description": "ISO 8601 datetime for deal expiration; nullable if unknown/not provided by source."
    },
    "rating_value": {
      "type": ["number", "null"],
      "minimum": 0,
      "maximum": 5
    },
    "rating_count": {
      "type": ["integer", "null"],
      "minimum": 0
    },
    "image_url": {
      "type": "string",
      "format": "uri",
      "maxLength": 1000
    },
    "image_alt_text": {
      "type": ["string", "null"],
      "maxLength": 255
    },
    "gallery_urls": {
      "type": "array",
      "minItems": 0,
      "maxItems": 30,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["url"],
        "properties": {
          "url": {
            "type": "string",
            "format": "uri",
            "maxLength": 1000
          },
          "alt_text": {
            "type": ["string", "null"],
            "maxLength": 255
          },
          "sort_order": {
            "type": "integer",
            "minimum": 0
          }
        }
      }
    },
    "slug": {
      "type": ["string", "null"],
      "maxLength": 180,
      "pattern": "^[a-z0-9]+(?:-[a-z0-9]+)*$"
    },
    "extraction_meta": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "scraped_at",
        "parser_version",
        "tls_profile",
        "user_agent_hash",
        "source_latency_ms"
      ],
      "properties": {
        "scraped_at": {
          "type": "string",
          "format": "date-time"
        },
        "parser_version": {
          "type": "string",
          "maxLength": 64
        },
        "tls_profile": {
          "type": "string",
          "maxLength": 64,
          "description": "JA3/JA4 profile identifier used during extraction."
        },
        "user_agent_hash": {
          "type": "string",
          "maxLength": 128,
          "description": "Hash/fingerprint of user-agent used by the request."
        },
        "source_latency_ms": {
          "type": "integer",
          "minimum": 0
        },
        "http_status": {
          "type": ["integer", "null"],
          "minimum": 100,
          "maximum": 599
        },
        "confidence_score": {
          "type": ["number", "null"],
          "minimum": 0,
          "maximum": 1
        }
      }
    }
  },
  "allOf": [
    {
      "if": {
        "properties": {
          "platform": {
            "const": "amazon"
          }
        },
        "required": ["platform"]
      },
      "then": {
        "properties": {
          "source_product_id": {
            "pattern": "^[A-Z0-9]{10}$",
            "description": "Amazon ASIN format."
          }
        }
      }
    }
  ]
}
```

Note: JSON Schema cross-field comparisons such as `price_original > price_current` are enforced in `ProductNormalizer` because many validators do not support non-standard `$data` semantics consistently.

## 3. Required vs Optional Fields

Required top-level fields:

1. `platform`
2. `source_product_id`
3. `source_url`
4. `source_category_label`
5. `mapped_static_category`
6. `title_ar`
7. `currency`
8. `price_current`
9. `discount_percentage`
10. `deal_expires_at` (field required, value may be `null`)
11. `image_url`
12. `gallery_urls`
13. `extraction_meta`

Optional top-level fields:

1. `title_en`
2. `description_ar`
3. `brand`
4. `price_original`
5. `rating_value`
6. `rating_count`
7. `image_alt_text`
8. `slug`

Required nested fields:

1. `gallery_urls[].url`
2. `extraction_meta.scraped_at`
3. `extraction_meta.parser_version`
4. `extraction_meta.tls_profile`
5. `extraction_meta.user_agent_hash`
6. `extraction_meta.source_latency_ms`

Optional nested fields:

1. `gallery_urls[].alt_text`
2. `gallery_urls[].sort_order`
3. `extraction_meta.http_status`
4. `extraction_meta.confidence_score`

## 4. Field Dictionary (Source -> Validation -> DB Target)

| Field | Source (Amazon/Noon) | Validation Rule | Target DB Column |
|---|---|---|---|
| `platform` | Collector route context | Required, enum `amazon/noon` | `products.platform` |
| `source_product_id` | ASIN/product id from page URL/JSON | Required string, max 64, Amazon ASIN regex when platform=amazon | `products.source_product_id` |
| `source_url` | Canonical product URL | Required, valid URI, <= 1000 chars | `products.source_url` |
| `source_category_label` | Breadcrumb/category text on source page | Required non-empty string, <= 255 | `review_queue.payload_json.source_category_label` (raw) |
| `mapped_static_category` | Taxonomy mapper output | Required enum from 12 Arabic categories | `products.category_id` via lookup on `categories.name_ar` |
| `title_ar` | Product title block | Required, 3..512 | `products.title_ar` |
| `title_en` | Optional translated title | Nullable <= 512 | `products.title_en` |
| `description_ar` | Product description/bullets | Nullable <= 20000 | `products.description_ar` |
| `brand` | Brand/spec section | Nullable <= 255 | `products.brand` |
| `currency` | Currency label/code | Required enum `SAR` | `products.currency` |
| `price_current` | Current listed price | Required integer >= 0 (minor units) | `products.price_current`, `price_history.price_current` |
| `price_original` | Original/list price | Nullable integer >= 0 | `products.price_original`, `price_history.price_original` |
| `discount_percentage` | Normalizer-computed percentage | Required integer 0..100 (0 for non-deals, rounded to nearest integer) | `products.discount_percentage`, `price_history.discount_percentage` |
| `deal_expires_at` | Source offer end date or normalizer inference | Required field; value datetime or null | `products.deal_expires_at`, `price_history.deal_expires_at` |
| `rating_value` | Rating widget | Nullable number 0..5 | `products.rating_value` |
| `rating_count` | Review count text | Nullable integer >= 0 | `products.rating_count` |
| `image_url` | Main hero image | Required URI <= 1000 | `products.image_url` |
| `image_alt_text` | Image alt/title or title fallback | Nullable <= 255 | `products.image_alt_text` |
| `gallery_urls[].url` | Gallery image entries | Required per object, URI <= 1000 | `product_images.image_url` |
| `gallery_urls[].alt_text` | Gallery alt text | Nullable <= 255 | `product_images.alt_text` |
| `gallery_urls[].sort_order` | Gallery ordering index | Integer >= 0 | `product_images.sort_order` |
| `slug` | Normalized SEO slug | Nullable, slug regex | `products.slug` |
| `extraction_meta.scraped_at` | Runtime scrape timestamp | Required RFC3339 datetime | `scraper_logs.created_at` (event reference) |
| `extraction_meta.parser_version` | Parser release identifier | Required <= 64 | `scraper_logs.task_name` metadata / ingestion payload |
| `extraction_meta.tls_profile` | JA3/JA4 profile identifier | Required <= 64 | `scraper_logs.tls_profile` |
| `extraction_meta.user_agent_hash` | Hash of user-agent used | Required <= 128 | `scraper_logs.user_agent_hash` |
| `extraction_meta.source_latency_ms` | Request/parse latency | Required integer >= 0 | `scraper_logs.duration_ms` |
| `extraction_meta.http_status` | Source response status | Nullable int 100..599 | `scraper_logs.http_status` |
| `extraction_meta.confidence_score` | Extraction confidence signal | Nullable number 0..1 | `review_queue.payload_json.confidence_score` |

## 5. ProductNormalizer Rejection Rules

Hard reject (payload must not proceed to upsert):

1. Missing required fields from Section 3.
2. `platform` not in (`amazon`, `noon`).
3. Invalid `mapped_static_category` (outside fixed 12 values).
4. Invalid `source_url` or media URL formats.
5. Negative `price_current`, `price_original`, or `discount_percentage`.
6. Amazon payload with non-ASIN `source_product_id`.
7. `deal_expires_at` present but invalid datetime format.

Soft reject (route to `review_queue`, no direct publish):

1. Category mapper confidence below threshold.
2. Suspicious economics (e.g., extreme discount anomalies).
3. Inconsistent deal logic (`price_original <= price_current` with positive discount).
4. Missing non-critical descriptive fields in high-risk categories.

## 6. Valid Example Payload (Discounted Amazon.sa Product)

```json
{
  "platform": "amazon",
  "source_product_id": "B0ABCDE123",
  "source_url": "https://www.amazon.sa/dp/B0ABCDE123",
  "source_category_label": "Electronics > Headphones",
  "mapped_static_category": "إلكترونيات",
  "title_ar": "سماعة لاسلكية عازلة للضوضاء",
  "title_en": "Wireless Noise Cancelling Headphones",
  "description_ar": "سماعة مع بطارية طويلة ودعم شحن سريع.",
  "brand": "BrandX",
  "currency": "SAR",
  "price_current": 19999,
  "price_original": 29999,
  "discount_percentage": 33,
  "deal_expires_at": "2026-03-25T23:59:59Z",
  "rating_value": 4.5,
  "rating_count": 1280,
  "image_url": "https://images.example.com/hero.jpg",
  "image_alt_text": "سماعة لاسلكية عازلة للضوضاء",
  "gallery_urls": [
    {
      "url": "https://images.example.com/g1.jpg",
      "alt_text": "زاوية أمامية",
      "sort_order": 0
    },
    {
      "url": "https://images.example.com/g2.jpg",
      "alt_text": "زاوية جانبية",
      "sort_order": 1
    }
  ],
  "slug": "wireless-noise-cancelling-headphones",
  "extraction_meta": {
    "scraped_at": "2026-03-18T12:00:00Z",
    "parser_version": "amazon_parser_v2.2.0",
    "tls_profile": "ja4-h2-desktop-chrome-122",
    "user_agent_hash": "sha256:8d4cbf2d6f15258b2bd7f6b3194e96e1",
    "source_latency_ms": 945,
    "http_status": 200,
    "confidence_score": 0.93
  }
}
```

## 7. Implementation Notes

1. Validate payload with Draft 2020-12 schema before ProductNormalizer logic.
2. ProductNormalizer enforces cross-field business rules:
   - `price_original > price_current` to classify active deal.
   - else `discount_percentage` must be normalized to `0`.
3. `mapped_static_category` is resolved to `categories.id` via exact match on Arabic taxonomy.
4. Do not write to DB directly from collectors/parsers; only through normalizer/publisher pipeline.
5. Persist telemetry fields to `scraper_logs` for anti-ban auditing in zero-proxy mode.
