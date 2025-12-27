"""
建立 Thesis Template 和 Conference Template 的 DOCX 模板文件
根據 template.md 中的更新配置來設定樣式
"""

import logging

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

logger = logging.getLogger(__name__)


def _reset_paragraph_borders(style):
    """重置段落邊框,移除標題可能存在的框線"""
    try:
        if hasattr(style, "paragraph_format"):
            p_format = style.paragraph_format
            if hasattr(p_format, "_element"):
                p_pr = p_format._element  # noqa: SLF001

                # 移除所有 pBdr 元素
                p_bdr_elements = p_pr.xpath(".//w:pBdr")
                for p_bdr in p_bdr_elements:
                    p_pr.remove(p_bdr)

                # 移除單獨的邊框元素
                border_types = ["w:top", "w:bottom", "w:left", "w:right"]
                for border_type in border_types:
                    border_elements = p_pr.xpath(f".//{border_type}")
                    for border in border_elements:
                        if border.getparent() is not None:
                            border.getparent().remove(border)
    except Exception as e:
        logger.debug("Failed to reset paragraph borders: %s", e)


def _force_remove_all_borders(style):
    """強制移除樣式的所有邊框設定"""
    try:
        if hasattr(style, "paragraph_format") and hasattr(
            style.paragraph_format, "_element",
        ):
            p_pr = style.paragraph_format._element  # noqa: SLF001

            # 移除所有 pBdr 元素及其子元素
            while True:
                p_bdr_elements = p_pr.xpath(".//w:pBdr")
                if not p_bdr_elements:
                    break
                for p_bdr in p_bdr_elements:
                    parent = p_bdr.getparent()
                    if parent is not None:
                        parent.remove(p_bdr)

            # 移除單獨的邊框元素
            border_elements = p_pr.xpath(
                ".//w:top | .//w:bottom | .//w:left | .//w:right",
            )
            for border in border_elements:
                parent = border.getparent()
                if parent is not None and parent.tag.endswith("}pBdr"):
                    # 如果是 pBdr 的子元素,移除整個 pBdr
                    grandparent = parent.getparent()
                    if grandparent is not None:
                        grandparent.remove(parent)
                elif parent is not None:
                    parent.remove(border)

    except Exception as e:
        logger.debug("Failed to force remove all borders: %s", e)


def reset_style_properties(style):
    """重置樣式的所有格式屬性,移除不需要的預設設定"""
    # 重置字體屬性
    font = style.font

    # 移除底線(標題可能有預設底線)
    font.underline = None

    # 重置其他可能有預設值的字體屬性
    font.bold = None
    font.italic = None
    font.all_caps = None
    font.small_caps = None
    font.strike = None
    font.double_strike = None
    font.superscript = None
    font.subscript = None
    font.shadow = None
    font.outline = None
    font.emboss = None
    font.imprint = None
    font.hidden = None
    font.complex_script = None

    # 如果是段落樣式,重置段落格式屬性
    if hasattr(style, "paragraph_format"):
        p_format = style.paragraph_format
        p_format.alignment = None
        p_format.first_line_indent = None
        p_format.left_indent = None
        p_format.right_indent = None
        p_format.space_before = None
        p_format.space_after = None
        p_format.line_spacing = None
        p_format.line_spacing_rule = None

    # 重置段落邊框(解決標題框線問題)
    _reset_paragraph_borders(style)

    # 強制移除所有邊框
    _force_remove_all_borders(style)


def set_unified_style_font(style, size_pt=12, bold=False, italic=False):
    """統一設定樣式的字體、大小、樣式和顏色"""
    # 設定基本字體屬性
    style.font.name = "Times New Roman"
    style.font.size = Pt(size_pt)
    style.font.bold = bold
    style.font.italic = italic

    # 強制設定顏色為黑色
    style.font.color.rgb = RGBColor(0, 0, 0)  # 明確設定為黑色

    # 直接在樣式層級設定字體
    element = style.element
    r_pr = element.get_or_add_rPr()

    # 移除舊的字體設定
    for r_fonts in r_pr.xpath(".//w:rFonts"):
        r_pr.remove(r_fonts)

    # 建立新的字體設定元素
    r_fonts = OxmlElement("w:rFonts")

    # 設定 ASCII 和 HAnsi 字體(英文)
    r_fonts.set(qn("w:ascii"), "Times New Roman")
    r_fonts.set(qn("w:hAnsi"), "Times New Roman")

    # 設定東亞字體(中文) - 只使用標楷體
    r_fonts.set(qn("w:eastAsia"), "標楷體")
    r_fonts.set(qn("w:cs"), "標楷體")

    r_pr.append(r_fonts)

    # 強制設定文字顏色為黑色(在 XML 層級)
    color_elem = OxmlElement("w:color")
    color_elem.set(qn("w:val"), "000000")  # 黑色
    r_pr.append(color_elem)


