# modular/tests/test_selectors_placeholders.py

import json
import re
from pathlib import Path

def test_selectors_placeholders_match_expected():
    selectors_path = Path(__file__).parent.parent / "scraper_service" / "selectors.json"
    data = json.loads(selectors_path.read_text(encoding="utf-8"))
    expected_placeholders = {"location", "checkin", "checkout", "guests", "rooms"}
    pattern = re.compile(r"{(\w+)}")

    for scraper, cfg in data.items():
        pattern_str = cfg.get("search_url_pattern", "")
        found = set(pattern.findall(pattern_str))
        assert found <= expected_placeholders, f"{scraper} has unexpected placeholders: {found - expected_placeholders}"
