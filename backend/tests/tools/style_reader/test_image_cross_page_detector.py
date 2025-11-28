from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

from agents.style_reader.cross_page_models import (
    CrossPageElement,
    ElementType,
    ImageInfo,
)
from agents.style_reader.image_cross_page_detector import ImageCrossPageDetector

# Test constants
DEFAULT_X_TOLERANCE = 10.0
DEFAULT_WIDTH_TOLERANCE = 0.1
CUSTOM_X_TOLERANCE = 15.0
CUSTOM_WIDTH_TOLERANCE = 0.2
DEFAULT_PAGE_HEIGHT = 842.0


class TestImageCrossPageDetector:
    """圖片跨頁偵測器測試"""

    @pytest.fixture
    def detector(self) -> ImageCrossPageDetector:
        """建立測試用的圖片跨頁偵測器實例"""
        return ImageCrossPageDetector(
            x_tolerance=10.0,
            width_tolerance=0.1,
        )

    def test_initialization(self, detector: ImageCrossPageDetector) -> None:
        """測試偵測器初始化"""
        assert detector.x_tolerance == 10.0
        assert detector.width_tolerance == 0.1

    def test_initialization_custom_values(self) -> None:
        """測試自訂初始化參數"""
        detector = ImageCrossPageDetector(
            x_tolerance=15.0,
            width_tolerance=0.2,
        )
        assert detector.x_tolerance == 15.0
        assert detector.width_tolerance == 0.2

    def test_detect_file_not_found(self, detector: ImageCrossPageDetector) -> None:
        """測試偵測不存在的檔案"""
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detector.detect("/nonexistent/file.pdf")

    def test_detect_with_path_object(self, detector: ImageCrossPageDetector) -> None:
        """測試使用 Path 物件偵測檔案"""
        non_existent_path = Path("/nonexistent/file.pdf")
        with pytest.raises(FileNotFoundError, match="PDF 檔案不存在"):
            detector.detect(non_existent_path)

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_invalid_pdf(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測無效的 PDF 檔案"""
        fake_pdf = tmp_path / "invalid.pdf"
        fake_pdf.write_text("not a pdf")

        mock_pymupdf_open.side_effect = Exception("Invalid PDF")

        with pytest.raises(ValueError, match="無法開啟 PDF 檔案"):
            detector.detect(fake_pdf)

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_empty_pdf(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測空 PDF (無圖片)"""
        test_pdf = tmp_path / "empty.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)
        mock_doc.__iter__ = Mock(return_value=iter([]))

        mock_page1 = MagicMock()
        mock_page1.get_image_info.return_value = []
        mock_page1.rect.height = 842.0

        mock_page2 = MagicMock()
        mock_page2.get_image_info.return_value = []
        mock_page2.rect.height = 842.0

        mock_doc.__getitem__ = Mock(side_effect=[mock_page1, mock_page2])

        mock_pymupdf_open.return_value = mock_doc

        cross_page_images, total_images = detector.detect(test_pdf)

        assert total_images == 0
        assert len(cross_page_images) == 0

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_no_cross_page_images(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測無跨頁圖片的 PDF"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁有圖片在頁面中間
        mock_page1 = MagicMock()
        mock_page1.get_image_info.return_value = [
            {"bbox": (100, 200, 300, 400), "xref": 1},  # 在頁面中間
        ]
        mock_page1.rect.height = 842.0

        # 第二頁有圖片在頁面中間
        mock_page2 = MagicMock()
        mock_page2.get_image_info.return_value = [
            {"bbox": (100, 300, 300, 500), "xref": 2},  # 在頁面中間
        ]
        mock_page2.rect.height = 842.0

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_images, total_images = detector.detect(test_pdf)

        assert total_images == 2
        assert len(cross_page_images) == 0

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_cross_page_image_same_xref(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測同一 xref 的跨頁圖片"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        page_height = 842.0
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁圖片在底部 (> 80% 頁高)
        mock_page1 = MagicMock()
        mock_page1.get_image_info.return_value = [
            {"bbox": (100, 700, 300, 842), "xref": 1},  # 底部
        ]
        mock_page1.rect.height = page_height

        # 第二頁圖片在頂部 (< 20% 頁高), 相同 xref
        mock_page2 = MagicMock()
        mock_page2.get_image_info.return_value = [
            {"bbox": (100, 0, 300, 150), "xref": 1},  # 頂部, 同一 xref
        ]
        mock_page2.rect.height = page_height

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_images, total_images = detector.detect(test_pdf)

        assert total_images == 2
        assert len(cross_page_images) == 1
        assert cross_page_images[0].element_type == ElementType.IMAGE
        assert cross_page_images[0].start_page == 1
        assert cross_page_images[0].end_page == 2

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_cross_page_image_aligned_position(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試偵測位置對齊的跨頁圖片 (不同 xref 但位置相近)"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        page_height = 842.0
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁圖片在底部
        mock_page1 = MagicMock()
        mock_page1.get_image_info.return_value = [
            {"bbox": (100, 700, 300, 842), "xref": 1},
        ]
        mock_page1.rect.height = page_height

        # 第二頁圖片在頂部, 不同 xref 但 x 對齊且寬度相近
        mock_page2 = MagicMock()
        mock_page2.get_image_info.return_value = [
            {"bbox": (105, 0, 305, 150), "xref": 2},  # x 差 5, 寬度相同
        ]
        mock_page2.rect.height = page_height

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_images, total_images = detector.detect(test_pdf)

        assert total_images == 2
        assert len(cross_page_images) == 1

    @patch("agents.style_reader.image_cross_page_detector.pymupdf.open")
    def test_detect_no_cross_page_misaligned(
        self,
        mock_pymupdf_open: Mock,
        detector: ImageCrossPageDetector,
        tmp_path: Path,
    ) -> None:
        """測試不對齊的圖片不被視為跨頁"""
        test_pdf = tmp_path / "test.pdf"
        test_pdf.write_text("fake pdf")

        page_height = 842.0
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=2)

        # 第一頁圖片在底部
        mock_page1 = MagicMock()
        mock_page1.get_image_info.return_value = [
            {"bbox": (100, 700, 300, 842), "xref": 1},
        ]
        mock_page1.rect.height = page_height

        # 第二頁圖片在頂部, 但 x 位置相差太大
        mock_page2 = MagicMock()
        mock_page2.get_image_info.return_value = [
            {"bbox": (200, 0, 400, 150), "xref": 2},  # x 差 100, 超過容差
        ]
        mock_page2.rect.height = page_height

        def getitem(index: int) -> MagicMock:
            return [mock_page1, mock_page2][index]

        mock_doc.__getitem__ = Mock(side_effect=getitem)

        mock_pymupdf_open.return_value = mock_doc

        cross_page_images, total_images = detector.detect(test_pdf)

        assert total_images == 2
        assert len(cross_page_images) == 0

    def test_is_cross_page_image_same_xref(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試相同 xref 的圖片判斷"""
        img1 = ImageInfo(
            page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142
        )
        img2 = ImageInfo(page=2, bbox=(100, 0, 300, 150), xref=1, width=200, height=150)

        result = detector._is_cross_page_image(img1, img2)

        assert result is True

    def test_is_cross_page_image_aligned(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試位置對齊且寬度相近的圖片判斷"""
        img1 = ImageInfo(
            page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142
        )
        img2 = ImageInfo(page=2, bbox=(105, 0, 305, 150), xref=2, width=200, height=150)

        result = detector._is_cross_page_image(img1, img2)

        assert result is True

    def test_is_cross_page_image_misaligned_x(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試 x 位置不對齊的圖片判斷"""
        img1 = ImageInfo(
            page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142
        )
        img2 = ImageInfo(page=2, bbox=(200, 0, 400, 150), xref=2, width=200, height=150)

        result = detector._is_cross_page_image(img1, img2)

        assert result is False

    def test_is_cross_page_image_different_width(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試寬度差異過大的圖片判斷"""
        img1 = ImageInfo(
            page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142
        )
        img2 = ImageInfo(page=2, bbox=(100, 0, 350, 150), xref=2, width=250, height=150)

        result = detector._is_cross_page_image(img1, img2)

        # 寬度差 50/200 = 25% > 10% 容差
        assert result is False

    def test_is_cross_page_image_zero_width(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試零寬度圖片的判斷"""
        img1 = ImageInfo(page=1, bbox=(100, 100, 100, 200), xref=1, width=0, height=100)
        img2 = ImageInfo(page=2, bbox=(100, 0, 200, 100), xref=2, width=100, height=100)

        result = detector._is_cross_page_image(img1, img2)

        assert result is False

    def test_find_matching_images_empty(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試空列表的匹配"""
        matches = detector._find_matching_images([], [], 842.0)
        assert matches == []

    def test_find_matching_images_no_bottom_images(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試當前頁無底部圖片"""
        current = [
            ImageInfo(page=1, bbox=(100, 200, 300, 400), xref=1, width=200, height=200)
        ]
        next_page = [
            ImageInfo(page=2, bbox=(100, 0, 300, 150), xref=1, width=200, height=150)
        ]

        matches = detector._find_matching_images(current, next_page, 842.0)

        assert len(matches) == 0

    def test_find_matching_images_no_top_images(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試下一頁無頂部圖片"""
        current = [
            ImageInfo(page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142)
        ]
        next_page = [
            ImageInfo(page=2, bbox=(100, 300, 300, 500), xref=1, width=200, height=200)
        ]

        matches = detector._find_matching_images(current, next_page, 842.0)

        assert len(matches) == 0

    def test_find_matching_images_success(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試成功找到匹配的圖片對"""
        current = [
            ImageInfo(page=1, bbox=(100, 700, 300, 842), xref=1, width=200, height=142)
        ]
        next_page = [
            ImageInfo(page=2, bbox=(100, 0, 300, 150), xref=1, width=200, height=150)
        ]

        matches = detector._find_matching_images(current, next_page, 842.0)

        assert len(matches) == 1
        assert matches[0][0].xref == 1
        assert matches[0][1].xref == 1

    def test_extract_all_images_empty_doc(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試空文件的圖片提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=0)

        images = detector._extract_all_images(mock_doc)

        assert images == []

    def test_extract_all_images_no_images(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試無圖片頁面的圖片提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = MagicMock()
        mock_page.get_image_info.return_value = []

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        images = detector._extract_all_images(mock_doc)

        assert images == []

    def test_extract_all_images_success(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試成功提取圖片"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = MagicMock()
        mock_page.get_image_info.return_value = [
            {"bbox": (100, 200, 300, 400), "xref": 1},
            {"bbox": (50, 500, 250, 700), "xref": 2},
        ]

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        images = detector._extract_all_images(mock_doc)

        assert len(images) == 2
        assert images[0].page == 1
        assert images[0].xref == 1
        assert images[0].width == 200
        assert images[0].height == 200
        assert images[1].xref == 2

    def test_extract_all_images_missing_bbox(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試缺少 bbox 的圖片不會被提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = MagicMock()
        mock_page.get_image_info.return_value = [
            {"xref": 1},  # 缺少 bbox
            {"bbox": (100, 200, 300, 400), "xref": 2},
        ]

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        images = detector._extract_all_images(mock_doc)

        assert len(images) == 1
        assert images[0].xref == 2

    def test_extract_all_images_missing_xref(
        self,
        detector: ImageCrossPageDetector,
    ) -> None:
        """測試缺少 xref 的圖片不會被提取"""
        mock_doc = MagicMock()
        mock_doc.__len__ = Mock(return_value=1)

        mock_page = MagicMock()
        mock_page.get_image_info.return_value = [
            {"bbox": (100, 200, 300, 400)},  # 缺少 xref
            {"bbox": (50, 500, 250, 700), "xref": 2},
        ]

        mock_doc.__getitem__ = Mock(return_value=mock_page)

        images = detector._extract_all_images(mock_doc)

        # xref 預設為 0, 所以不會被過濾
        assert len(images) == 1
        assert images[0].xref == 2
