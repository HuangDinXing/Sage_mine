"""使用 PyMuPDF 偵測 PDF 中圖片是否跨頁"""

from pathlib import Path

import pymupdf

from .cross_page_models import (
    CrossPageElement,
    ElementType,
    ImageInfo,
)


class ImageCrossPageDetector:
    """圖片跨頁偵測器

    使用 PyMuPDF 分析 PDF 中的圖片, 判斷是否有跨頁的情況.
    跨頁判斷邏輯: 同一張圖片同時存在於相鄰的兩頁.
    """

    def __init__(
        self,
        x_tolerance: float = 10.0,
        width_tolerance: float = 0.1,
    ) -> None:
        """初始化圖片跨頁偵測器

        Args:
            x_tolerance: 水平位置對齊容差 (像素)
            width_tolerance: 寬度比例容差 (0.1 = 10%)
        """
        self.x_tolerance = x_tolerance
        self.width_tolerance = width_tolerance

    def detect(self, pdf_path: str | Path) -> tuple[list[CrossPageElement], int]:
        """偵測 PDF 中的跨頁圖片

        Args:
            pdf_path: PDF 檔案路徑

        Returns:
            tuple: (跨頁圖片列表, 圖片總數)

        Raises:
            FileNotFoundError: 當 PDF 檔案不存在時
            ValueError: 當檔案無法開啟時
        """
        pdf_path = Path(pdf_path)
        if not pdf_path.exists():
            msg = f"PDF 檔案不存在: {pdf_path}"
            raise FileNotFoundError(msg)

        try:
            doc = pymupdf.open(pdf_path)
        except Exception as e:
            msg = f"無法開啟 PDF 檔案 {pdf_path}: {e}"
            raise ValueError(msg) from e

        try:
            # 收集所有頁面的圖片資訊
            all_images = self._extract_all_images(doc)
            total_images = len(all_images)

            # 偵測跨頁圖片
            cross_page_images = self._find_cross_page_images(all_images, doc)

            return cross_page_images, total_images
        finally:
            doc.close()

    def _extract_all_images(self, doc: pymupdf.Document) -> list[ImageInfo]:
        """提取所有頁面的圖片資訊

        Args:
            doc: PyMuPDF 文件物件

        Returns:
            所有圖片的資訊列表
        """
        all_images: list[ImageInfo] = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用 get_image_info 取得圖片的位置資訊
            image_list = page.get_image_info(xrefs=True)

            for img_info in image_list:
                bbox = img_info.get("bbox")
                xref = img_info.get("xref", 0)

                if bbox and xref:
                    image = ImageInfo(
                        page=page_num + 1,  # 轉為 1-based
                        bbox=(bbox[0], bbox[1], bbox[2], bbox[3]),
                        xref=xref,
                        width=bbox[2] - bbox[0],
                        height=bbox[3] - bbox[1],
                    )
                    all_images.append(image)

        return all_images

    def _find_cross_page_images(
        self,
        images: list[ImageInfo],
        doc: pymupdf.Document,
    ) -> list[CrossPageElement]:
        """找出跨頁的圖片

        跨頁判斷邏輯:
        1. 相鄰頁面 (page N 和 page N+1) 都有圖片
        2. 兩個圖片的 xref 相同 (同一張圖片)
        3. 或者兩個圖片的水平位置對齊且寬度相近

        Args:
            images: 所有圖片資訊
            doc: PyMuPDF 文件物件

        Returns:
            跨頁圖片元素列表
        """
        cross_page_elements: list[CrossPageElement] = []

        # 按頁碼分組
        images_by_page: dict[int, list[ImageInfo]] = {}
        for img in images:
            if img.page not in images_by_page:
                images_by_page[img.page] = []
            images_by_page[img.page].append(img)

        # 追蹤已處理的圖片對
        processed_pairs: set[tuple[int, int, int, int]] = set()

        # 檢查相鄰頁面
        for page_num in sorted(images_by_page.keys()):
            next_page = page_num + 1
            if next_page not in images_by_page:
                continue

            page_height = doc[page_num - 1].rect.height
            matches = self._find_matching_images(
                images_by_page[page_num],
                images_by_page[next_page],
                page_height,
            )

            for curr_img, next_img in matches:
                pair_key = (page_num, next_page, curr_img.xref, next_img.xref)
                if pair_key not in processed_pairs:
                    processed_pairs.add(pair_key)
                    element = CrossPageElement(
                        element_type=ElementType.IMAGE,
                        start_page=page_num,
                        end_page=next_page,
                        bbox_start=curr_img.bbox,
                        bbox_end=next_img.bbox,
                        description=f"跨頁圖片 (第 {page_num}-{next_page} 頁)",
                    )
                    cross_page_elements.append(element)

        return cross_page_elements

    def _find_matching_images(
        self,
        current_page_images: list[ImageInfo],
        next_page_images: list[ImageInfo],
        page_height: float,
    ) -> list[tuple[ImageInfo, ImageInfo]]:
        """找出當前頁和下一頁中匹配的跨頁圖片對

        Args:
            current_page_images: 當前頁的圖片列表
            next_page_images: 下一頁的圖片列表
            page_height: 頁面高度

        Returns:
            匹配的圖片對列表
        """
        matches: list[tuple[ImageInfo, ImageInfo]] = []

        for curr_img in current_page_images:
            # 檢查是否在頁面底部 (底部 20% 區域)
            if curr_img.bbox[3] < page_height * 0.8:
                continue

            for next_img in next_page_images:
                # 檢查是否在頁面頂部 (頂部 20% 區域)
                if next_img.bbox[1] > page_height * 0.2:
                    continue

                if self._is_cross_page_image(curr_img, next_img):
                    matches.append((curr_img, next_img))

        return matches

    def _is_cross_page_image(
        self,
        img1: ImageInfo,
        img2: ImageInfo,
    ) -> bool:
        """判斷兩個圖片是否為同一張跨頁圖片

        判斷條件:
        1. xref 相同 (同一張圖片被分割)
        2. 或水平位置對齊且寬度相近 (視覺上連續的圖片)

        Args:
            img1: 第一頁的圖片
            img2: 第二頁的圖片

        Returns:
            是否為跨頁圖片
        """
        # 條件 1: xref 相同
        if img1.xref == img2.xref and img1.xref > 0:
            return True

        # 條件 2: 水平位置對齊
        x_aligned = abs(img1.bbox[0] - img2.bbox[0]) <= self.x_tolerance

        # 條件 3: 寬度相近
        if img1.width > 0:
            width_ratio = abs(img1.width - img2.width) / img1.width
            width_similar = width_ratio <= self.width_tolerance
        else:
            width_similar = False

        return x_aligned and width_similar
