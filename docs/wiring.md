# 🔌 Service Wiring Diagram

This document shows how services interact and the data flow between them.

---

## High-Level Flow

```mermaid
flowchart LR
    UI[UI Client] --> GW[Gateway Service]
    GW -- POST /chat --> LLM[LLM Service]
    GW -- GET /travel/suggest --> SCR[Scraper Service]
    SCR -- POST /verify --> VER[Verification Service]
```
---

## Details
- **Gateway Service**
  - Acts as the single entry point for the UI.
  - For `/chat`, calls LLM Service `/chat` or `/chat/stream`.
  - For `/travel/suggest`, calls Scraper Service `/suggest` and then Verification Service `/verify`.
- **LLM Service**
  - Generates replies for chat requests.
  - Supports both synchronous and streaming responses.
- **Scraper Service**
  - Aggregates suggestions from multiple scraper modules (agoda, goibibo, makemytrip, my_scraper).
  - Merges, deduplicates, and ranks results.
  - Sends merged results to Verification Service.
- **Verification Service**
  - Validates shape and quality of responses.
  - Returns `ok` flag and list of issues.

---

## Environment Variables
| Variable                   | Purpose                                           |
|----------------------------|---------------------------------------------------|
| `LLM_SERVICE_URL`          | Gateway → LLM endpoint                            |
| `SCRAPER_SERVICE_URL`      | Gateway → Scraper endpoint                        |
| `VERIFICATION_SERVICE_URL` | Gateway/Scraper → Verification endpoint           |
| `USE_LIVE_SCRAPERS`        | Toggle between stub and live scraping             |
