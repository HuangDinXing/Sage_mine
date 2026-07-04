from agents.tools.image.assess_image_quality import _describe


class TestDescribe:
    def test_at_threshold_returns_sharp(self) -> None:
        assert "sharp" in _describe(0.6)

    def test_below_threshold_returns_blurry(self) -> None:
        assert "blurry" in _describe(0.3)
