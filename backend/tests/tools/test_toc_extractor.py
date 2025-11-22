from uuid import uuid4

import pytest

from agents.retrieval.toc_extractor import TocExtractor
from models import Thesis, ThesisFormat


class TestTocExtractor:
    @pytest.fixture
    def extractor(self):
        return TocExtractor()

    @pytest.fixture
    def create_thesis(self):
        def _create(content: str, title: str = "Test Thesis"):
            thesis_id = uuid4()
            return Thesis(
                id=thesis_id,
                title=title,
                content=content,
                user_id=uuid4(),
                format_settings=ThesisFormat(
                    id=uuid4(),
                    thesis_id=thesis_id,
                ),
            )

        return _create

    def test_extract_basic_headings(self, extractor, create_thesis):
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
        result = extractor.extract_toc(thesis)

        assert len(result) == 11
        assert result[0].level == 1
        assert result[0].text == "Introduction"
        assert result[1].level == 2
        assert result[1].text == "Background"
        assert result[2].level == 3
        assert result[2].text == "History"
        assert result[10].level == 1
        assert result[10].text == "Conclusion"

    def test_extract_all_heading_levels(self, extractor, create_thesis):
        content = """# Level 1
## Level 2
### Level 3
#### Level 4
##### Level 5
###### Level 6
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 6
        for i, item in enumerate(result, start=1):
            assert item.level == i
            assert item.text == f"Level {i}"

    def test_extract_empty_content(self, extractor, create_thesis):
        content = "Just some plain text without any headings.\n\nMore paragraphs."
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 0

    def test_extract_chinese_headings(self, extractor, create_thesis):
        content = """# 第一章 緒論

## 研究背景

### 問題定義

# 第二章 文獻探討

## 相關研究
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 5
        assert result[0].text == "第一章 緒論"
        assert result[1].text == "研究背景"
        assert result[2].text == "問題定義"
        assert result[3].text == "第二章 文獻探討"
        assert result[4].text == "相關研究"

    def test_extract_mixed_language_headings(self, extractor, create_thesis):
        content = """# Introduction 簡介

## Background 背景

# Methodology 研究方法
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert result[0].text == "Introduction 簡介"
        assert result[1].text == "Background 背景"
        assert result[2].text == "Methodology 研究方法"

    def test_line_numbers_correct(self, extractor, create_thesis):
        content = """First line of text

# Heading on line 3

More content

## Heading on line 7

Even more content.
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 2
        assert result[0].line_number == 3
        assert result[0].text == "Heading on line 3"
        assert result[1].line_number == 7
        assert result[1].text == "Heading on line 7"

    def test_line_numbers_with_blank_lines(self, extractor, create_thesis):
        content = """

# First Heading



## Second Heading


### Third Heading
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert result[0].line_number == 3
        assert result[1].line_number == 7
        assert result[2].line_number == 10

    def test_headings_with_emphasis(self, extractor, create_thesis):
        content = """# Chapter One

## Section Two

### Part Three
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert "One" in result[0].text
        assert "Two" in result[1].text
        assert "Three" in result[2].text

    def test_headings_with_inline_code(self, extractor, create_thesis):
        content = """# Using Python

## The list Function

### Method append
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert "Python" in result[0].text
        assert "list" in result[1].text
        assert "append" in result[2].text

    def test_headings_with_links(self, extractor, create_thesis):
        content = """# Introduction to Python

## See Documentation
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 2
        assert "Python" in result[0].text
        assert "Documentation" in result[1].text

    def test_headings_with_special_characters(self, extractor, create_thesis):
        content = """# Introduction: Overview & Summary

## Methods (Experimental)

### Results [2024]

#### Discussion — Key Points
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 4
        assert result[0].text == "Introduction: Overview & Summary"
        assert result[1].text == "Methods (Experimental)"
        assert result[2].text == "Results [2024]"
        assert result[3].text == "Discussion — Key Points"

    def test_headings_with_numbers(self, extractor, create_thesis):
        content = """# 1. Introduction

## 1.1 Background

## 1.2 Motivation

# 2. Methodology

## 2.1 Approach
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 5
        assert result[0].text == "1. Introduction"
        assert result[1].text == "1.1 Background"
        assert result[2].text == "1.2 Motivation"
        assert result[3].text == "2. Methodology"
        assert result[4].text == "2.1 Approach"

    def test_consecutive_headings_no_content(self, extractor, create_thesis):
        content = """# Chapter 1
## Section 1.1
### Subsection 1.1.1
#### Part 1.1.1.1
##### Subpart 1.1.1.1.1
###### Detail 1.1.1.1.1.1
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 6
        assert all(result[i].level == i + 1 for i in range(6))

    def test_mixed_content_types(self, extractor, create_thesis):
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
        result = extractor.extract_toc(thesis)

        assert len(result) == 4
        assert result[0].text == "Introduction"
        assert result[1].text == "Background"
        assert result[2].text == "History"
        assert result[3].text == "Conclusion"

    def test_empty_heading_text(self, extractor, create_thesis):
        content = """# A

## B

### C
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert result[0].text == "A"
        assert result[1].text == "B"
        assert result[2].text == "C"

    def test_heading_with_trailing_spaces(self, extractor, create_thesis):
        content = """# Introduction   

## Background    

### Methods
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert result[0].text == "Introduction"
        assert result[1].text == "Background"
        assert result[2].text == "Methods"

    def test_very_long_heading(self, extractor, create_thesis):
        long_text = "A" * 200
        content = f"# {long_text}\n\n## Short"
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 2
        assert result[0].text == long_text
        assert result[1].text == "Short"

    def test_unicode_emoji_in_headings(self, extractor, create_thesis):
        content = """# 🎯 Introduction

## 📚 Literature Review

### 🔬 Methodology
"""
        thesis = create_thesis(content)
        result = extractor.extract_toc(thesis)

        assert len(result) == 3
        assert "🎯" in result[0].text
        assert "📚" in result[1].text
        assert "🔬" in result[2].text

    def test_realistic_thesis_structure(self, extractor, create_thesis):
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
        result = extractor.extract_toc(thesis)

        assert len(result) >= 19
        assert result[0].text == "摘要"
        assert result[1].text == "Abstract"
        assert "第一章" in result[2].text
        assert any("參考文獻" in item.text for item in result)
        assert result[2].level == 1
        assert result[3].level == 2
        level_3_items = [item for item in result if item.level == 3]
        assert len(level_3_items) >= 2
