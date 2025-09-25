# scraper_service/tools/compare.py

"""
Shim module so that legacy tests referring to `scraper_service.tools.compare`
still work. All logic lives in `scraper_service.compare`.
"""

try:
    from modular.scraper_service.compare import *  # re‑export everything
except ModuleNotFoundError:
    from scraper_service.compare import *  # re‑export everything
