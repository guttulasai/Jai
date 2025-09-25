
# 📍 Route Map

This document lists all HTTP endpoints across services, their methods, request/response schemas, and purpose.

---

## **Gateway Service**

| Method | Path               | Request Body Schema | Query Params | Response Schema   | Purpose |
|--------|--------------------|---------------------|--------------|-------------------|---------|
| GET    | `/health`          | —                   | —            | `HealthResponse`  | Health check |
| POST   | `/chat`            | `ChatRequest`       | —            | `ChatResponse`    | Send a chat message to the LLM service |
| GET    | `/travel/suggest`  | —                   | `query`      | `SuggestResponse` | Get travel suggestions from scrapers |

---

## **LLM Service**

| Method | Path           | Request Body Schema | Response Schema | Purpose |
|--------|----------------|---------------------|-----------------|---------|
| GET    | `/health`      | —                   | `HealthResponse`| Health check |
| POST   | `/chat`        | `ChatRequest`       | `ChatResponse`  | Generate a non‑streaming chat reply |
| POST   | `/chat/stream` | `ChatRequest`       | SSE stream      | Stream chat reply chunks |

---

## **Scraper Service**

| Method | Path      | Request Body Schema | Query Params | Response Schema   | Purpose |
|--------|-----------|---------------------|--------------|-------------------|---------|
| GET    | `/health` | —                   | —            | `HealthResponse`  | Health check |
| GET    | `/suggest`| —                   | `query`      | `SuggestResponse` | Aggregate travel suggestions from multiple scrapers |

---

## **Verification Service**

| Method | Path      | Request Body Schema       | Response Schema       | Purpose |
|--------|-----------|---------------------------|-----------------------|---------|
| GET    | `/health` | —                         | `HealthResponse`      | Health check |
| POST   | `/verify` | `VerificationRequest`     | `VerificationResponse`| Validate chat or suggestion responses |

---
