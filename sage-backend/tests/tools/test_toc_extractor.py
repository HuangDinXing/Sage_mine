import datetime
from collections.abc import Callable
from uuid import uuid4

import pytest

from agents.tools.retrieval.thesis_toc_tool import extract_toc
from models import ThesisResponse, ThesisSettingsResponse

# =============================================================================
# Test Constants
# =============================================================================

# Expected counts for TOC items
EXPECTED_TOC_COUNT_TWO = 2
EXPECTED_TOC_COUNT_THREE = 3
EXPECTED_TOC_COUNT_FOUR = 4
EXPECTED_TOC_COUNT_FIVE = 5
EXPECTED_TOC_COUNT_SIX = 6
EXPECTED_TOC_COUNT_ELEVEN = 11
EXPECTED_TOC_COUNT_NINETEEN = 19

# Heading levels
HEADING_LEVEL_ONE = 1
HEADING_LEVEL_TWO = 2
HEADING_LEVEL_THREE = 3
HEADING_LEVEL_FOUR = 4
HEADING_LEVEL_FIVE = 5
HEADING_LEVEL_SIX = 6

# Line numbers
LINE_NUMBER_THREE = 3
LINE_NUMBER_SEVEN = 7
LINE_NUMBER_TEN = 10

# Text lengths
LONG_TEXT_LENGTH = 200

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def create_thesis() -> Callable[..., ThesisResponse]:
    """Factory fixture to create ThesisResponse objects for testing."""

    def _create(content: str, title: str = "Test Thesis") -> ThesisResponse:
        thesis_id = uuid4()
        return ThesisResponse(
            id=thesis_id,
            title=title,
            content=content,
            pdf_path=None,
            thesis_settings=ThesisSettingsResponse(
                id=uuid4(),
                thesis_id=thesis_id,
                created_at=datetime.datetime.now(datetime.UTC),
                updated_at=datetime.datetime.now(datetime.UTC),
            ),
            analysis_task=None,
            created_at=datetime.datetime.now(datetime.UTC),
            updated_at=datetime.datetime.now(datetime.UTC),
        )

    return _create


# =============================================================================
# Test Classes
# =============================================================================


class TestExtractToc:
    def test_basic_headings(self, create_thesis: Callable[..., ThesisResponse]) -> None:
        content = """# Introduction

This is the introduction.

## Background

Some background information.

### History

Historical context.

## Motivation

Why this research matters.

# Methodology

## Experimental Setup

### Equipment

List of equipment used.

### Procedures

Step-by-step procedures.

# Results

## Findings

Key findings from the experiment.

# Conclusion

Final thoughts.
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_ELEVEN
        assert result[0].level == HEADING_LEVEL_ONE
        assert result[0].text == "Introduction"
        assert result[1].level == HEADING_LEVEL_TWO
        assert result[1].text == "Background"
        assert result[2].level == HEADING_LEVEL_THREE
        assert result[2].text == "History"
        assert result[10].level == HEADING_LEVEL_ONE
        assert result[10].text == "Conclusion"

    def test_all_heading_levels(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Level 1
## Level 2
### Level 3
#### Level 4
##### Level 5
###### Level 6
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_SIX
        for i, item in enumerate(result, start=HEADING_LEVEL_ONE):
            assert item.level == i
            assert item.text == f"Level {i}"

    def test_empty_content(self, create_thesis: Callable[..., ThesisResponse]) -> None:
        content = "Just some plain text without any headings.\n\nMore paragraphs."
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == 0

    def test_chinese_headings(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# 第一章 緒論

## 研究背景

### 問題定義

# 第二章 文獻探討

## 相關研究
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_FIVE
        assert result[0].text == "第一章 緒論"
        assert result[1].text == "研究背景"
        assert result[2].text == "問題定義"
        assert result[3].text == "第二章 文獻探討"
        assert result[4].text == "相關研究"

    def test_mixed_language_headings(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Introduction 簡介

## Background 背景

# Methodology 研究方法
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert result[0].text == "Introduction 簡介"
        assert result[1].text == "Background 背景"
        assert result[2].text == "Methodology 研究方法"

    def test_line_numbers_correct(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """First line of text

# Heading on line 3

More content

## Heading on line 7

