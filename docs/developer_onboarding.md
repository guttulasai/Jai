# 🛠 Developer Onboarding

## Local Setup

1. Clone repo.
2. Copy `.env.sample` → `.env`.
3. Set URLs for `LLM_SERVICE_URL`, `SCRAPER_SERVICE_URL`, `VERIFICATION_SERVICE_URL`.
4. Run `ta init` to generate config.
5. Launch services:
   ```bash
   ta start
   ```
6. Verify all services are healthy:
   ```bash
   curl localhost:3000/health
   ```
---

## Architecture Overview

- UI Client ↔ Gateway
- Gateway → LLM, Scraper, Verification
- Scraper aggregates multiple modules
- Verification ensures schema compliance 

