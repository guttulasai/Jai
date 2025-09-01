# modular/tests/test_print_scraper_urls_cli.py

import sys
import tempfile
import json
import subprocess
from pathlib import Path

def test_print_scraper_urls_generates_and_diffs(tmp_path):
    selectors_path = tmp_path / "selectors.json"
    selectors_path.write_text(json.dumps({
        "TestScraper": {
            "search_url_pattern": "https://example.com/search?loc={location}&in={checkin}&out={checkout}&g={guests}&r={rooms}"
        }
    }), encoding="utf-8")

    script_path = Path("tools") / "print_scraper_urls.py"
    cmd = [
        sys.executable, str(script_path),
        "Goa", "2025-09-01", "2025-09-05", "2", "--diff"
    ]
    env = {**dict(PATH=str(Path.cwd())), **dict(SELECTORS_PATH=str(selectors_path))}
    result = subprocess.run(cmd, capture_output=True, text=True, env=env)
    assert result.returncode == 0
    assert "TestScraper" in result.stdout
    assert "Goa" in result.stdout
