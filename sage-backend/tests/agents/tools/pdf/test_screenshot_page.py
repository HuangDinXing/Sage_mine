import base64
from pathlib import Path

import pymupdf
import pytest

from agents.tools.pdf.screenshot_page import (
    _MAX_EDGE_PX_BY_PROVIDER,
    _MAX_EDGE_PX_DEFAULT,
    _screenshot_page_impl,
)
from schemas.provider.provider import LLMProvider

_A4_WIDTH = 595
_A4_HEIGHT = 842
_CAP_DEFAULT = 1568
_CAP_GEMINI = 2304


@pytest.fixture
def pdf_path(tmp_path: Path) -> Path:
    path = tmp_path / "thesis.pdf"
    with pymupdf.open() as doc:
        page = doc.new_page(width=_A4_WIDTH, height=_A4_HEIGHT)
        page.insert_text((72, 100), "Sample thesis page")
        doc.save(path)
    return path


def _rendered_size(data_url: str) -> tuple[int, int]:
    png_bytes = base64.b64decode(data_url.removeprefix("data:image/png;base64,"))
    pixmap = pymupdf.Pixmap(png_bytes)
    return pixmap.width, pixmap.height


class TestScreenshotPageImpl:
    def test_returns_png_data_url(self, pdf_path: Path) -> None:
        result = _screenshot_page_impl(pdf_path, 1, annotate=False, max_edge_px=1568)

        assert result.startswith("data:image/png;base64,")

    def test_a4_render_is_bounded_by_max_edge(self, pdf_path: Path) -> None:
        # A4 at 200 DPI would be 2338px tall; the cap must win.
        result = _screenshot_page_impl(
            pdf_path,
            1,
            annotate=False,
            max_edge_px=_CAP_DEFAULT,
        )

        width, height = _rendered_size(result)
        assert height == _CAP_DEFAULT
        # pymupdf rounds pixel dimensions up; allow the off-by-one.
        assert width == pytest.approx(_CAP_DEFAULT / _A4_HEIGHT * _A4_WIDTH, abs=1)

    def test_gemini_ceiling_delivers_higher_resolution(self, pdf_path: Path) -> None:
        result = _screenshot_page_impl(
            pdf_path,
            1,
            annotate=False,
            max_edge_px=_CAP_GEMINI,
        )

        _, height = _rendered_size(result)
        assert height == _CAP_GEMINI

    def test_small_page_is_bounded_by_dpi_not_max_edge(self, tmp_path: Path) -> None:
        path = tmp_path / "small.pdf"
        with pymupdf.open() as doc:
            doc.new_page(width=200, height=300)
            doc.save(path)

        result = _screenshot_page_impl(path, 1, annotate=False, max_edge_px=1568)

        width, height = _rendered_size(result)
        # 200 DPI = zoom 200/72; nowhere near the pixel cap. pymupdf rounds
        # pixel dimensions up; allow the off-by-one.
        assert height == pytest.approx(300 * 200 / 72, abs=1)
        assert width == pytest.approx(200 * 200 / 72, abs=1)

    def test_annotate_still_returns_data_url(self, pdf_path: Path) -> None:
        result = _screenshot_page_impl(pdf_path, 1, annotate=True, max_edge_px=1568)

        assert result.startswith("data:image/png;base64,")

    def test_page_out_of_range_returns_error(self, pdf_path: Path) -> None:
        result = _screenshot_page_impl(pdf_path, 5, annotate=False, max_edge_px=1568)

        assert result.startswith("Error:")
        assert "[1, 1]" in result


class TestProviderCeilings:
    def test_google_gets_the_gemini_tile_ceiling(self) -> None:
        assert _MAX_EDGE_PX_BY_PROVIDER[LLMProvider.GOOGLE] == 3 * 768

    def test_unmapped_providers_fall_back_to_default(self) -> None:
        assert (
            _MAX_EDGE_PX_BY_PROVIDER.get(LLMProvider.OPENAI, _MAX_EDGE_PX_DEFAULT)
            == _MAX_EDGE_PX_DEFAULT
        )
        assert (
            _MAX_EDGE_PX_BY_PROVIDER.get(None, _MAX_EDGE_PX_DEFAULT)
            == _MAX_EDGE_PX_DEFAULT
        )
