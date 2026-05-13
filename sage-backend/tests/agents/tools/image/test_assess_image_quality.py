from agents.tools.image.assess_image_quality import _describe


class TestDescribe:
    def test_above_threshold_returns_clear(self) -> None:
        assert "清晰" in _describe(0.85)

    def test_at_threshold_returns_clear(self) -> None:
        assert "清晰" in _describe(0.6)

    def test_below_threshold_returns_blurry(self) -> None:
        assert "模糊" in _describe(0.3)

    def test_score_embedded_in_output(self) -> None:
        assert "0.85" in _describe(0.85)
        assert "0.30" in _describe(0.3)