Even more content.
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_TWO
        assert result[0].line_number == LINE_NUMBER_THREE
        assert result[0].text == "Heading on line 3"
        assert result[1].line_number == LINE_NUMBER_SEVEN
        assert result[1].text == "Heading on line 7"

    def test_line_numbers_with_blank_lines(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """

# First Heading



## Second Heading


### Third Heading
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert result[0].line_number == LINE_NUMBER_THREE
        assert result[1].line_number == LINE_NUMBER_SEVEN
        assert result[2].line_number == LINE_NUMBER_TEN

    def test_headings_with_emphasis(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Chapter One

## Section Two

### Part Three
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert "One" in result[0].text
        assert "Two" in result[1].text
        assert "Three" in result[2].text

    def test_headings_with_inline_code(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Using Python

## The list Function

### Method append
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert "Python" in result[0].text
        assert "list" in result[1].text
        assert "append" in result[2].text

    def test_headings_with_links(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Introduction to Python

## See Documentation
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_TWO
        assert "Python" in result[0].text
        assert "Documentation" in result[1].text

    def test_headings_with_special_characters(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Introduction: Overview & Summary

## Methods (Experimental)

### Results [2024]

#### Discussion — Key Points
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_FOUR
        assert result[0].text == "Introduction: Overview & Summary"
        assert result[1].text == "Methods (Experimental)"
        assert result[2].text == "Results [2024]"
        assert result[3].text == "Discussion — Key Points"

    def test_headings_with_numbers(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# 1. Introduction

## 1.1 Background

## 1.2 Motivation

# 2. Methodology

## 2.1 Approach
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_FIVE
        assert result[0].text == "1. Introduction"
        assert result[1].text == "1.1 Background"
        assert result[2].text == "1.2 Motivation"
        assert result[3].text == "2. Methodology"
        assert result[4].text == "2.1 Approach"

    def test_consecutive_headings_no_content(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Chapter 1
## Section 1.1
### Subsection 1.1.1
#### Part 1.1.1.1
##### Subpart 1.1.1.1.1
###### Detail 1.1.1.1.1.1
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_SIX
        assert all(
            result[i].level == i + HEADING_LEVEL_ONE
            for i in range(EXPECTED_TOC_COUNT_SIX)
        )

    def test_mixed_content_types(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Introduction

This is a paragraph.

- List item 1
- List item 2

## Background

> This is a blockquote

```python
# This is a code block
print("Hello")
```

### History

| Column 1 | Column 2 |
|----------|----------|
| Data     | More     |

# Conclusion
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_FOUR
        assert result[0].text == "Introduction"
        assert result[1].text == "Background"
        assert result[2].text == "History"
        assert result[3].text == "Conclusion"

    def test_empty_heading_text(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# A

## B

### C
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert result[0].text == "A"
        assert result[1].text == "B"
        assert result[2].text == "C"

    def test_heading_with_trailing_spaces(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# Introduction

## Background

### Methods
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert result[0].text == "Introduction"
        assert result[1].text == "Background"
        assert result[2].text == "Methods"

    def test_very_long_heading(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        long_text = "A" * LONG_TEXT_LENGTH
        content = f"# {long_text}\n\n## Short"
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_TWO
        assert result[0].text == long_text
        assert result[1].text == "Short"

    def test_unicode_emoji_in_headings(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# 🎯 Introduction

## 📚 Literature Review

### 🔬 Methodology
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) == EXPECTED_TOC_COUNT_THREE
        assert "🎯" in result[0].text
        assert "📚" in result[1].text
        assert "🔬" in result[2].text

    def test_realistic_thesis_structure(
        self,
        create_thesis: Callable[..., ThesisResponse],
    ) -> None:
        content = """# 摘要

中文摘要內容

# Abstract

English abstract content

# 第一章 緒論

## 1.1 研究背景

## 1.2 研究動機

## 1.3 研究目的

# 第二章 文獻探討

## 2.1 理論基礎

### 2.1.1 基本概念

### 2.1.2 相關理論

## 2.2 相關研究

# 第三章 研究方法

## 3.1 研究設計

## 3.2 資料蒐集

# 第四章 研究結果

# 第五章 結論與建議

## 5.1 研究結論

## 5.2 研究限制

## 5.3 未來展望

# 參考文獻
"""
        thesis = create_thesis(content)
        result = extract_toc(thesis)

        assert len(result) >= EXPECTED_TOC_COUNT_NINETEEN
        assert result[0].text == "摘要"
        assert result[1].text == "Abstract"
        assert "第一章" in result[2].text
        assert any("參考文獻" in item.text for item in result)
        assert result[2].level == HEADING_LEVEL_ONE
        assert result[3].level == HEADING_LEVEL_TWO
        level_3_items = [item for item in result if item.level == HEADING_LEVEL_THREE]
        assert len(level_3_items) >= EXPECTED_TOC_COUNT_TWO
