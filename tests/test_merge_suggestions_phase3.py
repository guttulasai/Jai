# modular/tests/test_merge_suggestions_phase3.py

try:
    from modular.scraper_service.app import merge_suggestions
except ModuleNotFoundError:
    from scraper_service.app import merge_suggestions

def test_merge_suggestions_score_vs_spots():
    src1 = [{"city": "A", "country": "X", "score": 1.0, "top_spots": ["s1"]}]
    src2 = [{"city": "B", "country": "X", "score": 0.5, "top_spots": ["s1", "s2", "s3"]}]
    src3 = [{"city": "A", "country": "X", "score": 0.5, "top_spots": ["s2"]}]

    score_ranked = merge_suggestions(src1, src2, src3, rank_strategy="score")
    spots_ranked = merge_suggestions(src1, src2, src3, rank_strategy="spots")

    # Score ranking: A should be first (merged score higher)
    assert score_ranked[0].city == "A"
    # Spots ranking: B should be first (more top_spots)
    assert spots_ranked[0].city == "B"

def test_merge_suggestions_deduplication_and_score_merge():
    src1 = [{"city": "A", "country": "X", "score": 1.0, "top_spots": ["s1"]}]
    src2 = [{"city": "A", "country": "X", "score": 0.5, "top_spots": ["s2"]}]
    merged = merge_suggestions(src1, src2)
    assert len(merged) == 1
    assert merged[0].score > 1.0
    assert set(merged[0].top_spots) == {"s1", "s2"}
