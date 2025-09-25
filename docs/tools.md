# 🖥 CLI Tools

This document describes the command‑line utilities available in the repo.

---

## tools/print_scraper_urls.py

**Purpose:**  
Generate and optionally diff hotel search URLs for each scraper based on `selectors.json`.

**Usage:**
```bash
python tools/print_scraper_urls.py <location> <checkin> <checkout> <guests> [--only SCRAPER1 SCRAPER2 ...] [--diff]
```
**Example:**
```bash
python tools/print_scraper_urls.py Goa 2025-09-01 2025-09-05 2 --diff
```
**Flags:**
- **--only**: Limit output to specific scrapers.
- **--diff**: Show query parameter and path segment differences between scrapers.