def create_standard_styles(doc, is_conference=False):
    """建立標準化樣式設定

    Args:
        doc: Word 文檔對象
        is_conference: True 為會議論文模板,False 為學位論文模板
    """

    # 決定字體大小和行距
    if is_conference:
        base_font_size = 10  # IEEE Conference 標準
        line_spacing = 1.0  # 單倍行距
        title_size = 14  # 會議論文標題較小
        subtitle_size = 12
        heading_size = 12
    else:
        base_font_size = 12  # 學位論文標準
        line_spacing = 2.0  # 雙倍行距
        title_size = 16  # 學位論文標題標準
        subtitle_size = 14
        heading_size = 14

    indent_size = 1.27  # 0.5 inch (符合國際標準)

    # 1. Normal 樣式 (基本段落)
    normal_style = doc.styles["Normal"]
    set_unified_style_font(normal_style, size_pt=base_font_size, bold=False)

    normal_paragraph = normal_style.paragraph_format
    if is_conference:
        normal_paragraph.line_spacing_rule = WD_LINE_SPACING.SINGLE
        normal_paragraph.line_spacing = 1.0
    else:
        normal_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        normal_paragraph.line_spacing = 2.0

    normal_paragraph.first_line_indent = Cm(indent_size)  # 首段縮排統一為 1.27cm
    normal_paragraph.space_before = Pt(0)
    normal_paragraph.space_after = Pt(0)

    # 2. Title 樣式
    try:
        title_style = doc.styles["Title"]
    except KeyError:
        title_style = doc.styles.add_style("Title", WD_STYLE_TYPE.PARAGRAPH)

    reset_style_properties(title_style)
    title_style.base_style = None

    set_unified_style_font(title_style, size_pt=title_size, bold=True)

    title_paragraph = title_style.paragraph_format
    title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_paragraph.space_before = Pt(0)
    title_paragraph.space_after = Pt(24)
    title_paragraph.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
    )
    title_paragraph.line_spacing = line_spacing

    title_style.next_paragraph_style = doc.styles["Normal"]

    # 額外強制移除 Title 樣式的邊框(解決頑固的邊框問題)
    _force_remove_all_borders(title_style)

    # 3. Subtitle 樣式
    try:
        subtitle_style = doc.styles["Subtitle"]
    except KeyError:
        subtitle_style = doc.styles.add_style("Subtitle", WD_STYLE_TYPE.PARAGRAPH)

    reset_style_properties(subtitle_style)
    subtitle_style.base_style = None

    set_unified_style_font(subtitle_style, size_pt=subtitle_size, bold=True)

    subtitle_paragraph = subtitle_style.paragraph_format
    subtitle_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_paragraph.space_before = Pt(0)
    subtitle_paragraph.space_after = Pt(18)
    subtitle_paragraph.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
    )
    subtitle_paragraph.line_spacing = line_spacing

    subtitle_style.next_paragraph_style = doc.styles["Normal"]

    # 4. Heading 樣式 - 學位論文使用 APA 層級系統,會議論文統一格式
    if is_conference:
        # 會議論文: 所有標題統一格式
        for level in range(1, 10):
            heading_style_name = f"Heading {level}"
            try:
                heading_style = doc.styles[heading_style_name]
            except KeyError:
                heading_style = doc.styles.add_style(
                    heading_style_name, WD_STYLE_TYPE.PARAGRAPH,
                )

            reset_style_properties(heading_style)
            heading_style.base_style = None

            set_unified_style_font(heading_style, size_pt=heading_size, bold=True)

            heading_paragraph = heading_style.paragraph_format
            heading_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            heading_paragraph.first_line_indent = Cm(0)
            heading_paragraph.space_before = Pt(12)
            heading_paragraph.space_after = Pt(6)
            heading_paragraph.line_spacing_rule = WD_LINE_SPACING.SINGLE
            heading_paragraph.line_spacing = 1.0

            heading_style.next_paragraph_style = doc.styles["Normal"]
    else:
        # 學位論文: APA 標題層級系統
        # Level 1: 16pt, Bold, Centered
        heading1_style = doc.styles["Heading 1"]
        reset_style_properties(heading1_style)
        heading1_style.base_style = None
        set_unified_style_font(heading1_style, size_pt=16, bold=True)

        heading1_paragraph = heading1_style.paragraph_format
        heading1_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        heading1_paragraph.first_line_indent = Cm(0)
        heading1_paragraph.space_before = Pt(24)
        heading1_paragraph.space_after = Pt(12)
        heading1_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        heading1_paragraph.line_spacing = 2.0

        # Level 2: 14pt, Bold, Left-aligned
        try:
            heading2_style = doc.styles["Heading 2"]
        except KeyError:
            heading2_style = doc.styles.add_style("Heading 2", WD_STYLE_TYPE.PARAGRAPH)

        reset_style_properties(heading2_style)
        heading2_style.base_style = None
        set_unified_style_font(heading2_style, size_pt=14, bold=True)

        heading2_paragraph = heading2_style.paragraph_format
        heading2_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        heading2_paragraph.first_line_indent = Cm(0)
        heading2_paragraph.space_before = Pt(18)
        heading2_paragraph.space_after = Pt(6)
        heading2_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        heading2_paragraph.line_spacing = 2.0

        # Level 3: 14pt, Bold, Indented
        try:
            heading3_style = doc.styles["Heading 3"]
        except KeyError:
            heading3_style = doc.styles.add_style("Heading 3", WD_STYLE_TYPE.PARAGRAPH)

        reset_style_properties(heading3_style)
        heading3_style.base_style = None
        set_unified_style_font(heading3_style, size_pt=14, bold=True)

        heading3_paragraph = heading3_style.paragraph_format
        heading3_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        heading3_paragraph.first_line_indent = Cm(indent_size)
        heading3_paragraph.space_before = Pt(12)
        heading3_paragraph.space_after = Pt(6)
        heading3_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        heading3_paragraph.line_spacing = 2.0

        # Level 4: 12pt, Bold, Indented
        try:
            heading4_style = doc.styles["Heading 4"]
        except KeyError:
            heading4_style = doc.styles.add_style("Heading 4", WD_STYLE_TYPE.PARAGRAPH)

        reset_style_properties(heading4_style)
        heading4_style.base_style = None
        set_unified_style_font(heading4_style, size_pt=12, bold=True)

        heading4_paragraph = heading4_style.paragraph_format
        heading4_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        heading4_paragraph.first_line_indent = Cm(indent_size)
        heading4_paragraph.space_before = Pt(12)
        heading4_paragraph.space_after = Pt(6)
        heading4_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        heading4_paragraph.line_spacing = 2.0

        # Level 5: 12pt, Bold, Indented
        try:
            heading5_style = doc.styles["Heading 5"]
        except KeyError:
            heading5_style = doc.styles.add_style("Heading 5", WD_STYLE_TYPE.PARAGRAPH)

        reset_style_properties(heading5_style)
        heading5_style.base_style = None
        set_unified_style_font(heading5_style, size_pt=12, bold=True)

        heading5_paragraph = heading5_style.paragraph_format
        heading5_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        heading5_paragraph.first_line_indent = Cm(indent_size)
        heading5_paragraph.space_before = Pt(12)
        heading5_paragraph.space_after = Pt(6)
        heading5_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        heading5_paragraph.line_spacing = 2.0

        # Level 6-9: 使用與 Level 5 相同的格式
        for level in range(6, 10):
            heading_style_name = f"Heading {level}"
            try:
                heading_style = doc.styles[heading_style_name]
            except KeyError:
                heading_style = doc.styles.add_style(
                    heading_style_name, WD_STYLE_TYPE.PARAGRAPH,
                )

            reset_style_properties(heading_style)
            heading_style.base_style = None
            set_unified_style_font(heading_style, size_pt=12, bold=True)

            heading_paragraph = heading_style.paragraph_format
            heading_paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
            heading_paragraph.first_line_indent = Cm(indent_size)
            heading_paragraph.space_before = Pt(12)
            heading_paragraph.space_after = Pt(6)
            heading_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
            heading_paragraph.line_spacing = 2.0

    # 5. Caption 樣式
    try:
        caption_style = doc.styles["Caption"]
    except KeyError:
        caption_style = doc.styles.add_style("Caption", WD_STYLE_TYPE.PARAGRAPH)

    set_unified_style_font(caption_style, size_pt=base_font_size, bold=True)

    caption_paragraph = caption_style.paragraph_format
    caption_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption_paragraph.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
    )
    caption_paragraph.line_spacing = line_spacing

    # 6. Abstract 樣式
    try:
        abstract_style = doc.styles["Abstract"]
    except KeyError:
        abstract_style = doc.styles.add_style("Abstract", WD_STYLE_TYPE.PARAGRAPH)

    if is_conference:
        set_unified_style_font(
            abstract_style, size_pt=base_font_size, bold=False, italic=True,
        )
        abstract_paragraph = abstract_style.paragraph_format
        abstract_paragraph.left_indent = Cm(0.5)
        abstract_paragraph.right_indent = Cm(0.5)
    else:
        set_unified_style_font(abstract_style, size_pt=base_font_size, bold=False)
        abstract_paragraph = abstract_style.paragraph_format
        abstract_paragraph.left_indent = Cm(1)
        abstract_paragraph.right_indent = Cm(1)

    abstract_paragraph.first_line_indent = Cm(0)  # 摘要無首行縮排
    abstract_paragraph.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
    )
    abstract_paragraph.line_spacing = line_spacing
    abstract_paragraph.space_before = Pt(6)
    abstract_paragraph.space_after = Pt(6)

    # 7. Quote 樣式
    try:
        quote_style = doc.styles["Quote"]
    except KeyError:
        quote_style = doc.styles.add_style("Quote", WD_STYLE_TYPE.PARAGRAPH)

    set_unified_style_font(quote_style, size_pt=base_font_size, bold=False, italic=True)

    quote_paragraph = quote_style.paragraph_format
    quote_paragraph.left_indent = Cm(1)
    quote_paragraph.line_spacing_rule = (
        WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
    )
    quote_paragraph.line_spacing = line_spacing
    quote_paragraph.space_before = Pt(6)
    quote_paragraph.space_after = Pt(6)

    # 8. 會議專用樣式
    if is_conference:
        # Author Info 樣式
        try:
            author_style = doc.styles["Author Info"]
        except KeyError:
            author_style = doc.styles.add_style("Author Info", WD_STYLE_TYPE.PARAGRAPH)

        set_unified_style_font(
            author_style, size_pt=base_font_size, bold=False, italic=True,
        )
        author_paragraph = author_style.paragraph_format
        author_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        author_paragraph.space_before = Pt(6)
        author_paragraph.space_after = Pt(12)

        # Keywords 樣式
        try:
            keywords_style = doc.styles["Keywords"]
        except KeyError:
            keywords_style = doc.styles.add_style("Keywords", WD_STYLE_TYPE.PARAGRAPH)

        set_unified_style_font(
            keywords_style, size_pt=base_font_size, bold=False, italic=True,
        )
        keywords_paragraph = keywords_style.paragraph_format
        keywords_paragraph.space_before = Pt(6)
        keywords_paragraph.space_after = Pt(12)

    # 9. 學位論文專用樣式
    else:
        # Acknowledgments 樣式
        try:
            ack_style = doc.styles["Acknowledgments"]
        except KeyError:
            ack_style = doc.styles.add_style("Acknowledgments", WD_STYLE_TYPE.PARAGRAPH)

        set_unified_style_font(ack_style, size_pt=base_font_size, bold=False)
        ack_paragraph = ack_style.paragraph_format
        ack_paragraph.first_line_indent = Cm(indent_size)
        ack_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        ack_paragraph.line_spacing = 2.0

        # TOC Heading 樣式
        try:
            toc_heading_style = doc.styles["TOCHeading"]
        except KeyError:
            toc_heading_style = doc.styles.add_style(
                "TOCHeading", WD_STYLE_TYPE.PARAGRAPH,
            )

        set_unified_style_font(toc_heading_style, size_pt=14, bold=True)
        toc_heading_paragraph = toc_heading_style.paragraph_format
        toc_heading_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        toc_heading_paragraph.space_before = Pt(0)
        toc_heading_paragraph.space_after = Pt(18)
        toc_heading_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
        toc_heading_paragraph.line_spacing = 2.0

        # TOC 樣式 (1-4 層)
        for level in range(1, 5):
            toc_style_name = f"TOC {level}"
            try:
                toc_style = doc.styles[toc_style_name]
            except KeyError:
                toc_style = doc.styles.add_style(
                    toc_style_name, WD_STYLE_TYPE.PARAGRAPH,
                )

            set_unified_style_font(toc_style, size_pt=base_font_size, bold=True)
            toc_paragraph = toc_style.paragraph_format
            toc_paragraph.left_indent = Cm(0.5 * (level - 1))  # 分層縮排
            toc_paragraph.line_spacing_rule = WD_LINE_SPACING.DOUBLE
            toc_paragraph.line_spacing = 2.0

    # 10. List 相關樣式
    list_styles = [
        "List",
        "List 2",
        "List 3",
        "List Bullet",
        "List Bullet 2",
        "List Bullet 3",
        "List Number",
        "List Number 2",
        "List Number 3",
        "List Paragraph",
    ]

    for list_style_name in list_styles:
        try:
            list_style = doc.styles[list_style_name]
        except KeyError:
            list_style = doc.styles.add_style(list_style_name, WD_STYLE_TYPE.PARAGRAPH)

        set_unified_style_font(list_style, size_pt=base_font_size, bold=True)
        list_paragraph = list_style.paragraph_format
        list_paragraph.line_spacing_rule = (
            WD_LINE_SPACING.SINGLE if is_conference else WD_LINE_SPACING.DOUBLE
        )
        list_paragraph.line_spacing = line_spacing

    # 11. Table Normal 樣式
    try:
        table_style = doc.styles["Table Normal"]
    except KeyError:
        table_style = doc.styles.add_style("Table Normal", WD_STYLE_TYPE.PARAGRAPH)

    set_unified_style_font(table_style, size_pt=base_font_size, bold=True)


