# modular/tests/test_merge_suggestions_truncation.py

try:
    from modular.scraper_service.app import merge_suggestions
except ModuleNotFoundError:
    from scraper_service.app import merge_suggestions

def test_merge_suggestions_top_spots_truncated_to_5():
    src1 = [{"city": "X", "country": "Y", "score": 1.0, "top_spots": ["A","B","C","D","E"]}]
    src2 = [{"city": "X", "country": "Y", "score": 0.8, "top_spots": ["F","G","H"]}]
    merged = merge_suggestions(src1, src2)
    assert len(merged) == 1
    assert len(merged[0].top_spots) == 5
    # Order preserves first-seen, deduped
    assert merged[0].top_spots[:3] == ["A", "B", "C"]
