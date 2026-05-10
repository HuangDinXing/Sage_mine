from agents.tools.image_reader.assess_image_quality import (
    _DESC_BLURRY,
    _DESC_CLEAR,
    _DESC_MEDIUM,
    _LEVEL_BLURRY,
    _LEVEL_CLEAR,
    _LEVEL_MEDIUM,
    _classify_clarity,
)

# =============================================================================
# Tests
# =============================================================================


class TestClassifyClarity:
    def test_all_thresholds_pass_returns_clear(self) -> None:
        assert _classify_clarity(piqe_score=10, brisque_score=20, cpbd_score=0.8) == (
            _LEVEL_CLEAR,
            _DESC_CLEAR,
        )

    def test_clear_boundary_inclusive(self) -> None:
        # piqe == 20, brisque == 30, cpbd == 0.6 — all on the inclusive edge
        assert _classify_clarity(piqe_score=20, brisque_score=30, cpbd_score=0.6) == (
            _LEVEL_CLEAR,
            _DESC_CLEAR,
        )

    def test_one_score_in_medium_range_returns_medium(self) -> None:
        # piqe in medium range, others would-be-clear → medium wins
        assert _classify_clarity(piqe_score=30, brisque_score=20, cpbd_score=0.8) == (
            _LEVEL_MEDIUM,
            _DESC_MEDIUM,
        )

    def test_cpbd_in_medium_band_returns_medium(self) -> None:
        # cpbd between 0.4 and 0.6 (inclusive low, exclusive high) and other scores fail clear
        assert _classify_clarity(piqe_score=40, brisque_score=70, cpbd_score=0.5) == (
            _LEVEL_MEDIUM,
            _DESC_MEDIUM,
        )

    def test_all_scores_outside_medium_returns_blurry(self) -> None:
        # piqe > 35, brisque > 60, cpbd < 0.4 — none of the medium-OR conditions trip
        assert _classify_clarity(piqe_score=80, brisque_score=90, cpbd_score=0.1) == (
            _LEVEL_BLURRY,
            _DESC_BLURRY,
        )

    def test_cpbd_at_clear_threshold_with_failing_others_is_medium(self) -> None:
        # cpbd == 0.6 alone does not satisfy the medium OR-band (which excludes 0.6),
        # but piqe == 35 trips the medium piqe threshold
        assert _classify_clarity(piqe_score=35, brisque_score=70, cpbd_score=0.6) == (
            _LEVEL_MEDIUM,
            _DESC_MEDIUM,
        )