def create_thesis_template():
    """建立學位論文模板"""
    doc = Document()

    # 設定頁面邊距為 2.54cm (1 inch)
    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(2.54)
        section.right_margin = Cm(2.54)

    # 建立學位論文標準化樣式
    create_standard_styles(doc, is_conference=False)

    # 添加範例內容來展示樣式效果

    # 論文主標題 (Title)
    title_para = doc.add_paragraph("基於深度學習的計算機視覺系統研究")
    title_para.style = "Title"

    # 副標題 (Subtitle)
    subtitle_para = doc.add_paragraph(
        "A Study on Computer Vision Systems Based on Deep Learning",
    )
    subtitle_para.style = "Subtitle"

    doc.add_page_break()

    # 摘要頁面
    abstract_title = doc.add_paragraph("摘要")
    abstract_title.style = "Heading 1"

    abstract_content = doc.add_paragraph(
        "本研究探討深度學習在計算機視覺領域的應用與發展。通過對卷積神經網絡(CNN)架構的深入分析,"
        "提出了一種新的圖像識別方法。實驗結果表明,所提出的方法在多個基準數據集上均取得了優異的性能。"
        "本論文的主要貢獻包括：(1) 設計了一種新穎的CNN架構；(2) 提出了改進的訓練策略；"
        "(3) 在實際應用中驗證了方法的有效性。研究成果對推動計算機視覺技術的發展具有重要意義。",
    )
    abstract_content.style = "Abstract"

    # 英文摘要
    abstract_en_title = doc.add_paragraph("Abstract")
    abstract_en_title.style = "Heading 1"

    abstract_en_content = doc.add_paragraph(
        "This research investigates the application and development of deep learning in computer vision. "
        "Through in-depth analysis of Convolutional Neural Network (CNN) architectures, a novel image "
        "recognition method is proposed. Experimental results demonstrate that the proposed method achieves "
        "excellent performance on multiple benchmark datasets. The main contributions of this thesis include: "
        "(1) designing a novel CNN architecture; (2) proposing improved training strategies; "
        "(3) validating the effectiveness of the method in practical applications.",
    )
    abstract_en_content.style = "Abstract"

    doc.add_page_break()

    # 致謝頁面
    ack_title = doc.add_paragraph("致謝")
    ack_title.style = "Heading 1"

    ack_content = doc.add_paragraph(
        "感謝我的指導教授在研究過程中給予的悉心指導和寶貴建議。感謝實驗室的同學們在技術討論中提供的幫助。"
        "感謝家人和朋友們的支持與鼓勵。沒有他們的幫助,本論文無法順利完成。",
    )
    ack_content.style = "Acknowledgments"

    doc.add_page_break()

    # 目錄標題
    toc_heading_para = doc.add_paragraph("目錄")
    toc_heading_para.style = "TOCHeading"

    # TOC 範例
    toc_items = [
        ("第一章 緒論", 1),
        ("1.1 研究背景", 2),
        ("1.2 研究動機與目的", 2),
        ("1.3 研究方法", 2),
        ("1.4 論文架構", 2),
        ("第二章 文獻回顧", 1),
        ("2.1 深度學習基礎", 2),
        ("2.2 卷積神經網絡", 2),
        ("2.3 計算機視覺應用", 2),
        ("第三章 研究方法", 1),
        ("3.1 系統架構設計", 2),
        ("3.2 算法改進", 2),
        ("3.3 實驗設計", 2),
    ]

    for item, level in toc_items:
        toc_para = doc.add_paragraph(item)
        toc_para.style = f"TOC {level}"

    doc.add_page_break()

    # 正文內容
    # Heading 1 (APA Level 1 - 置中)
    heading1 = doc.add_paragraph("第一章 緒論")
    heading1.style = "Heading 1"

    # 普通段落 (雙倍行距)
    para1 = doc.add_paragraph(
        "隨著人工智能技術的快速發展,深度學習在計算機視覺領域取得了突破性進展。"
        "卷積神經網絡作為深度學習的重要分支,在圖像識別、目標檢測、語義分割等任務中展現出優異的性能。"
        "本研究旨在探討如何進一步改進CNN架構,提升其在實際應用中的效果。",
    )

    # Heading 2 (APA Level 2 - 左對齊)
    heading2 = doc.add_paragraph("1.1 研究背景")
    heading2.style = "Heading 2"

    para2 = doc.add_paragraph(
        "計算機視覺作為人工智能的重要研究領域,致力於讓計算機能夠理解和分析視覺信息。"
        "傳統的計算機視覺方法依賴於手工設計的特徵,在處理複雜場景時存在局限性。"
        "深度學習的出現為計算機視覺帶來了革命性的變化。",
    )

    # Heading 3 (APA Level 3 - 縮排)
    heading3 = doc.add_paragraph("1.1.1 深度學習的發展歷程")
    heading3.style = "Heading 3"

    para3 = doc.add_paragraph(
        "深度學習的概念最早可以追溯到1940年代的感知機模型。經過幾十年的發展,"
        "特別是在2012年AlexNet在ImageNet競賽中取得突破性成果後,深度學習開始在各個領域得到廣泛應用。",
    )

    # Heading 4 (APA Level 4 - 縮排)
    heading4 = doc.add_paragraph("1.1.1.1 關鍵技術突破")
    heading4.style = "Heading 4"

    para4 = doc.add_paragraph(
        "GPU並行計算技術的發展為深度學習提供了強大的計算支持。"
        "大規模數據集的構建為模型訓練提供了豐富的樣本。"
        "新的網絡架構和訓練技巧不斷涌現,推動了深度學習技術的進步。",
    )

    # Heading 5 (APA Level 5 - 縮排)
    heading5 = doc.add_paragraph("1.1.1.1.1 具體技術細節")
    heading5.style = "Heading 5"

    para5 = doc.add_paragraph(
        "批量正規化(Batch Normalization)技術的提出解決了深度網絡訓練中的梯度消失問題。"
        "殘差連接(Residual Connection)使得訓練更深的網絡成為可能。"
        "注意力機制(Attention Mechanism)提升了模型對重要信息的關注能力。",
    )

    # Quote 樣式範例
    quote_para = doc.add_paragraph(
        '"深度學習是機器學習的一個分支,它模仿人腦神經網絡的工作方式,'
        '通過多層非線性變換來學習數據的高層次特徵表示。" —— Bengio et al.',
    )
    quote_para.style = "Quote"

    # Caption 樣式範例
    caption_para = doc.add_paragraph("圖 1.1 深度學習發展時間線")
    caption_para.style = "Caption"

    table_caption = doc.add_paragraph("表 1.1 主要深度學習框架對比")
    table_caption.style = "Caption"

    return doc


