import statistics
from collections.abc import Sequence
from pathlib import Path

import pdfplumber
from pdfplumber.page import Page

from .models import (
    ParagraphStyle,
    ThesisStyle,
)


class StyleReader:
    INDENTATION_TOLERANCE: float = 5.0  # 縮排判斷的容差 (像素)

    FONT_SIZE_CHANGE_THRESHOLD: float = 1.0  # 字體大小變化閾值 (pt)

    DEFAULT_LINE_HEIGHT: float = 12.0  # 默認平均行高 (pt)，當無法計算時使用

    DEDUPE_TOLERANCE: float = 1.0  # 字元去重容差 (像素)

    def __init__(
        self,
        y_tolerance: float = 3.0,
        x_tolerance: float = 3.0,
        paragraph_spacing_factor: float = 1.8,
    ) -> None:
        """
        初始化樣式讀取器

        Args:
            y_tolerance: 垂直方向的容差，用於分組為同一行（像素）
            x_tolerance: 水平方向的容差，用於分組為同一個字（像素）
            paragraph_spacing_factor: 段落間距因子，用於判斷行間距是否足以
                判定為新段落。實際閾值 = 平均行高 × 此因子
        """
        self.y_tolerance: float = y_tolerance
        self.x_tolerance: float = x_tolerance
        self.paragraph_spacing_factor: float = paragraph_spacing_factor

    def read(self, file_path: str | Path) -> ThesisStyle:
        """讀取整個 PDF 檔案，提取所有段落資訊

        Args:
            file_path: PDF 檔案路徑（絕對或相對路徑）

        Returns:
            ThesisStyle: 文件讀取結果，包含所有頁面的段落列表

        Raises:
            FileNotFoundError: 當 PDF 檔案不存在時
            ValueError: 當檔案不是有效的 PDF 格式時
        """
        file_path = Path(file_path)
        if not file_path.exists():
            msg = f"PDF 檔案不存在: {file_path}"
            raise FileNotFoundError(msg)

        try:
            with pdfplumber.open(file_path) as pdf:
                all_paragraphs: list[ParagraphStyle] = []
                for page_num, page in enumerate(pdf.pages, start=1):
                    page_paragraphs = self.read_page(page, page_num)
                    all_paragraphs.extend(page_paragraphs)
        except Exception as e:
            msg = f"無法讀取 PDF 檔案 {file_path}: {e}"
            raise ValueError(msg) from e

        return ThesisStyle(paragraphs=all_paragraphs)

    def read_page(self, page: Page, page_number: int) -> list[ParagraphStyle]:
        """讀取單一頁面，提取該頁的所有段落

        Args:
            page: pdfplumber 的 Page 物件
            page_number: 頁碼 (1-based)，用於標記段落位置

        Returns:
            list[ParagraphStyle]: 該頁面的段落列表，若頁面無文字則返回空列表
        """
        if not page:
            return []

        # 去除重複字元（中文 PDF 常見問題）
        deduped_page = page.dedupe_chars(
            tolerance=self.DEDUPE_TOLERANCE,
            extra_attrs=["fontname", "size"],
        )

        # 提取字詞，保留字元級資訊
        words = deduped_page.extract_words(
            x_tolerance=self.x_tolerance,
            y_tolerance=self.y_tolerance,
            extra_attrs=["fontname", "size"],
            return_chars=True,
            keep_blank_chars=False,
        )

        if not words:
            return []

        # 將字詞分組為行
        lines = self._group_words_into_lines(words)
        if not lines:
            return []

        # 偵測段落
        paragraphs = self._detect_paragraphs(lines)

        # 設定每個段落的頁碼
        for para in paragraphs:
            para.page_number = page_number

        return paragraphs

    def _group_words_into_lines(
        self,
        words: Sequence[dict],
    ) -> list[list[dict]]:
        """將字詞依照垂直位置分組為行

        使用 y_tolerance 容差判斷字詞是否在同一行。
        字詞會先按照垂直位置（top）和水平位置（x0）排序。

        Args:
            words: pdfplumber 提取的字詞列表，每個字詞包含 'top', 'x0' 等座標資訊

        Returns:
            list[list[dict]]: 分組後的行列表，每行包含多個字詞
        """
        if not words:
            return []

        # 按照垂直位置（top）和水平位置（x0）排序
        sorted_words = sorted(words, key=lambda w: (w["top"], w["x0"]))

        lines: list[list[dict]] = []
        current_line: list[dict] = [sorted_words[0]]

        for word in sorted_words[1:]:
            prev_word = current_line[-1]

            # 判斷是否在同一行（垂直位置差距在容差範圍內）
            vertical_distance = abs(word["top"] - prev_word["top"])
            if vertical_distance <= self.y_tolerance:
                current_line.append(word)
            else:
                # 開始新的一行
                lines.append(current_line)
                current_line = [word]

        # 加入最後一行
        if current_line:
            lines.append(current_line)

        return lines

    def _detect_paragraphs(
        self,
        lines: list[list[dict]],
    ) -> list[ParagraphStyle]:
        """偵測段落邊界，將連續的行分組為段落

        透過讀取行間距、縮排變化和字體大小變化來判斷段落邊界。

        Args:
            lines: 分組後的行列表，每行包含多個字詞

        Returns:
            list[ParagraphInfo]: 段落列表，按照文件順序排列
        """
        if not lines:
            return []

        paragraphs: list[ParagraphStyle] = []
        current_para_lines: list[list[dict]] = [lines[0]]

        # 計算平均行高作為基準
        avg_line_height = self._calculate_average_line_height(lines)

        for i in range(1, len(lines)):
            current_line = lines[i]
            prev_line = lines[i - 1]

            # 計算行間距（垂直距離）
            line_spacing = self._calculate_line_spacing(prev_line, current_line)

            # 判斷是否為新段落
            is_new_paragraph = self._is_new_paragraph(
                prev_line=prev_line,
                current_line=current_line,
                line_spacing=line_spacing,
                avg_line_height=avg_line_height,
            )

            if is_new_paragraph:
                # 結束當前段落，開始新段落
                paragraph = self._create_paragraph(current_para_lines)
                paragraphs.append(paragraph)
                current_para_lines = [current_line]
            else:
                # 繼續當前段落
                current_para_lines.append(current_line)

        # 處理最後一個段落
        if current_para_lines:
            paragraph = self._create_paragraph(current_para_lines)
            paragraphs.append(paragraph)

        return paragraphs

    def _is_new_paragraph(
        self,
        prev_line: list[dict],
        current_line: list[dict],
        line_spacing: float,
        avg_line_height: float,
    ) -> bool:
        """判斷當前行是否為新段落的開始

        使用三個判斷條件（任一滿足即視為新段落）：
        1. 行間距明顯增大（超過平均行高 × 段落間距因子）
        2. 縮排變化（水平位置差異超過容差）
        3. 字體大小變化（平均字體大小差異超過閾值）

        Args:
            prev_line: 前一行的字詞列表
            current_line: 當前行的字詞列表
            line_spacing: 兩行之間的垂直間距（像素）
            avg_line_height: 文件的平均行高（像素）

        Returns:
            bool: 若判定為新段落返回 True，否則返回 False
        """
        # 條件 1: 行間距明顯增大
        if self._has_large_spacing(line_spacing, avg_line_height):
            return True

        # 條件 2: 縮排變化（x0 位置明顯不同）
        if self._has_indentation_change(prev_line, current_line):
            return True

        # 條件 3: 字體大小變化（可能是標題）
        return bool(self._has_font_size_change(prev_line, current_line))

    def _create_paragraph(
        self,
        para_lines: list[list[dict]],
    ) -> ParagraphStyle:
        """從行列表建立段落資訊物件

        提取段落的文字內容和字體資訊，建立 ParagraphInfo 物件。
        字體資訊會自動去重並排序。

        Args:
            para_lines: 段落包含的行列表，每行包含多個字詞

        Returns:
            ParagraphInfo: 段落資訊物件（page_number 初始值為 1，需要在外部設定）
        """
        text_parts: list[str] = []
        font_keys_set: set[str] = set()

        for line in para_lines:
            for word in line:
                text_parts.append(word["text"])

                # 提取字元級別的字體資訊
                if chars := word.get("chars"):
                    for char in chars:
                        fontname = char.get("fontname", "Unknown")
                        size = char.get("size", 0.0)
                        size_rounded = round(size)
                        font_key = f"{fontname} ({size_rounded}pt)"
                        font_keys_set.add(font_key)

        paragraph_text = " ".join(text_parts)

        return ParagraphStyle(
            text=paragraph_text,
            font_summary=sorted(font_keys_set),
            page_number=1,
        )

    def _calculate_average_line_height(self, lines: list[list[dict]]) -> float:
        """計算平均行高

        行高定義為每行中最大的 bottom 值減去最小的 top 值。

        Args:
            lines: 分組後的行列表

        Returns:
            float: 平均行高（像素），若無法計算則返回默認值
        """
        if not lines:
            return self.DEFAULT_LINE_HEIGHT

        line_heights: list[float] = []
        for line in lines:
            if line:
                max_bottom = max(w.get("bottom", 0.0) for w in line)
                min_top = min(w.get("top", 0.0) for w in line)
                line_height = max_bottom - min_top
                if line_height > 0:
                    line_heights.append(line_height)

        return (
            statistics.mean(line_heights) if line_heights else self.DEFAULT_LINE_HEIGHT
        )

    def _calculate_line_spacing(
        self,
        prev_line: list[dict],
        current_line: list[dict],
    ) -> float:
        """計算兩行之間的垂直間距

        間距定義為當前行的最小 top 值減去前一行的最大 bottom 值。

        Args:
            prev_line: 前一行的字詞列表
            current_line: 當前行的字詞列表

        Returns:
            float: 行間距（像素），若計算失敗則返回 0
        """
        if not prev_line or not current_line:
            return 0.0

        prev_bottom = max(w.get("bottom", 0.0) for w in prev_line)
        current_top = min(w.get("top", 0.0) for w in current_line)

        return max(0.0, current_top - prev_bottom)

    def _has_large_spacing(
        self,
        line_spacing: float,
        avg_line_height: float,
    ) -> bool:
        """判斷行間距是否明顯增大

        Args:
            line_spacing: 實際行間距
            avg_line_height: 平均行高

        Returns:
            bool: 若行間距超過閾值則返回 True
        """
        spacing_threshold = avg_line_height * self.paragraph_spacing_factor
        return line_spacing > spacing_threshold

    def _has_indentation_change(
        self,
        prev_line: list[dict],
        current_line: list[dict],
    ) -> bool:
        """判斷是否存在縮排變化

        通過比較兩行的左邊界 (x0) 來判斷是否有縮排變化。

        Args:
            prev_line: 前一行的字詞列表
            current_line: 當前行的字詞列表

        Returns:
            bool: 若縮排變化超過容差則返回 True
        """
        if not prev_line or not current_line:
            return False

        prev_x0 = min(w.get("x0", 0.0) for w in prev_line)
        current_x0 = min(w.get("x0", 0.0) for w in current_line)
        x_diff = abs(current_x0 - prev_x0)

        return x_diff > self.INDENTATION_TOLERANCE

    def _has_font_size_change(
        self,
        prev_line: list[dict],
        current_line: list[dict],
    ) -> bool:
        """判斷是否存在字體大小變化

        通過比較兩行的平均字體大小來判斷是否有顯著變化。

        Args:
            prev_line: 前一行的字詞列表
            current_line: 當前行的字詞列表

        Returns:
            bool: 若字體大小變化超過閾值則返回 True
        """
        if not prev_line or not current_line:
            return False

        prev_sizes = {w.get("size", 0.0) for w in prev_line if w.get("size")}
        current_sizes = {w.get("size", 0.0) for w in current_line if w.get("size")}

        if not prev_sizes or not current_sizes:
            return False

        prev_avg_size = statistics.mean(prev_sizes)
        current_avg_size = statistics.mean(current_sizes)

        return abs(current_avg_size - prev_avg_size) > self.FONT_SIZE_CHANGE_THRESHOLD