def create_conference_template():
    """建立會議論文模板"""
    doc = Document()

    # 設定頁面邊距為 1.9cm (0.75 inch - IEEE Conference)
    sections = doc.sections
    for section in sections:
        section.top_margin = Cm(1.9)
        section.bottom_margin = Cm(1.9)
        section.left_margin = Cm(1.9)
        section.right_margin = Cm(1.9)

    # 建立會議論文標準化樣式
    create_standard_styles(doc, is_conference=True)

    # 添加範例內容來展示會議模板樣式效果

    # 論文主標題 (Title - 14pt)
    title_para = doc.add_paragraph(
        "A Novel Deep Learning Approach for Real-Time Object Detection",
    )
    title_para.style = "Title"

    # 副標題 (Subtitle - 12pt)
    subtitle_para = doc.add_paragraph(
        "Combining Attention Mechanisms with Efficient Network Architecture",
    )
    subtitle_para.style = "Subtitle"

    # 作者資訊
    author_para = doc.add_paragraph(
        "John Smith¹, Alice Johnson², Bob Wilson¹\n"
        "¹Department of Computer Science, University of Technology\n"
        "²AI Research Lab, Tech Corporation",
    )
    author_para.style = "Author Info"

    # Abstract 標題
    abstract_title = doc.add_paragraph("Abstract")
    abstract_title.runs[0].font.bold = True
    abstract_title.runs[0].font.size = Pt(10)

    # Abstract 內容
    abstract_content = doc.add_paragraph(
        "This paper presents a novel deep learning approach for real-time object detection "
        "that combines attention mechanisms with efficient network architecture. "
        "Our method achieves state-of-the-art performance on benchmark datasets while "
        "maintaining computational efficiency suitable for real-time applications. "
        "Experimental results on COCO and PASCAL VOC datasets demonstrate significant "
        "improvements in both accuracy and speed compared to existing methods.",
    )
    abstract_content.style = "Abstract"

    # Keywords
    keywords = doc.add_paragraph(
        "Keywords: deep learning, object detection, attention mechanism, real-time processing",
    )
    keywords.style = "Keywords"

    # Heading 1
    heading1 = doc.add_paragraph("1. Introduction")
    heading1.style = "Heading 1"

    # 普通段落(會議格式:10pt,單倍行距)
    para1 = doc.add_paragraph(
        "Object detection is a fundamental task in computer vision that involves "
        "identifying and localizing objects within images. Recent advances in deep "
        "learning have significantly improved the performance of object detection "
        "systems. However, most existing methods face challenges in balancing "
        "accuracy and computational efficiency for real-time applications.",
    )

    # Heading 2
    heading2 = doc.add_paragraph("1.1 Related Work")
    heading2.style = "Heading 2"

    para2 = doc.add_paragraph(
        "Traditional object detection methods relied on handcrafted features and "
        "sliding window approaches. The introduction of deep learning, particularly "
        "convolutional neural networks (CNNs), has revolutionized the field. "
        "Notable architectures include R-CNN, Fast R-CNN, and YOLO series.",
    )

    # Heading 3
    heading3 = doc.add_paragraph("1.1.1 Attention Mechanisms")
    heading3.style = "Heading 3"

    para3 = doc.add_paragraph(
        "Attention mechanisms have proven effective in improving model performance "
        "by allowing networks to focus on relevant features. Self-attention and "
        "channel attention are two popular variants that have shown success in "
        "various computer vision tasks.",
    )

    # Quote 樣式範例(會議格式)
    quote_para = doc.add_paragraph(
        '"The key to effective object detection lies in the balance between '
        'accuracy and computational efficiency." - Recent survey on object detection.',
    )
    quote_para.style = "Quote"

    # Heading 2 - Methods
    heading2_methods = doc.add_paragraph("2. Methodology")
    heading2_methods.style = "Heading 2"

    para_methods = doc.add_paragraph(
        "Our approach consists of three main components: (1) an efficient backbone "
        "network for feature extraction, (2) an attention-based feature fusion "
        "module, and (3) a lightweight detection head for final predictions. "
        "The architecture is designed to maximize accuracy while minimizing "
        "computational overhead.",
    )

    # Heading 3 - Network Architecture
    heading3_arch = doc.add_paragraph("2.1 Network Architecture")
    heading3_arch.style = "Heading 3"

    para_arch = doc.add_paragraph(
        "The backbone network employs a modified ResNet architecture with "
        "depthwise separable convolutions to reduce computational complexity. "
        "Feature maps from multiple scales are extracted and processed through "
        "the attention-based fusion module.",
    )

    # Caption 樣式範例(會議格式)
    caption_para = doc.add_paragraph("Figure 1. Proposed network architecture overview")
    caption_para.style = "Caption"

    table_caption = doc.add_paragraph("Table 1. Comparison of computational complexity")
    table_caption.style = "Caption"

    # Heading 2 - Experiments
    heading2_exp = doc.add_paragraph("3. Experiments")
    heading2_exp.style = "Heading 2"

    para_exp = doc.add_paragraph(
        "We evaluate our method on COCO 2017 and PASCAL VOC datasets. "
        "The experiments are conducted using PyTorch framework on NVIDIA "
        "RTX 3090 GPUs. We compare our approach with several state-of-the-art "
        "methods including YOLOv5, EfficientDet, and RetinaNet.",
    )

    # Heading 2 - Results
    heading2_results = doc.add_paragraph("4. Results and Discussion")
    heading2_results.style = "Heading 2"

    para_results = doc.add_paragraph(
        "Our method achieves 45.2% mAP on COCO test-dev while running at "
        "60 FPS on RTX 3090. This represents a 3.1% improvement in accuracy "
        "and 25% speedup compared to the previous best method. The results "
        "demonstrate the effectiveness of combining attention mechanisms with "
        "efficient network design.",
    )

    # Heading 2 - Conclusion
    heading2_conclusion = doc.add_paragraph("5. Conclusion")
    heading2_conclusion.style = "Heading 2"

    para_conclusion = doc.add_paragraph(
        "We presented a novel approach for real-time object detection that "
        "achieves excellent performance in both accuracy and speed. Future "
        "work will explore the application of this approach to other computer "
        "vision tasks such as instance segmentation and tracking.",
    )

    return doc


def ensure_paragraph_font(paragraph):
    """確保段落字體設定正確"""
    for run in paragraph.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)  # 默認大小,會被樣式覆蓋


def ensure_paragraph_alignment(paragraph, expected_alignment=None):
    """確保段落對齊方式正確"""
    if expected_alignment:
        paragraph.alignment = expected_alignment


def main():
    """主函數: 生成兩個模板"""
    print("🎓 開始生成學位論文模板...")
    thesis_doc = create_thesis_template()
    thesis_doc.save("/app/config/docx_templates/thesis_template.docx")
    print("✅ 學位論文模板已保存至: /app/config/docx_templates/thesis_template.docx")

    print("\n📰 開始生成會議論文模板...")
    conference_doc = create_conference_template()
    conference_doc.save("/app/config/docx_templates/conference_template.docx")
    print(
        "✅ 會議論文模板已保存至: /app/config/docx_templates/conference_template.docx",
    )

    print("\n🎉 所有模板生成完成！")
    print("\n📋 模板說明：")
    print("• thesis_template.docx - 學位論文模板 (APA格式, 雙倍行距, 1inch邊距)")
    print(
        "• conference_template.docx - 會議論文模板 (IEEE格式, 單倍行距, 0.75inch邊距)",
    )


if __name__ == "__main__":
    main()
